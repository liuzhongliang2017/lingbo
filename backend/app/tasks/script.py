"""AI 脚本生成任务。"""
from __future__ import annotations

import uuid

from sqlalchemy import select

from app.celery_app import celery_app
from app.core.logging import logger
from app.database import session_scope
from app.models.script import Script
from app.services.ai.deepseek import DeepSeekClient


@celery_app.task(
    bind=True,
    name="app.tasks.script.generate_script",
    max_retries=2,
    default_retry_delay=10,
)
def generate_script(self, script_id: str) -> dict:
    """异步生成 AI 脚本。"""
    import asyncio

    return asyncio.run(_generate_script_async(script_id))


async def _generate_script_async(script_id: str) -> dict:
    async with session_scope() as db:
        result = await db.execute(
            select(Script).where(Script.id == uuid.UUID(script_id))
        )
        script = result.scalar_one_or_none()
        if script is None:
            return {"script_id": script_id, "status": "not_found"}

    client = DeepSeekClient()
    try:
        result = await client.generate_script(
            topic=script.topic,
            style=script.style.value,
            platform_tone=script.target_platform or "bilibili",
            duration_seconds=script.duration_seconds,
        )

        async with session_scope() as db:
            result_db = await db.execute(
                select(Script).where(Script.id == uuid.UUID(script_id))
            )
            s = result_db.scalar_one()
            s.content = result.get("script", "")
            s.structured_output = result
            usage = result.get("usage", {})
            s.prompt_tokens = usage.get("prompt_tokens", 0)
            s.completion_tokens = usage.get("completion_tokens", 0)
            s.total_tokens = usage.get("total_tokens", 0)
            # 成本：DeepSeek-V3 价格（¥0.27/M in + ¥1.08/M out）
            s.cost_cny = (
                s.prompt_tokens * 0.27 / 1_000_000
                + s.completion_tokens * 1.08 / 1_000_000
            )
            await db.commit()

        logger.info("Script generated", script_id=script_id)
        return {"script_id": script_id, "status": "succeeded"}
    except Exception as e:
        logger.exception("Script generation failed", script_id=script_id)
        raise
