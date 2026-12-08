"""向量检索：内存矩阵 + 余弦相似度

- 403 条新闻的向量在首次检索时读进内存（约 1.6MB），之后走纯 numpy 点积
- 查询向量按问题文本缓存进 Redis，避免重复调用接口
- 任何异常都返回空列表，调用方自动降级到关键词检索
"""
import base64
import os

import httpx
import numpy as np
from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from config.cache_conf import get_cache, set_cache

load_dotenv()

MODEL = "text-embedding-v3"
DIM = 1024
URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/embeddings"
THRESHOLD = 0.48          # 余弦低于此值视为不相关（实测 0.45 会漏进泛噪音）
QUERY_CACHE_TTL = 3600

_state = {"matrix": None, "ids": None}


async def _load_matrix(db: AsyncSession):
    """把全部向量读进内存，只读一次"""
    if _state["matrix"] is not None:
        return _state["matrix"], _state["ids"]

    rows = (await db.execute(
        text("SELECT news_id, vec FROM news_vector WHERE model = :m ORDER BY news_id"),
        {"m": MODEL},
    )).all()
    if not rows:
        return None, None

    ids = [r[0] for r in rows]
    vectors = [np.frombuffer(base64.b64decode(r[1]), dtype=np.float32) for r in rows]
    matrix = np.vstack(vectors)  # (N, DIM)，写入时已归一化

    _state["matrix"] = matrix
    _state["ids"] = ids
    print(f"[VEC] 已加载 {len(ids)} 条向量，形状 {matrix.shape}")
    return matrix, ids


async def _embed_query(question: str):
    """查询向量，带 Redis 缓存"""
    key = f"vec:query:{MODEL}:{hash(question) & 0xFFFFFFFF}"
    cached = await get_cache(key)
    if cached:
        try:
            return np.frombuffer(base64.b64decode(cached), dtype=np.float32)
        except Exception:
            pass

    api_key = os.getenv("DASHSCOPE_API_KEY", "").strip()
    if not api_key:
        return None

    r = httpx.post(
        URL,
        headers={"Authorization": f"Bearer {api_key}"},
        json={"model": MODEL, "input": [question], "dimensions": DIM, "encoding_format": "float"},
        timeout=20,
    )
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:150]}")

    vec = np.array(r.json()["data"][0]["embedding"], dtype=np.float32)
    vec = vec / max(float(np.linalg.norm(vec)), 1e-8)
    await set_cache(key, base64.b64encode(vec.tobytes()).decode("ascii"), expire=QUERY_CACHE_TTL)
    return vec


async def search_similar(db: AsyncSession, question: str, top_k: int = 4):
    """返回 [(news_id, score), ...]，按相似度降序；不可用时返回 []"""
    try:
        matrix, ids = await _load_matrix(db)
        if matrix is None:
            return []
        qv = await _embed_query(question)
        if qv is None:
            return []

        scores = matrix @ qv
        order = np.argsort(-scores)[: top_k * 3]
        hits = [(int(ids[i]), float(scores[i])) for i in order if scores[i] >= THRESHOLD]
        return hits[:top_k]
    except Exception as e:
        print(f"[VEC] 检索失败，降级到关键词：{e}")
        return []


def reset_cache():
    """向量表重算后调用，强制下次重新加载"""
    _state["matrix"] = None
    _state["ids"] = None