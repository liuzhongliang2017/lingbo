"""认证相关 API。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.user import (
    ChangePasswordIn,
    RefreshTokenIn,
    TokenPayload,
    UserCreate,
    UserLogin,
    UserOut,
)
from app.services.auth_service import AuthService

router = APIRouter()


@router.post(
    "/register",
    response_model=TokenPayload,
    status_code=status.HTTP_201_CREATED,
    summary="用户注册",
)
async def register(
    data: UserCreate,
    db: AsyncSession = Depends(),
) -> TokenPayload:
    service = AuthService(db)
    user = await service.register(data)
    access, refresh = (
        # 复用 login 逻辑产生 token
        await service.login(data.email, data.password)
    )[1:]
    return TokenPayload(
        access_token=access,
        refresh_token=refresh,
        expires_in=service.access_token_expire_seconds(),
        user=UserOut.model_validate(user),
    )


@router.post(
    "/login",
    response_model=TokenPayload,
    summary="用户登录",
)
async def login(
    data: UserLogin,
    db: AsyncSession = Depends(),
) -> TokenPayload:
    service = AuthService(db)
    user, access, refresh = await service.login(data.email, data.password)
    return TokenPayload(
        access_token=access,
        refresh_token=refresh,
        expires_in=service.access_token_expire_seconds(),
        user=UserOut.model_validate(user),
    )


@router.post(
    "/refresh",
    response_model=TokenPayload,
    summary="刷新 Token",
)
async def refresh(
    data: RefreshTokenIn,
    db: AsyncSession = Depends(),
) -> TokenPayload:
    service = AuthService(db)
    access, new_refresh = await service.refresh(data.refresh_token)
    # 查 user 用于返回
    from app.core.security import decode_token, verify_token_type
    import uuid as _uuid
    from sqlalchemy import select

    payload = decode_token(data.refresh_token)
    verify_token_type(payload, "refresh")
    user_id = _uuid.UUID(payload["sub"])
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one()

    return TokenPayload(
        access_token=access,
        refresh_token=new_refresh,
        expires_in=service.access_token_expire_seconds(),
        user=UserOut.model_validate(user),
    )


@router.get(
    "/me",
    response_model=UserOut,
    summary="当前用户信息",
)
async def me(user: User = Depends(get_current_active_user)) -> UserOut:
    return UserOut.model_validate(user)


@router.post(
    "/change-password",
    response_model=MessageResponse,
    summary="修改密码",
)
async def change_password(
    data: ChangePasswordIn,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> MessageResponse:
    service = AuthService(db)
    await service.change_password(user, data.old_password, data.new_password)
    return MessageResponse(message="密码已更新")


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="登出（客户端清除 token 即可，服务端可选黑名单）",
)
async def logout(_: User = Depends(get_current_active_user)) -> MessageResponse:
    # TODO: 可选实现 token 黑名单
    return MessageResponse(message="已登出")
