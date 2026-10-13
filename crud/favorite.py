from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from models.favorite import Favorite
from models.news import News


# 查某用户是否收藏了某条新闻
async def get_favorite(db: AsyncSession, user_id: int, news_id: int):
    query = select(Favorite).where(
        Favorite.user_id == user_id,
        Favorite.news_id == news_id
    )
    result = await db.execute(query)
    return result.scalar_one_or_none()


# 添加收藏
async def add_favorite(db: AsyncSession, user_id: int, news_id: int):
    fav = Favorite(user_id=user_id, news_id=news_id)
    db.add(fav)
    await db.commit()
    return fav


# 取消收藏
async def remove_favorite(db: AsyncSession, user_id: int, news_id: int):
    stmt = delete(Favorite).where(
        Favorite.user_id == user_id,
        Favorite.news_id == news_id
    )
    result = await db.execute(stmt)
    await db.commit()
    return result.rowcount > 0


# 获取用户收藏列表（关联新闻表，按收藏时间倒序）
async def get_user_favorites(db: AsyncSession, user_id: int, skip: int = 0, limit: int = 20):
    query = (
        select(Favorite, News)
        .join(News, Favorite.news_id == News.id)
        .where(Favorite.user_id == user_id)
        .order_by(Favorite.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(query)
    return result.all()


# 统计用户收藏总数
async def count_user_favorites(db: AsyncSession, user_id: int):
    query = select(func.count(Favorite.id)).where(Favorite.user_id == user_id)
    return await db.scalar(query)


# 清空用户所有收藏
async def clear_user_favorites(db: AsyncSession, user_id: int):
    stmt = delete(Favorite).where(Favorite.user_id == user_id)
    result = await db.execute(stmt)
    await db.commit()
    return result.rowcount
