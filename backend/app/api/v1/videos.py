"""AI 视频生成 API。"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user
from app.core.exceptions import NotFoundError
from app.models.user import User
from app.models.video import Video, VideoStatus
from app.schemas.common import MessageResponse, PageResponse
from app.schemas.video import VideoCreate, VideoGenerateAsyncOut, VideoOut

router = APIRouter()


@router.post(
    "/generate",
    response_model=VideoGenerateAsyncOut,
    status_code=202,
    summary="异步生成 AI 视频（入队 Celery）",
)
async def generate_video(
    data: VideoCreate,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> VideoGenerateAsyncOut:
    video = Video(
        user_id=user.id,
        script_id=data.script_id,
        prompt=data.prompt,
        negative_prompt=data.negative_prompt,
        reference_image_url=data.reference_image_url,
        model=data.model,
        model_params={
            "duration_seconds": data.duration_seconds,
            "resolution": data.resolution,
            **(data.model_params or {}),
        },
        duration_seconds=data.duration_seconds,
        resolution=data.resolution,
        status=VideoStatus.PENDING,
    )
    db.add(video)
    await db.commit()
    await db.refresh(video)

    from app.tasks.video import generate_video as task_gen_video

    celery_task = task_gen_video.delay(str(video.id))
    video.celery_task_id = celery_task.id  # type: ignore[attr-defined]
    await db.commit()

    return VideoGenerateAsyncOut(
        task_id=celery_task.id,
        video_id=video.id,
        status="pending",
    )


@router.get(
    "",
    response_model=PageResponse[VideoOut],
    summary="我的视频列表",
)
async def list_videos(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    status_filter: str | None = Query(None, alias="status"),
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> PageResponse[VideoOut]:
    offset = (page - 1) * size
    base_q = select(Video).where(Video.user_id == user.id)
    count_q = select(func.count(Video.id)).where(Video.user_id == user.id)
    if status_filter:
        base_q = base_q.where(Video.status == status_filter)
        count_q = count_q.where(Video.status == status_filter)

    total = (await db.execute(count_q)).scalar() or 0
    result = await db.execute(
        base_q.order_by(Video.created_at.desc()).offset(offset).limit(size)
    )
    videos = result.scalars().all()
    return PageResponse.build(
        items=[VideoOut.model_validate(v) for v in videos],
        total=total,
        page=page,
        size=size,
    )


@router.get(
    "/{video_id}",
    response_model=VideoOut,
    summary="视频详情",
)
async def get_video(
    video_id: uuid.UUID,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> VideoOut:
    result = await db.execute(
        select(Video).where(
            Video.id == video_id,
            Video.user_id == user.id,
        )
    )
    video = result.scalar_one_or_none()
    if video is None:
        raise NotFoundError(f"视频不存在: {video_id}")
    return VideoOut.model_validate(video)


@router.delete(
    "/{video_id}",
    response_model=MessageResponse,
    summary="删除视频",
)
async def delete_video(
    video_id: uuid.UUID,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> MessageResponse:
    result = await db.execute(
        select(Video).where(
            Video.id == video_id,
            Video.user_id == user.id,
        )
    )
    video = result.scalar_one_or_none()
    if video is None:
        raise NotFoundError(f"视频不存在: {video_id}")
    await db.delete(video)
    await db.commit()
    return MessageResponse(message="已删除")
