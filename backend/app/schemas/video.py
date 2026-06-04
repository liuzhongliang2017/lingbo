"""AI 视频 schemas。"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import Field

from app.schemas.common import APIBaseModel


class VideoCreate(APIBaseModel):
    """创建视频生成请求。"""

    script_id: uuid.UUID | None = None
    prompt: str = Field(min_length=1, max_length=2000)
    negative_prompt: str | None = None
    reference_image_url: str | None = None
    model: str = Field(
        default="kling-v1",
        description="kling-v1/kling-v2-5-turbo/kling-v2-6-pro/jimeng-3-0/vidu-2-0",
    )
    duration_seconds: int = Field(default=10, ge=4, le=120)
    resolution: str = Field(default="720P", description="512P/720P/1080P")
    model_params: dict[str, Any] | None = None


class VideoOut(APIBaseModel):
    """视频响应。"""

    id: uuid.UUID
    user_id: uuid.UUID
    script_id: uuid.UUID | None
    prompt: str
    negative_prompt: str | None
    reference_image_url: str | None
    model: str
    model_params: dict[str, Any] | None
    status: str
    video_url: str | None
    cover_url: str | None
    duration_seconds: int
    resolution: str | None
    remote_task_id: str | None
    error_message: str | None
    cost_cny: float | None
    file_size: int
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class VideoGenerateAsyncOut(APIBaseModel):
    """异步视频生成响应。"""

    task_id: str
    video_id: uuid.UUID
    status: str = "pending"
