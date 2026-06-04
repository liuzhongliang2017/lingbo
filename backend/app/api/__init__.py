"""FastAPI 公共依赖。"""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthenticationError, AuthorizationError
from app.core.security import decode_token, verify_token_type
from app.database import get_db
from app.models.user import User

# ============================================
# 认证
# ============================================
_bearer_scheme = HTTPBearer(auto_error=False, description="JWT Bearer Token")


async def get_db_session(
    db: AsyncSession = Depends(get_db),
) -> AsyncSession:
    """DB Session 依赖（直接返回，便于 service 复用）。"""
    return db


async def _extract_user_id_from_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> dict:
    if credentials is None or not credentials.credentials:
        raise AuthenticationError("缺少认证凭证")
    payload = decode_token(credentials.credentials)
    verify_token_type(payload, "access")
    return payload


async def get_current_user(
    payload: dict = Depends(_extract_user_id_from_token),
    db: AsyncSession = Depends(get_db),
) -> User:
    """获取当前登录用户。"""
    user_id_str = payload.get("sub")
    if not user_id_str:
        raise AuthenticationError("Token 中缺少 sub")

    try:
        user_id = uuid.UUID(user_id_str)
    except ValueError as e:
        raise AuthenticationError("sub 格式错误") from e

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if user is None:
        raise AuthenticationError("用户不存在")
    if not user.is_active:
        raise AuthenticationError("账号已停用")
    return user


async def get_current_active_user(
    user: User = Depends(get_current_user),
) -> User:
    """当前用户（已校验 is_active）。"""
    return user


async def get_optional_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User | None:
    """可选用户（Token 无效时返回 None，用于公开接口）。"""
    if not credentials or not credentials.credentials:
        return None
    try:
        payload = decode_token(credentials.credentials)
        user_id = uuid.UUID(payload.get("sub", ""))
    except Exception:
        return None
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


# ============================================
# 权限
# ============================================
async def require_admin(
    user: User = Depends(get_current_active_user),
) -> User:
    """要求管理员权限。"""
    if not user.is_admin:
        raise AuthorizationError("需要管理员权限")
    return user


def require_plan(*allowed_plans: str):
    """要求特定订阅档位。"""
    async def _checker(
        user: User = Depends(get_current_active_user),
    ) -> User:
        if user.plan not in allowed_plans:
            raise AuthorizationError(
                f"此功能需要 {','.join(allowed_plans)} 订阅，当前为 {user.plan}"
            )
        return user

    return _checker


# ============================================
# 其他
# ============================================
async def get_request_id(
    x_request_id: Annotated[str | None, Header()] = None,
) -> str | None:
    """读取请求 ID。"""
    return x_request_id
