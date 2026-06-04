"""热点雷达 API。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_current_active_user
from app.models.user import User
from app.schemas.common import MessageResponse
from app.services.hotspot_service import HotspotService

router = APIRouter()


@router.get(
    "/bilibili",
    summary="B 站热门（实时抓取）",
)
async def get_bilibili_hot(
    limit: int = Query(50, ge=1, le=200),
    _: User = Depends(get_current_active_user),
) -> dict:
    """实时抓取 B 站热门榜单。MVP 阶段直接调官方 API，不入库。"""
    service = HotspotService()
    items = await service.fetch_bilibili_hot(limit=limit)
    return {"platform": "bilibili", "count": len(items), "items": items}


@router.get(
    "/weibo",
    summary="微博热搜（实时抓取）",
)
async def get_weibo_hot(
    limit: int = Query(50, ge=1, le=200),
    _: User = Depends(get_current_active_user),
) -> dict:
    service = HotspotService()
    items = await service.fetch_weibo_hot(limit=limit)
    return {"platform": "weibo", "count": len(items), "items": items}


@router.post(
    "/crawl/{platform}",
    response_model=MessageResponse,
    summary="手动触发抓取任务",
)
async def trigger_crawl(
    platform: str,
    _: User = Depends(get_current_active_user),
) -> MessageResponse:
    if platform not in ("bilibili", "weibo"):
        from app.core.exceptions import ValidationError

        raise ValidationError(f"不支持的平台: {platform}")
    from app.tasks.hotspot import crawl_platform

    celery_task = crawl_platform.delay(platform)
    return MessageResponse(
        message="已加入抓取队列",
        data={"task_id": celery_task.id, "platform": platform},
    )
