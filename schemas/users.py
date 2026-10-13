from typing import Optional
from pydantic import BaseModel


# ============ 请求体 ============

# 用户注册请求体
class UserRequest(BaseModel):
    username: str
    password: str


# 用户登录请求体
class UserLogin(BaseModel):
    username: str
    password: str


# 修改用户信息请求体（全可选，传啥改啥）
class UserUpdate(BaseModel):
    nickname: Optional[str] = None
    avatar: Optional[str] = None
    gender: Optional[str] = None
    bio: Optional[str] = None


# 修改密码请求体
class PasswordChange(BaseModel):
    old_password: str
    new_password: str


# ============ 响应体 ============

# 用户信息（返回给前端，不含密码）
class UserInfo(BaseModel):
    id: int
    username: str
    nickname: Optional[str] = None
    avatar: Optional[str] = None
    gender: Optional[str] = None
    bio: Optional[str] = None

    class Config:
        from_attributes = True
