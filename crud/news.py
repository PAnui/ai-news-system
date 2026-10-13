from fastapi.encoders import jsonable_encoder
from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession
from models.news import Category, News
from cache.news_cache import (
    get_cached_categories, set_cache_categories,
    get_cached_news_list, set_cache_news_list
)


async def get_categories(db: AsyncSession, skip: int = 0, limit: int = 100):
    # 旁路缓存策略：先查 Redis
    cached = await get_cached_categories()
    if cached:
        return cached
    # 缓存没有，从数据库查
    stmt = select(Category).offset(skip).limit(limit)
    result = await db.execute(stmt)
    categories = result.scalars().all()
    # 写入缓存
    if categories:
        categories = jsonable_encoder(categories)
        await set_cache_categories(categories)

    # 返回数据
    return categories


async def get_news_list(db: AsyncSession, category_id: int, skip: int = 0, limit: int = 10):
    # 旁路缓存：先查 Redis
    cached = await get_cached_news_list(category_id, skip, limit)
    if cached:
        return cached
    # 缓存没有，从数据库查
    stmt = select(News).where(News.category_id == category_id).offset(skip).limit(limit)
    result = await db.execute(stmt)
    news_list = result.scalars().all()
    # 写入缓存
    if news_list:
        await set_cache_news_list(category_id, skip, limit, jsonable_encoder(news_list))
    return news_list


async def get_news_count(db: AsyncSession, category_id: int):
    # 查询的是指定分类下的新闻数量
    stmt = select(func.count(News.id)).where(News.category_id == category_id)
    result = await db.execute(stmt)
    return result.scalar_one() # 只能有一个结果，否则报错


async def get_news_detail(db: AsyncSession, news_id: int):
    stmt = select(News).where(News.id == news_id)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def increase_news_views(db: AsyncSession, news_id: int):
    stmt = update(News).where(News.id == news_id).values(views=News.views + 1)
    result = await db.execute(stmt)
    await db.commit()
    # 更新 → 检查数据库是否真的命中了数据 → 命中了返回True
    return result.rowcount > 0


async def get_related_news(db: AsyncSession, category_id: int, news_id: int, limit: int = 5):
    # 相关推荐：同分类下的其他新闻，排除当前这条，取 limit 条
    stmt = (select(News)
            .where(News.category_id == category_id, News.id != news_id)
            .limit(limit))
    result = await db.execute(stmt)
    return result.scalars().all()


async def search_news_by_keyword(db: AsyncSession, keyword: str, limit: int = 3):
    """根据关键词搜索新闻（RAG用），返回相关新闻内容"""
    stmt = (select(News)
            .where(News.title.contains(keyword) | News.description.contains(keyword) | News.content.contains(keyword))
            .limit(limit))
    result = await db.execute(stmt)
    return result.scalars().all()


async def get_news_by_tag(db: AsyncSession, tag: str, skip: int = 0, limit: int = 10):
    """按标签筛选新闻"""
    stmt = (select(News)
            .where(News.tags.contains(tag))
            .order_by(News.publish_time.desc())
            .offset(skip).limit(limit))
    result = await db.execute(stmt)
    return result.scalars().all()
