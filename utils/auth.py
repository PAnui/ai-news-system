"""鉴权依赖：从 Authorization header 解析当前登录用户，兼容 Bearer 前缀和裸 token"""
from fastapi import Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession

from config.db_conf import get_db
from crud import users as user_crud
from utils.security import decode_access_token


async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    # 从 header 拿 Authorization
    auth = request.headers.get("Authorization", "")
    if not auth:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="未登录"
        )
    # 兼容两种格式："Bearer xxx" 和 "xxx"
    token = auth
    if auth.lower().startswith("bearer "):
        token = auth[7:]

    # 1. 解析 JWT 拿 user_id
    user_id = decode_access_token(token)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="登录已失效，请重新登录"
        )
    # 2. 查数据库确认这个 token 还在 user_token 表里
    db_token = await user_crud.get_token_by_value(db, token)
    if not db_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="登录已失效，请重新登录"
        )
    # 3. 查用户
    user = await user_crud.get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户不存在"
        )
    return user
