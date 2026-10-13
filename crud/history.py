from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.history import History
from models.news import News


# 添加一条浏览记录
async def add_history(db: AsyncSession, user_id: int, news_id: int):
    h = History(user_id=user_id, news_id=news_id)
    db.add(h)
    await db.commit()
    return h


# 获取用户浏览历史列表（关联新闻，按浏览时间倒序）
async def get_user_history(db: AsyncSession, user_id: int, skip: int = 0, limit: int = 20):
    query = (
        select(History, News)
        .join(News, History.news_id == News.id)
        .where(History.user_id == user_id)
        .order_by(History.view_time.desc())
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(query)
    return result.all()


# 统计浏览历史总数
async def count_user_history(db: AsyncSession, user_id: int):
    query = select(func.count(History.id)).where(History.user_id == user_id)
    return await db.scalar(query)


# 删除单条浏览记录
async def remove_history(db: AsyncSession, history_id: int, user_id: int):
    stmt = delete(History).where(History.id == history_id, History.user_id == user_id)
    result = await db.execute(stmt)
    await db.commit()
    return result.rowcount > 0


# 清空用户所有浏览历史
async def clear_user_history(db: AsyncSession, user_id: int):
    stmt = delete(History).where(History.user_id == user_id)
    result = await db.execute(stmt)
    await db.commit()
    return result.rowcount
