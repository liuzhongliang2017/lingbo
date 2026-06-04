"""密码哈希 & JWT Token。

- 密码：bcrypt（passlib）
- Token：JWT（HS256，python-jose）
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config import settings
from app.core.exceptions import AuthenticationError

# ============================================
# 密码哈希
# ============================================
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12,
)


def hash_password(plain_password: str) -> str:
    """对明文密码做 bcrypt 哈希。"""
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """校验明文密码与哈希是否匹配。"""
    try:
        return pwd_context.verify(plain_password, password_hash)
    except Exception:
        return False


# ============================================
# JWT
# ============================================
def create_access_token(
    subject: str | uuid.UUID,
    *,
    expires_minutes: int | None = None,
    extra: dict[str, Any] | None = None,
) -> str:
    """生成 Access Token。

    Args:
        subject: 用户 ID（UUID 字符串）。
        expires_minutes: 过期分钟数，默认从 settings 取。
        extra: 额外 payload（如 plan、email 等）。
    """
    expire_minutes = expires_minutes or settings.JWT_EXPIRE_MINUTES
    now = datetime.now(tz=timezone.utc)
    expire = now + timedelta(minutes=expire_minutes)

    payload: dict[str, Any] = {
        "sub": str(subject),
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "type": "access",
        "jti": str(uuid.uuid4()),
    }
    if extra:
        payload.update(extra)

    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(
    subject: str | uuid.UUID,
    *,
    expires_days: int = 30,
) -> str:
    """生成 Refresh Token。"""
    now = datetime.now(tz=timezone.utc)
    expire = now + timedelta(days=expires_days)

    payload = {
        "sub": str(subject),
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "type": "refresh",
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict[str, Any]:
    """解码 JWT Token。失败抛 AuthenticationError。"""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        return payload
    except JWTError as e:
        raise AuthenticationError(f"Token 无效: {e!s}") from e


def verify_token_type(payload: dict[str, Any], expected_type: str) -> None:
    """校验 token 类型。"""
    token_type = payload.get("type")
    if token_type != expected_type:
        raise AuthenticationError(f"Token 类型错误，期望 {expected_type}，实际 {token_type}")


# ============================================
# 随机安全工具
# ============================================
def generate_token(length: int = 32) -> str:
    """生成 URL-safe 随机 token。"""
    return uuid.uuid4().hex[:length]


def generate_state() -> str:
    """生成 OAuth state（防 CSRF）。"""
    return uuid.uuid4().hex
