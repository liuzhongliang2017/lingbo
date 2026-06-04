"""AI 视频生成任务。"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select

from app.celery_app import celery_app
from app.core.logging import logger
from app.database import session_scope
from app.models.video import Video, VideoStatus
from app.services.ai.jimeng import JimengClient
from app.services.ai.kling import KlingClient


def _get_ai_client(model: str):
    """根据模型名选 client。"""
    if model.startswith("kling"):
        return KlingClient()
    if model.startswith("jimeng") or model.startswith("doubao"):
        return JimengClient()
    return KlingClient()  # 默认


@celery_app.task(
    bind=True,
    name="app.tasks.video.generate_video",
    max_retries=2,
    default_retry_delay=30,
)
def generate_video(self, video_id: str) -> dict:
    """异步生成 AI 视频。

    流程：
        1. 查 Video
        2. 调对应 AI 服务
        3. 轮询等待结果
        4. 更新 video_url / cost / status
    """
    import asyncio

    return asyncio.run(_generate_video_async(video_id))


async def _generate_video_async(video_id: str) -> dict:
    async with session_scope() as db:
        result = await db.execute(
            select(Video).where(Video.id == uuid.UUID(video_id))
        )
        video = result.scalar_one_or_none()
        if video is None:
            return {"video_id": video_id, "status": "not_found"}

        video.status = VideoStatus.GENERATING
        await db.commit()

    client = _get_ai_client(video.model)

    try:
        # 1. 提交任务
        if video.reference_image_url:
            submit = await client.image_to_video(
                image_url=video.reference_image_url,
                prompt=video.prompt,
            )
        else:
            submit = await client.text_to_video(
                prompt=video.prompt,
                duration=video.duration_seconds,
                resolution=video.resolution or "720P",
            )

        # 2. 更新 remote_task_id
        async with session_scope() as db:
            result = await db.execute(
                select(Video).where(Video.id == uuid.UUID(video_id))
            )
            v = result.scalar_one()
            v.remote_task_id = submit.get("task_id")
            v.remote_response = submit
            await db.commit()

        # 3. 轮询
        final = await client.wait_for_completion(
            submit["task_id"], timeout=300, poll_interval=5
        )

        # 4. 写回
        async with session_scope() as db:
            result = await db.execute(
                select(Video).where(Video.id == uuid.UUID(video_id))
            )
            v = result.scalar_one()
            v.status = VideoStatus.SUCCEEDED
            v.video_url = final.get("video_url")
            v.completed_at = datetime.now(tz=timezone.utc)
            # 成本估算（按 ¥0.6/秒简化）
            v.cost_cny = v.duration_seconds * 0.6
            await db.commit()

        logger.info("Video generated", video_id=video_id, url=v.video_url)
        return {"video_id": video_id, "status": "succeeded", "url": v.video_url}
    except Exception as e:
        logger.exception("Video generation failed", video_id=video_id)
        async with session_scope() as db:
            result = await db.execute(
                select(Video).where(Video.id == uuid.UUID(video_id))
            )
            v = result.scalar_one()
            v.status = VideoStatus.FAILED
            v.error_message = str(e)
            await db.commit()
        raise
