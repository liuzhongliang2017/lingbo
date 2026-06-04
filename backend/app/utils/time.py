"""时间工具。"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

# 北京时间（UTC+8）
BEIJING_TZ = timezone(timedelta(hours=8)) if False else None  # type: ignore
from datetime import timedelta

BEIJING_TZ = timezone(timedelta(hours=8))


def utc_now() -> datetime:
    """当前 UTC 时间（带 tzinfo）。"""
    return datetime.now(tz=timezone.utc)


def beijing_now() -> datetime:
    """当前北京时间（带 tzinfo）。"""
    return datetime.now(tz=BEIJING_TZ)


def timestamp_ms(dt: datetime | None = None) -> int:
    """毫秒级 Unix 时间戳。"""
    if dt is None:
        dt = utc_now()
    return int(dt.timestamp() * 1000)


def format_datetime(dt: datetime | None, fmt: str = "%Y-%m-%d %H:%M:%S") -> str:
    """格式化 datetime 为字符串。None 时返回 '-'。"""
    if dt is None:
        return "-"
    return dt.strftime(fmt)


def parse_datetime(value: Any) -> datetime | None:
    """从字符串 / 时间戳 / datetime 中解析。"""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, tz=timezone.utc)
    if isinstance(value, str):
        try:
            # ISO 8601
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None
