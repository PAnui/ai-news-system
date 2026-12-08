from fastapi.encoders import jsonable_encoder
from sqlalchemy import select, func, update, or_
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


# ============ RAG 检索：多关键词 OR 匹配 ============
async def search_news_by_keywords(db: AsyncSession, keywords: list[str], limit: int = 4):
    """多关键词 OR 召回：命中任意一个词即算相关，按命中数与时间排序"""
    if not keywords:
        return []
    conds = []
    for kw in keywords[:8]:
        conds.append(News.title.contains(kw))
        conds.append(News.description.contains(kw))
        conds.append(News.content.contains(kw))
    stmt = (select(News)
            .where(or_(*conds))
            .order_by(News.publish_time.desc())
            .limit(limit))
    result = await db.execute(stmt)
    return result.scalars().all()


async def search_news_by_tag(db: AsyncSession, tag: str, limit: int = 4):
    """按标签召回（RAG用）"""
    stmt = (select(News)
            .where(News.tags.contains(tag))
            .order_by(News.views.desc())
            .limit(limit))
    result = await db.execute(stmt)
    return result.scalars().all()


async def get_news_by_ids(db: AsyncSession, ids: list[int]):
    """按给定 id 顺序取新闻（向量检索结果要保持相似度排序）"""
    if not ids:
        return []
    stmt = select(News).where(News.id.in_(ids))
    rows = (await db.execute(stmt)).scalars().all()
    order = {news_id: i for i, news_id in enumerate(ids)}
    return sorted(rows, key=lambda n: order.get(n.id, 999))


async def get_latest_news(db: AsyncSession, limit: int = 3):
    """兜底：取最新的几条新闻，保证 RAG 始终有上下文"""
    stmt = select(News).order_by(News.publish_time.desc()).limit(limit)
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


async def get_news_count_by_tag(db: AsyncSession, tag: str):
    """统计某个标签下的新闻数量"""
    stmt = select(func.count(News.id)).where(News.tags.contains(tag))
    result = await db.execute(stmt)
    return result.scalar_one()


# ============ 站内搜索 ============

async def search_news(db: AsyncSession, keyword: str, skip: int = 0, limit: int = 10):
    """按标题搜索，标题没命中时用摘要兜底；标题命中的排在前面"""
    kw = keyword.strip()
    stmt = (
        select(News)
        .where(or_(News.title.contains(kw), News.description.contains(kw)))
        .order_by(News.title.contains(kw).desc(), News.publish_time.desc())
        .offset(skip).limit(limit)
    )
    result = await db.execute(stmt)
    return result.scalars().all()


async def search_news_count(db: AsyncSession, keyword: str):
    """搜索结果总数"""
    kw = keyword.strip()
    stmt = select(func.count(News.id)).where(
        or_(News.title.contains(kw), News.description.contains(kw))
    )
    result = await db.execute(stmt)
    return result.scalar_one()
