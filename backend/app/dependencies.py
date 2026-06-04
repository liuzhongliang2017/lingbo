"""FastAPI 依赖注入统一入口。"""
from __future__ import annotations

# Re-export 常用依赖
from app.api.deps import (
    get_current_active_user,
    get_current_user,
    get_db_session,
    get_optional_current_user,
    require_admin,
    require_plan,
)
from app.database import get_db
from app.redis_client import get_cache, get_redis

__all__ = [
    "get_db",
    "get_redis",
    "get_cache",
    "get_current_user",
    "get_current_active_user",
    "get_optional_current_user",
    "require_admin",
    "require_plan",
    "get_db_session",
]
