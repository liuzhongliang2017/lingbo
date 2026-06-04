"""用户管理 API（admin 视角 + 个人资料）。"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user, require_admin
from app.core.exceptions import NotFoundError
from app.models.account import Account
from app.models.publish import PublishTask
from app.models.user import User
from app.schemas.common import MessageResponse, PageResponse, Pagination
from app.schemas.user import UserOut, UserUpdate

router = APIRouter()


@router.get(
    "/me",
    response_model=UserOut,
    summary="我的资料",
)
async def get_me(user: User = Depends(get_current_active_user)) -> UserOut:
    return UserOut.model_validate(user)


@router.patch(
    "/me",
    response_model=UserOut,
    summary="更新我的资料",
)
async def update_me(
    data: UserUpdate,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> UserOut:
    updates = data.model_dump(exclude_unset=True)
    if "password" in updates:
        from app.core.security import hash_password

        updates["password_hash"] = hash_password(updates.pop("password"))
    for k, v in updates.items():
        setattr(user, k, v)
    await db.commit()
    await db.refresh(user)
    return UserOut.model_validate(user)


# ========== Admin 视角 ==========
@router.get(
    "",
    response_model=PageResponse[UserOut],
    summary="用户列表（admin）",
    dependencies=[Depends(require_admin)],
)
async def list_users(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    db: AsyncSession = Depends(),
) -> PageResponse[UserOut]:
    offset = (page - 1) * size
    total_result = await db.execute(select(func.count(User.id)))
    total = total_result.scalar() or 0
    result = await db.execute(
        select(User).order_by(User.created_at.desc()).offset(offset).limit(size)
    )
    users = result.scalars().all()
    return PageResponse.build(
        items=[UserOut.model_validate(u) for u in users],
        total=total,
        page=page,
        size=size,
    )


@router.get(
    "/{user_id}",
    response_model=UserOut,
    summary="用户详情（admin）",
    dependencies=[Depends(require_admin)],
)
async def get_user(user_id: uuid.UUID, db: AsyncSession = Depends()) -> UserOut:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise NotFoundError(f"用户不存在: {user_id}")
    return UserOut.model_validate(user)


@router.delete(
    "/{user_id}",
    response_model=MessageResponse,
    summary="删除用户（admin）",
    dependencies=[Depends(require_admin)],
)
async def delete_user(user_id: uuid.UUID, db: AsyncSession = Depends()) -> MessageResponse:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise NotFoundError(f"用户不存在: {user_id}")
    await db.delete(user)
    await db.commit()
    return MessageResponse(message="已删除")
