"""retrieve() 端到端自检：看向量 + 关键词 + 标签三路融合后的最终召回"""
import asyncio

from config.db_conf import AsyncSessionLocal
from routers.ai import retrieve

QUESTIONS = [
    "电动车现在发展得怎么样",
    "人工智能有什么新进展",
    "最近有哪些惠民政策",
]


async def main():
    async with AsyncSessionLocal() as db:
        for q in QUESTIONS:
            related, tags, words = await retrieve(db, q)
            print(f"\n问题：{q}")
            print(f"  标签={tags} 关键词={words}")
            for i, n in enumerate(related, 1):
                print(f"  {i}. {n.title[:40]}")


if __name__ == "__main__":
    asyncio.run(main())