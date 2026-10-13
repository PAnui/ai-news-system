from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.users import User, UserToken
from schemas.users import UserRequest
from utils import security


# ============ 用户相关 ============

# 根据用户名查询数据库
async def get_user_by_username(db: AsyncSession, username: str):
    query = select(User).where(User.username == username)
    result = await db.execute(query)
    return result.scalar_one_or_none()


# 根据用户 ID 查询
async def get_user_by_id(db: AsyncSession, user_id: int):
    query = select(User).where(User.id == user_id)
    result = await db.execute(query)
    return result.scalar_one_or_none()


# 创建用户
async def create_user(db: AsyncSession, user_data: UserRequest):
    # 先密码加密处理 → add
    hashed_password = security.get_hash_password(user_data.password)
    user = User(username=user_data.username, password=hashed_password)
    db.add(user)
    await db.commit()
    await db.refresh(user)  # 从数据库读回最新的 user
    return user


# 更新用户信息
async def update_user(db: AsyncSession, user: User, update_data: dict):
    for key, value in update_data.items():
        if value is not None and hasattr(user, key):
            setattr(user, key, value)
    await db.commit()
    await db.refresh(user)
    return user


# 更新密码
async def update_password(db: AsyncSession, user: User, new_password: str):
    user.password = security.get_hash_password(new_password)
    await db.commit()
    return user


# ============ Token 相关 ============

# 存 token 到 user_token 表
async def create_user_token(db: AsyncSession, user_id: int, token: str, expires_at: datetime):
    db_token = UserToken(user_id=user_id, token=token, expires_at=expires_at)
    db.add(db_token)
    await db.commit()
    return db_token


# 根据 token 值查记录
async def get_token_by_value(db: AsyncSession, token: str):
    query = select(UserToken).where(UserToken.token == token)
    result = await db.execute(query)
    return result.scalar_one_or_none()
