"""发布任务 API。"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user
from app.core.exceptions import NotFoundError
from app.models.publish import PublishStatus, PublishTask
from app.models.user import User
from app.schemas.common import MessageResponse, PageResponse
from app.schemas.publish import (
    PublishConfirmIn,
    PublishTaskCreate,
    PublishTaskOut,
    PublishTaskUpdate,
)
from app.services.publish_service import PublishService

router = APIRouter()


@router.post(
    "",
    response_model=PublishTaskOut,
    status_code=201,
    summary="创建发布任务",
)
async def create_task(
    data: PublishTaskCreate,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> PublishTaskOut:
    service = PublishService(db)
    task = await service.create_task(user.id, data)
    return PublishTaskOut.model_validate(task)


@router.get(
    "",
    response_model=PageResponse[PublishTaskOut],
    summary="发布任务列表",
)
async def list_tasks(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    status_filter: str | None = Query(None, alias="status"),
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> PageResponse[PublishTaskOut]:
    offset = (page - 1) * size
    base_q = select(PublishTask).where(PublishTask.user_id == user.id)
    count_q = select(func.count(PublishTask.id)).where(PublishTask.user_id == user.id)
    if status_filter:
        base_q = base_q.where(PublishTask.status == status_filter)
        count_q = count_q.where(PublishTask.status == status_filter)

    total = (await db.execute(count_q)).scalar() or 0
    result = await db.execute(
        base_q.order_by(PublishTask.created_at.desc()).offset(offset).limit(size)
    )
    tasks = result.scalars().all()
    return PageResponse.build(
        items=[PublishTaskOut.model_validate(t) for t in tasks],
        total=total,
        page=page,
        size=size,
    )


@router.get(
    "/{task_id}",
    response_model=PublishTaskOut,
    summary="任务详情",
)
async def get_task(
    task_id: uuid.UUID,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> PublishTaskOut:
    service = PublishService(db)
    task = await service._get_user_task(user.id, task_id)
    return PublishTaskOut.model_validate(task)


@router.patch(
    "/{task_id}",
    response_model=PublishTaskOut,
    summary="编辑任务",
)
async def update_task(
    task_id: uuid.UUID,
    data: PublishTaskUpdate,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> PublishTaskOut:
    service = PublishService(db)
    task = await service.update_task(user.id, task_id, data)
    return PublishTaskOut.model_validate(task)


@router.post(
    "/{task_id}/prepare",
    response_model=PublishTaskOut,
    summary="开始准备（pending → preparing → awaiting_confirm）",
)
async def prepare_task(
    task_id: uuid.UUID,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> PublishTaskOut:
    service = PublishService(db)
    task = await service.start_preparing(user.id, task_id)
    return PublishTaskOut.model_validate(task)


@router.post(
    "/{task_id}/confirm",
    response_model=PublishTaskOut,
    summary="⭐ 用户确认发布（awaiting_confirm → publishing）",
)
async def confirm_task(
    task_id: uuid.UUID,
    data: PublishConfirmIn,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> PublishTaskOut:
    """最终确认发布。⚠️ 这是合规护城河：技术可以全自动，但最后一步必须人工确认。"""
    if not data.confirmed:
        # 取消确认
        service = PublishService(db)
        task = await service.cancel_task(user.id, task_id)
        return PublishTaskOut.model_validate(task)

    service = PublishService(db)
    task = await service.confirm_and_publish(user.id, task_id)
    return PublishTaskOut.model_validate(task)


@router.post(
    "/{task_id}/cancel",
    response_model=PublishTaskOut,
    summary="取消任务",
)
async def cancel_task(
    task_id: uuid.UUID,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> PublishTaskOut:
    service = PublishService(db)
    task = await service.cancel_task(user.id, task_id)
    return PublishTaskOut.model_validate(task)


@router.post(
    "/{task_id}/retry",
    response_model=PublishTaskOut,
    summary="重试失败任务",
)
async def retry_task(
    task_id: uuid.UUID,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> PublishTaskOut:
    service = PublishService(db)
    task = await service.retry_failed(user.id, task_id)
    return PublishTaskOut.model_validate(task)


@router.delete(
    "/{task_id}",
    response_model=MessageResponse,
    summary="删除任务",
)
async def delete_task(
    task_id: uuid.UUID,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> MessageResponse:
    service = PublishService(db)
    task = await service._get_user_task(user.id, task_id)
    if task.status in (PublishStatus.PUBLISHING,):
        from app.core.exceptions import BusinessError

        raise BusinessError("正在发布的任务不能删除")
    await db.delete(task)
    await db.commit()
    return MessageResponse(message="已删除")
