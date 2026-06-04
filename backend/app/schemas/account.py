"""平台账号 schemas。"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import Field

from app.schemas.common import APIBaseModel


class AccountBase(APIBaseModel):
    """账号基础字段。"""

    platform: str = Field(default="bilibili", description="平台标识")
    account_name: str = Field(min_length=1, max_length=64)
    account_id: str = Field(min_length=1, max_length=64)
    avatar_url: str | None = None


class AccountCreate(AccountBase):
    """创建账号请求（通常由 OAuth 回调自动填充）。"""

    extra_data: dict[str, Any] | None = None


class AccountUpdate(APIBaseModel):
    """更新账号请求。"""

    account_name: str | None = None
    is_default: bool | None = None
    status: str | None = None
    extra_data: dict[str, Any] | None = None


class AccountOut(AccountBase):
    """账号响应（脱敏：不返回 token）。"""

    id: uuid.UUID
    user_id: uuid.UUID
    status: str
    is_default: bool
    last_used_at: datetime | None = None
    extra_data: dict[str, Any] | None = None
    daily_publish_count: int = 0
    expires_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class BilibiliLoginOut(APIBaseModel):
    """B 站登录跳转 URL。"""

    authorize_url: str
    state: str


class BilibiliCallbackIn(APIBaseModel):
    """B 站回调参数。"""

    code: str
    state: str
