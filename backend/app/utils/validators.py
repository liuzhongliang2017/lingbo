"""通用校验工具。"""
from __future__ import annotations

import re

# RFC 5322 简化版
_EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")

# 中国大陆手机号
_PHONE_RE = re.compile(r"^1[3-9]\d{9}$")

# 危险字符
_UNSAFE_FILENAME_RE = re.compile(r'[<>:"/\\|?*\x00-\x1F]')


def is_valid_email(email: str | None) -> bool:
    """校验邮箱格式。"""
    if not email:
        return False
    return bool(_EMAIL_RE.match(email))


def validate_phone(phone: str | None) -> bool:
    """校验中国大陆手机号。"""
    if not phone:
        return False
    return bool(_PHONE_RE.match(phone))


def is_valid_url(url: str | None) -> bool:
    """校验 URL 格式（http/https）。"""
    if not url:
        return False
    from urllib.parse import urlparse

    try:
        result = urlparse(url)
        return result.scheme in ("http", "https") and bool(result.netloc)
    except Exception:
        return False


def sanitize_filename(name: str, max_length: int = 200) -> str:
    """清理文件名中的危险字符。"""
    if not name:
        return "untitled"
    # 替换危险字符
    safe = _UNSAFE_FILENAME_RE.sub("_", name)
    # 去掉首尾空白和点
    safe = safe.strip().strip(".")
    # 截断
    if len(safe) > max_length:
        # 保留扩展名
        if "." in safe:
            base, ext = safe.rsplit(".", 1)
            ext = "." + ext
            safe = base[: max_length - len(ext)] + ext
        else:
            safe = safe[:max_length]
    return safe or "untitled"


def mask_string(value: str, visible: int = 4, mask_char: str = "*") -> str:
    """脱敏字符串（保留前 N 位 + 后 N 位）。"""
    if not value:
        return ""
    if len(value) <= visible * 2:
        return mask_char * len(value)
    return value[:visible] + mask_char * (len(value) - visible * 2) + value[-visible:]
