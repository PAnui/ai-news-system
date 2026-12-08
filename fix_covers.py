"""按标签把新闻封面回填成本地插画（/covers/{slug}-{1,2,3}.jpg）

database.sql 里 image 是占位外链，导入后跑一次这个脚本，
列表和详情页的配图才与仓库内的 36 张插画对应上。

    python fix_covers.py           # 先看会改哪些
    python fix_covers.py --apply   # 真正写入
"""
import asyncio
import sys

from dotenv import load_dotenv
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from config.db_conf import AsyncSessionLocal
from models.news import News

load_dotenv()

# 12 个标签 → 图片 slug
TAG_SLUG = {
    "政策": "policy",
    "经济": "economy",
    "科技": "tech",
    "民生": "livelihood",
    "国际": "world",
    "军事": "military",
    "教育": "education",
    "医疗": "medical",
    "文化": "culture",
    "体育": "sports",
    "环保": "environment",
    "交通": "traffic",
}

# 没有标签时按分类名兜底
CATEGORY_SLUG = {
    "头条": "policy", "社会": "livelihood", "国内": "policy", "国际": "world",
    "娱乐": "culture", "体育": "sports", "科技": "tech", "财经": "economy",
}


async def main(apply: bool):
    async with AsyncSessionLocal() as db:  # type: AsyncSession
        rows = (await db.execute(select(News.id, News.tags, News.category_id, News.image))).all()

        counter = {}
        plans = []
        for news_id, tags, category_id, image in rows:
            if image and image.startswith("/covers/"):
                continue  # 已经是对的，幂等跳过

            tag = (tags or "").split(",")[0].strip()
            slug = TAG_SLUG.get(tag)
            if not slug:
                # 标签没识别出来，用分类兜底
                cat_name = CATEGORY_NAMES.get(category_id, "政策")
                slug = CATEGORY_SLUG.get(cat_name, "policy")

            counter[slug] = counter.get(slug, 0) + 1
            variant = (counter[slug] - 1) % 3 + 1
            plans.append((news_id, f"/covers/{slug}-{variant}.jpg"))

        print(f"共 {len(rows)} 条，需要回填 {len(plans)} 条")
        for slug, cnt in sorted(counter.items(), key=lambda x: -x[1]):
            print(f"  {slug:<12} {cnt} 条")

        if not apply:
            print("\n未写入（加 --apply 执行）")
            return

        for news_id, path in plans:
            await db.execute(update(News).where(News.id == news_id).values(image=path))
        await db.commit()
        print(f"\n已更新 {len(plans)} 条")


CATEGORY_NAMES: dict[int, str] = {}


async def load_category_names(db):
    from sqlalchemy import text
    rows = (await db.execute(text("SELECT id, name FROM news_category"))).all()
    CATEGORY_NAMES.update({r[0]: r[1] for r in rows})


async def run(apply: bool):
    async with AsyncSessionLocal() as db:
        await load_category_names(db)
    await main(apply)


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(run("--apply" in sys.argv))