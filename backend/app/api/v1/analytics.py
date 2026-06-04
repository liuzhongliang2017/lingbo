"""数据看板 API。"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user
from app.models.publish import PublishStatus, PublishTask
from app.models.user import User
from app.models.video import Video, VideoStatus

router = APIRouter()


@router.get(
    "/overview",
    summary="总览数据",
)
async def overview(
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> dict:
    """我的核心指标。"""
    # 发布任务统计
    publish_total = (
        await db.execute(
            select(func.count(PublishTask.id)).where(PublishTask.user_id == user.id)
        )
    ).scalar() or 0
    publish_published = (
        await db.execute(
            select(func.count(PublishTask.id)).where(
                PublishTask.user_id == user.id,
                PublishTask.status == PublishStatus.PUBLISHED,
            )
        )
    ).scalar() or 0
    publish_awaiting = (
        await db.execute(
            select(func.count(PublishTask.id)).where(
                PublishTask.user_id == user.id,
                PublishTask.status == PublishStatus.AWAITING_CONFIRM,
            )
        )
    ).scalar() or 0

    # 视频统计
    video_total = (
        await db.execute(
            select(func.count(Video.id)).where(Video.user_id == user.id)
        )
    ).scalar() or 0
    video_succeeded = (
        await db.execute(
            select(func.count(Video.id)).where(
                Video.user_id == user.id,
                Video.status == VideoStatus.SUCCEEDED,
            )
        )
    ).scalar() or 0

    # 成本合计
    cost_result = await db.execute(
        select(func.coalesce(func.sum(Video.cost_cny), 0)).where(
            Video.user_id == user.id,
            Video.status == VideoStatus.SUCCEEDED,
        )
    )
    total_cost = float(cost_result.scalar() or 0)

    return {
        "publish": {
            "total": publish_total,
            "published": publish_published,
            "awaiting_confirm": publish_awaiting,
            "success_rate": (
                round(publish_published / publish_total * 100, 2)
                if publish_total else 0
            ),
        },
        "video": {
            "total": video_total,
            "succeeded": video_succeeded,
        },
        "cost_cny": round(total_cost, 4),
        "plan": user.plan,
    }


@router.get(
    "/publish-stats",
    summary="发布数据按状态分布",
)
async def publish_stats(
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> dict:
    rows = await db.execute(
        select(PublishTask.status, func.count(PublishTask.id))
        .where(PublishTask.user_id == user.id)
        .group_by(PublishTask.status)
    )
    return {str(status): count for status, count in rows.all()}


@router.get(
    "/daily-cost",
    summary="近 30 天每日成本",
)
async def daily_cost(
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> list[dict]:
    """近 30 天每天的视频生成成本。"""
    from datetime import datetime, timedelta, timezone
    from sqlalchemy import cast, Date

    threshold = datetime.now(tz=timezone.utc) - timedelta(days=30)
    rows = await db.execute(
        select(
            cast(Video.created_at, Date).label("date"),
            func.sum(Video.cost_cny).label("cost"),
            func.count(Video.id).label("count"),
        )
        .where(
            Video.user_id == user.id,
            Video.created_at >= threshold,
        )
        .group_by("date")
        .order_by("date")
    )
    return [
        {
            "date": str(date),
            "cost_cny": round(float(cost or 0), 4),
            "count": count,
        }
        for date, cost, count in rows.all()
    ]
