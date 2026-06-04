"""热点抓取任务。"""
from __future__ import annotations

from app.celery_app import celery_app
from app.core.logging import logger
from app.services.hotspot_service import HotspotService


@celery_app.task(
    bind=True,
    name="app.tasks.hotspot.crawl_platform",
    max_retries=3,
    default_retry_delay=60,
)
def crawl_platform(self, platform: str) -> dict:
    """抓取指定平台热点。

    Args:
        platform: bilibili / weibo / douyin / ...
    """
    import asyncio

    return asyncio.run(_crawl_platform_async(platform))


async def _crawl_platform_async(platform: str) -> dict:
    service = HotspotService()
    try:
        if platform == "bilibili":
            items = await service.fetch_bilibili_hot(limit=100)
        elif platform == "weibo":
            items = await service.fetch_weibo_hot(limit=100)
        else:
            return {"platform": platform, "status": "unsupported", "count": 0}

        # TODO: 持久化到 ES / PG（hotspots 表）
        logger.info(
            "Hotspot crawl done", platform=platform, count=len(items)
        )
        return {"platform": platform, "status": "ok", "count": len(items)}
    except Exception as e:
        logger.exception("Hotspot crawl failed", platform=platform)
        return {"platform": platform, "status": "failed", "error": str(e)}
