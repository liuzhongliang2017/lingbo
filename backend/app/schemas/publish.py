"""发布任务 schemas。"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import Field

from app.schemas.common import APIBaseModel


class TargetAccount(APIBaseModel):
    """目标账号。"""

    account_id: uuid.UUID
    platform: str = "bilibili"
    platform_options: dict[str, Any] | None = None


class PublishTaskCreate(APIBaseModel):
    """创建发布任务。"""

    video_id: uuid.UUID | None = Field(default=None, description="关联视频；不传则纯文本")
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    tags: list[str] | None = None
    cover_url: str | None = None
    target_accounts: list[TargetAccount] = Field(min_length=1, max_length=20)
    schedule_at: datetime | None = Field(
        default=None, description="排期时间；NULL 表示立即"
    )
    platform_options: dict[str, Any] | None = None
    extra_data: dict[str, Any] | None = None


class PublishTaskUpdate(APIBaseModel):
    """更新发布任务（编辑未发布 / 重试）。"""

    title: str | None = None
    description: str | None = None
    tags: list[str] | None = None
    cover_url: str | None = None
    target_accounts: list[TargetAccount] | None = None
    schedule_at: datetime | None = None


class PublishResultItem(APIBaseModel):
    """单平台发布结果。"""

    account_id: uuid.UUID
    platform: str
    status: str  # success / failed
    remote_id: str | None = None  # 平台侧视频 ID / BV 号
    remote_url: str | None = None
    error: str | None = None
    finished_at: datetime | None = None


class PublishTaskOut(APIBaseModel):
    """发布任务响应。"""

    id: uuid.UUID
    user_id: uuid.UUID
    video_id: uuid.UUID | None
    title: str
    description: str | None
    tags: list[str] | None
    cover_url: str | None
    target_accounts: list[dict[str, Any]]
    platform_options: dict[str, Any] | None
    schedule_at: datetime | None
    status: str
    publish_results: dict[str, Any] | None
    error_message: str | None
    retry_count: int
    confirmed_at: datetime | None
    published_at: datetime | None
    celery_task_id: str | None
    created_at: datetime
    updated_at: datetime


class PublishConfirmIn(APIBaseModel):
    """用户最终确认发布。"""

    confirmed: bool = True


class PublishRetryIn(APIBaseModel):
    """重试发布。"""

    target_accounts: list[uuid.UUID] | None = None  # NULL = 重试所有失败账号
