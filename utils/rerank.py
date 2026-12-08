"""重排序：阿里云百炼 gte-rerank-v2

向量召回只看「意思像不像」，rerank 用交叉编码器逐条对比问句和文档，
能把「看着像但答不上」的条目压下去。实测相关 0.18、无关 0.006，区分度足够。
分数绝对值很小，所以只用相对顺序，不设高阈值。
"""
import os

import httpx
from dotenv import load_dotenv

load_dotenv()

MODEL = "gte-rerank-v2"
URL = "https://dashscope.aliyuncs.com/api/v1/services/rerank/text-rerank/text-rerank"
MIN_SCORE = 0.01          # 低于此分视为完全无关，直接丢弃


async def rerank(query: str, docs: list[tuple[int, str]], top_n: int = 4):
    """docs 形如 [(news_id, 文本)]，返回 [(news_id, score)]，失败返回 None"""
    if not docs:
        return None

    api_key = os.getenv("DASHSCOPE_API_KEY", "").strip()
    if not api_key:
        return None

    body = {
        "model": MODEL,
        "input": {"query": query, "documents": [text for _, text in docs]},
        "parameters": {"return_documents": False, "top_n": min(top_n, len(docs))},
    }
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.post(
                URL,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json=body,
            )
        if r.status_code != 200:
            print(f"[RERANK] HTTP {r.status_code}: {r.text[:150]}")
            return None

        results = r.json()["output"]["results"]
        out = []
        for item in results:
            idx = item["index"]
            if 0 <= idx < len(docs):
                score = float(item["relevance_score"])
                if score >= MIN_SCORE:
                    out.append((docs[idx][0], score))
        return out or None
    except Exception as e:
        print(f"[RERANK] 失败，沿用向量顺序：{e}")
        return None