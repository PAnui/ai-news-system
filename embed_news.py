"""把新闻编码成向量存库。

用法：
    python embed_news.py            # 只补没算过的
    python embed_news.py --force    # 全部重算

文本按「标题。摘要。标签」拼接，比只编标题信息量足。
"""
import base64
import os
import sys
import time

import httpx
import numpy as np
from dotenv import load_dotenv
from sqlalchemy import select, text

from config.db_conf import AsyncSessionLocal
from models.news import News

load_dotenv()

MODEL = "text-embedding-v3"
DIM = 1024
URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/embeddings"
BATCH = 10          # 百炼单次上限
SLEEP = 0.35        # 避免触发限速

KEY = os.getenv("DASHSCOPE_API_KEY", "").strip()


def build_text(n: News) -> str:
    tags = (n.tags or "").replace(",", "、")
    return f"{n.title}。{n.description or ''}。标签：{tags}".strip()


def embed_batch(texts: list[str]) -> np.ndarray:
    """调接口，返回 (n, DIM) 的 float32，已归一化"""
    for attempt in range(4):
        try:
            r = httpx.post(
                URL,
                headers={"Authorization": f"Bearer {KEY}"},
                json={"model": MODEL, "input": texts, "dimensions": DIM, "encoding_format": "float"},
                timeout=60,
            )
            if r.status_code == 200:
                rows = r.json()["data"]
                arr = np.array([d["embedding"] for d in rows], dtype=np.float32)
                # 单位化：之后点积即余弦
                norms = np.linalg.norm(arr, axis=1, keepdims=True)
                return arr / np.clip(norms, 1e-8, None)
            if r.status_code in (429, 500, 502, 503):
                time.sleep(2 ** attempt)
                continue
            raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
        except httpx.TimeoutException:
            time.sleep(2 ** attempt)
    raise RuntimeError("重试 4 次仍失败")


async def main():
    if not KEY:
        raise SystemExit("未读到 DASHSCOPE_API_KEY")
    force = "--force" in sys.argv

    async with AsyncSessionLocal() as db:
        news_rows = (await db.execute(select(News).order_by(News.id))).scalars().all()
        done = set()
        if not force:
            done = set((await db.execute(text("SELECT news_id FROM news_vector WHERE model = :m"),
                                         {"m": MODEL})).scalars().all())

        todo = [n for n in news_rows if n.id not in done]
        print(f"共 {len(news_rows)} 条，已有向量 {len(done)} 条，本次需编码 {len(todo)} 条")
        if not todo:
            return

        ok = 0
        t0 = time.time()

        for i in range(0, len(todo), BATCH):
            chunk = todo[i:i + BATCH]
            texts = [build_text(n) for n in chunk]
            mat = embed_batch(texts)

            for n, vec in zip(chunk, mat):
                await db.execute(
                    text("""INSERT INTO news_vector (news_id, model, dim, vec, updated_at)
                            VALUES (:id, :model, :dim, :vec, NOW())
                            ON DUPLICATE KEY UPDATE model=:model, dim=:dim, vec=:vec, updated_at=NOW()"""),
                    {"id": n.id, "model": MODEL, "dim": DIM,
                     "vec": base64.b64encode(vec.tobytes()).decode("ascii")},
                )
            await db.commit()
            ok += len(chunk)
            print(f"  进度 {ok}/{len(todo)}", flush=True)
            time.sleep(SLEEP)

        cost = time.time() - t0
        print(f"\n完成 {ok} 条，耗时 {cost:.1f}s，约消耗 {ok * 90} token")


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())