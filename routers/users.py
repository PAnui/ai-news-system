from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from config.db_conf import get_db
from crud import users as user_crud
from models.users import User
from schemas.users import UserRequest, UserLogin, UserUpdate, PasswordChange
from utils import security
from utils.auth import get_current_user
from utils.response import success_response

# 用户模块路由：前缀 /api/user，Swagger 分组标签 users
router = APIRouter(prefix="/api/user", tags=["users"])


def _user_to_info(user: User) -> dict:
    """把 ORM User 对象转成返回给前端的 dict（不带密码）"""
    return {
        "id": user.id,
        "username": user.username,
        "nickname": user.nickname,
        "avatar": user.avatar,
        "gender": user.gender,
        "bio": user.bio
    }


@router.post("/register")
async def register(user_data: UserRequest, db: AsyncSession = Depends(get_db)):
    """用户注册：查重 → 创建用户 → 返回基本信息"""
    # 1. 用户名不能重复
    existing = await user_crud.get_user_by_username(db, user_data.username)
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="用户名已存在")
    # 2. 创建用户
    user = await user_crud.create_user(db, user_data)
    return success_response(
        data={"userInfo": _user_to_info(user)},
        message="注册成功"
    )


@router.post("/login")
async def login(user_data: UserLogin, db: AsyncSession = Depends(get_db)):
    """用户登录：查用户 → 校验密码 → 生成 token → 存表 → 返回"""
    # 1. 查用户
    user = await user_crud.get_user_by_username(db, user_data.username)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")
    # 2. 校验密码
    if not security.verify_password(user_data.password, user.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")
    # 3. 生成 JWT
    token, expire = security.create_access_token(user.id)
    # 4. 存到 user_token 表
    await user_crud.create_user_token(db, user.id, token, expire)
    return success_response(
        data={"token": token, "userInfo": _user_to_info(user)},
        message="登录成功"
    )


@router.get("/me")
async def get_me(current_user: User = Depends(get_current_user)):
    """获取当前登录用户信息"""
    return success_response(data=_user_to_info(current_user))


@router.put("/me")
async def update_me(
    update_data: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """修改当前用户信息（昵称/头像/性别/简介）"""
    user = await user_crud.update_user(db, current_user, update_data.model_dump(exclude_unset=True))
    return success_response(data=_user_to_info(user), message="更新成功")


@router.put("/me/password")
async def change_password(
    data: PasswordChange,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """修改密码：先校验旧密码，再更新"""
    if not security.verify_password(data.old_password, current_user.password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="旧密码错误")
    await user_crud.update_password(db, current_user, data.new_password)
    return success_response(message="密码修改成功")
