"""AI 脚本 schemas。"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import Field

from app.schemas.common import APIBaseModel


class ScriptCreate(APIBaseModel):
    """创建脚本生成请求。"""

    topic: str = Field(min_length=1, max_length=255)
    style: str = Field(
        default="news",
        description="脚本风格：news/recommend/story/sales/...",
    )
    source_hotspot_id: str | None = None
    reference_materials: dict[str, Any] | None = None
    duration_seconds: int = Field(default=60, ge=5, le=600)
    target_platform: str | None = "bilibili"
    model: str | None = None  # NULL = 路由自动选


class ScriptOut(APIBaseModel):
    """脚本响应。"""

    id: uuid.UUID
    user_id: uuid.UUID
    topic: str
    style: str
    source_hotspot_id: str | None
    duration_seconds: int
    target_platform: str | None
    content: str
    structured_output: dict[str, Any] | None
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cost_cny: float | None
    created_at: datetime


class ScriptGenerateAsyncOut(APIBaseModel):
    """异步脚本生成响应。"""

    task_id: str  # Celery task id
    script_id: uuid.UUID
    status: str = "pending"
