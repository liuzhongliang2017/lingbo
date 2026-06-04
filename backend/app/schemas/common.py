"""通用 schemas。"""
from __future__ import annotations

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class APIBaseModel(BaseModel):
    """所有 schema 继承的基类。"""

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        use_enum_values=True,
        str_strip_whitespace=True,
    )


class MessageResponse(APIBaseModel):
    """通用消息响应。"""

    code: int = 0
    message: str = "success"
    data: Any | None = None


class ErrorResponse(APIBaseModel):
    """错误响应。"""

    code: int
    message: str
    data: Any | None = None


class Pagination(APIBaseModel):
    """分页参数。"""

    page: int = Field(default=1, ge=1, le=10000, description="页码（从 1 开始）")
    size: int = Field(default=20, ge=1, le=200, description="每页大小")


class PageResponse(APIBaseModel, Generic[T]):
    """分页响应。"""

    items: list[T]
    total: int
    page: int
    size: int
    pages: int

    @classmethod
    def build(cls, items: list[T], total: int, page: int, size: int) -> "PageResponse[T]":
        pages = (total + size - 1) // size if size else 0
        return cls(items=items, total=total, page=page, size=size, pages=pages)


class HealthResponse(APIBaseModel):
    """健康检查响应。"""

    status: str
    version: str
    env: str
    components: dict[str, Any]
    uptime_seconds: float
