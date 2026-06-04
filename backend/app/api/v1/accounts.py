"""平台账号管理 API（含 B 站 OAuth）。"""
from __future__ import annotations

import uuid
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Query
from fastapi.responses import RedirectResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user
from app.core.exceptions import NotFoundError
from app.models.account import Account
from app.models.user import User
from app.schemas.account import (
    AccountOut,
    AccountUpdate,
    BilibiliCallbackIn,
    BilibiliLoginOut,
)
from app.schemas.common import MessageResponse, PageResponse
from app.services.bilibili.oauth import BilibiliOAuth

router = APIRouter()


# ============================================
# B 站 OAuth
# ============================================
@router.get(
    "/bilibili/login",
    response_model=BilibiliLoginOut,
    summary="B 站 OAuth - 步骤 1：生成授权 URL",
)
async def bilibili_login(
    user: User = Depends(get_current_active_user),
) -> BilibiliLoginOut:
    oauth = BilibiliOAuth()
    url, state = await oauth.build_authorize_url(str(user.id))
    return BilibiliLoginOut(authorize_url=url, state=state)


@router.get(
    "/bilibili/callback",
    summary="B 站 OAuth - 步骤 2：处理回调（GET，供浏览器跳转）",
    include_in_schema=False,
)
async def bilibili_callback_get(
    code: str = Query(...),
    state: str = Query(...),
    db: AsyncSession = Depends(),
):
    """浏览器跳转用的回调，重定向到前端。"""
    oauth = BilibiliOAuth()
    try:
        account = await oauth.handle_callback(db, code, state)
        # 成功：重定向到前端 success 页
        redirect_url = f"/accounts/success?id={account.id}"
        return RedirectResponse(url=redirect_url)
    except Exception as e:
        return RedirectResponse(url=f"/accounts/fail?error={str(e)}")


@router.post(
    "/bilibili/callback",
    response_model=AccountOut,
    summary="B 站 OAuth - 步骤 2：处理回调（POST，API 调用）",
)
async def bilibili_callback_post(
    data: BilibiliCallbackIn,
    db: AsyncSession = Depends(),
) -> AccountOut:
    """前端 SPA 可用 POST + body 形式提交。"""
    oauth = BilibiliOAuth()
    account = await oauth.handle_callback(db, data.code, data.state)
    return AccountOut.model_validate(account)


# ============================================
# 账号 CRUD
# ============================================
@router.get(
    "",
    response_model=PageResponse[AccountOut],
    summary="我的平台账号列表",
)
async def list_accounts(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    platform: str | None = Query(None, description="按平台过滤"),
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> PageResponse[AccountOut]:
    offset = (page - 1) * size
    base_query = select(Account).where(Account.user_id == user.id)
    count_query = select(func.count(Account.id)).where(Account.user_id == user.id)
    if platform:
        base_query = base_query.where(Account.platform == platform)
        count_query = count_query.where(Account.platform == platform)

    total = (await db.execute(count_query)).scalar() or 0
    result = await db.execute(
        base_query.order_by(Account.created_at.desc()).offset(offset).limit(size)
    )
    accounts = result.scalars().all()
    return PageResponse.build(
        items=[AccountOut.model_validate(a) for a in accounts],
        total=total,
        page=page,
        size=size,
    )


@router.get(
    "/{account_id}",
    response_model=AccountOut,
    summary="账号详情",
)
async def get_account(
    account_id: uuid.UUID,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> AccountOut:
    result = await db.execute(
        select(Account).where(
            Account.id == account_id,
            Account.user_id == user.id,
        )
    )
    account = result.scalar_one_or_none()
    if account is None:
        raise NotFoundError(f"账号不存在: {account_id}")
    return AccountOut.model_validate(account)


@router.patch(
    "/{account_id}",
    response_model=AccountOut,
    summary="更新账号",
)
async def update_account(
    account_id: uuid.UUID,
    data: AccountUpdate,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> AccountOut:
    result = await db.execute(
        select(Account).where(
            Account.id == account_id,
            Account.user_id == user.id,
        )
    )
    account = result.scalar_one_or_none()
    if account is None:
        raise NotFoundError(f"账号不存在: {account_id}")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(account, k, v)
    await db.commit()
    await db.refresh(account)
    return AccountOut.model_validate(account)


@router.delete(
    "/{account_id}",
    response_model=MessageResponse,
    summary="删除账号",
)
async def delete_account(
    account_id: uuid.UUID,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> MessageResponse:
    result = await db.execute(
        select(Account).where(
            Account.id == account_id,
            Account.user_id == user.id,
        )
    )
    account = result.scalar_one_or_none()
    if account is None:
        raise NotFoundError(f"账号不存在: {account_id}")
    await db.delete(account)
    await db.commit()
    return MessageResponse(message="已删除")


@router.post(
    "/{account_id}/refresh-token",
    response_model=AccountOut,
    summary="刷新 B 站 token",
)
async def refresh_token(
    account_id: uuid.UUID,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> AccountOut:
    result = await db.execute(
        select(Account).where(
            Account.id == account_id,
            Account.user_id == user.id,
        )
    )
    account = result.scalar_one_or_none()
    if account is None:
        raise NotFoundError(f"账号不存在: {account_id}")
    if account.platform != "bilibili":
        from app.core.exceptions import BusinessError

        raise BusinessError("当前仅支持 B 站 token 刷新")

    oauth = BilibiliOAuth()
    account = await oauth.refresh_access_token(account, db)
    return AccountOut.model_validate(account)
