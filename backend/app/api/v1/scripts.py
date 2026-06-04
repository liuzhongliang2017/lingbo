"""AI 脚本生成 API。"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user
from app.core.exceptions import NotFoundError
from app.models.script import Script, ScriptStyle
from app.models.user import User
from app.schemas.common import MessageResponse, PageResponse
from app.schemas.script import (
    ScriptCreate,
    ScriptGenerateAsyncOut,
    ScriptOut,
)

router = APIRouter()


@router.post(
    "/generate",
    response_model=ScriptGenerateAsyncOut,
    status_code=202,
    summary="异步生成 AI 脚本（入队 Celery）",
)
async def generate_script(
    data: ScriptCreate,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> ScriptGenerateAsyncOut:
    """异步生成：先建 Script 记录，再入队 Celery。"""
    try:
        style_enum = ScriptStyle(data.style)
    except ValueError as e:
        from app.core.exceptions import ValidationError

        raise ValidationError(f"不支持的风格: {data.style}") from e

    script = Script(
        user_id=user.id,
        topic=data.topic,
        style=style_enum,
        source_hotspot_id=data.source_hotspot_id,
        reference_materials=data.reference_materials,
        duration_seconds=data.duration_seconds,
        target_platform=data.target_platform,
        content="",  # 等待生成
        model=data.model or "deepseek-v3",
    )
    db.add(script)
    await db.commit()
    await db.refresh(script)

    # 入队 Celery
    from app.tasks.script import generate_script as task_gen_script

    celery_task = task_gen_script.delay(str(script.id))
    script.celery_task_id = celery_task.id  # type: ignore[attr-defined]
    await db.commit()

    return ScriptGenerateAsyncOut(
        task_id=celery_task.id,
        script_id=script.id,
        status="pending",
    )


@router.post(
    "/generate-sync",
    response_model=ScriptOut,
    summary="同步生成 AI 脚本（直接调用）",
)
async def generate_script_sync(
    data: ScriptCreate,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> ScriptOut:
    """同步生成：直接调用 LLM，不入队。

    适合：调试、实时预览。
    """
    try:
        style_enum = ScriptStyle(data.style)
    except ValueError as e:
        from app.core.exceptions import ValidationError

        raise ValidationError(f"不支持的风格: {data.style}") from e

    script = Script(
        user_id=user.id,
        topic=data.topic,
        style=style_enum,
        duration_seconds=data.duration_seconds,
        target_platform=data.target_platform,
        content="",
        model=data.model or "deepseek-v3",
    )
    db.add(script)
    await db.flush()

    # 直接调用
    from app.services.ai.deepseek import DeepSeekClient

    client = DeepSeekClient()
    result = await client.generate_script(
        topic=data.topic,
        style=data.style,
        platform_tone=data.target_platform or "bilibili",
        duration_seconds=data.duration_seconds,
    )
    script.content = result.get("script", "")
    script.structured_output = result
    usage = result.get("usage", {})
    script.prompt_tokens = usage.get("prompt_tokens", 0)
    script.completion_tokens = usage.get("completion_tokens", 0)
    script.total_tokens = usage.get("total_tokens", 0)
    script.cost_cny = (
        script.prompt_tokens * 0.27 / 1_000_000
        + script.completion_tokens * 1.08 / 1_000_000
    )
    await db.commit()
    await db.refresh(script)
    return ScriptOut.model_validate(script)


@router.get(
    "",
    response_model=PageResponse[ScriptOut],
    summary="我的脚本列表",
)
async def list_scripts(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> PageResponse[ScriptOut]:
    offset = (page - 1) * size
    total = (
        await db.execute(
            select(func.count(Script.id)).where(Script.user_id == user.id)
        )
    ).scalar() or 0
    result = await db.execute(
        select(Script)
        .where(Script.user_id == user.id)
        .order_by(Script.created_at.desc())
        .offset(offset)
        .limit(size)
    )
    scripts = result.scalars().all()
    return PageResponse.build(
        items=[ScriptOut.model_validate(s) for s in scripts],
        total=total,
        page=page,
        size=size,
    )


@router.get(
    "/{script_id}",
    response_model=ScriptOut,
    summary="脚本详情",
)
async def get_script(
    script_id: uuid.UUID,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> ScriptOut:
    result = await db.execute(
        select(Script).where(
            Script.id == script_id,
            Script.user_id == user.id,
        )
    )
    script = result.scalar_one_or_none()
    if script is None:
        raise NotFoundError(f"脚本不存在: {script_id}")
    return ScriptOut.model_validate(script)


@router.delete(
    "/{script_id}",
    response_model=MessageResponse,
    summary="删除脚本",
)
async def delete_script(
    script_id: uuid.UUID,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(),
) -> MessageResponse:
    result = await db.execute(
        select(Script).where(
            Script.id == script_id,
            Script.user_id == user.id,
        )
    )
    script = result.scalar_one_or_none()
    if script is None:
        raise NotFoundError(f"脚本不存在: {script_id}")
    await db.delete(script)
    await db.commit()
    return MessageResponse(message="已删除")
