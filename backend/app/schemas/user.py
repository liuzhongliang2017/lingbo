"""用户相关 schemas。"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import EmailStr, Field

from app.schemas.common import APIBaseModel


class UserBase(APIBaseModel):
    """用户基础字段。"""

    email: EmailStr
    name: str = Field(min_length=1, max_length=64)
    company: str | None = Field(default=None, max_length=128)
    avatar_url: str | None = None


class UserCreate(UserBase):
    """用户注册请求。"""

    password: str = Field(min_length=8, max_length=128, description="密码，至少 8 位")


class UserLogin(APIBaseModel):
    """用户登录请求。"""

    email: EmailStr
    password: str


class UserUpdate(APIBaseModel):
    """用户更新请求（所有字段可选）。"""

    name: str | None = Field(default=None, min_length=1, max_length=64)
    company: str | None = Field(default=None, max_length=128)
    avatar_url: str | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)


class UserOut(UserBase):
    """用户响应。"""

    id: uuid.UUID
    plan: str = "free"
    is_active: bool = True
    is_admin: bool = False
    created_at: datetime
    last_login_at: datetime | None = None


class TokenPayload(APIBaseModel):
    """Token 响应。"""

    access_token: str
    refresh_token: str | None = None
    token_type: str = "Bearer"
    expires_in: int  # 秒
    user: UserOut


class RefreshTokenIn(APIBaseModel):
    """刷新 Token 请求。"""

    refresh_token: str


class ChangePasswordIn(APIBaseModel):
    """修改密码请求。"""

    old_password: str
    new_password: str = Field(min_length=8, max_length=128)
