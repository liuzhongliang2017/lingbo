"""发布服务 - 核心业务编排。

⚠️ 合规护城河：发布任务在「准备好」之后会停在 `awaiting_confirm` 状态，
必须由用户在前端点确认后才真正调 B 站 API 上传。
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessError, NotFoundError
from app.core.logging import logger
from app.models.account import Account, AccountStatus
from app.models.publish import PublishStatus, PublishTask
from app.schemas.publish import PublishTaskCreate, PublishTaskUpdate


class PublishService:
    """发布服务。"""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    # ============================================
    # 1. 创建任务
    # ============================================
    async def create_task(
        self,
        user_id: uuid.UUID,
        data: PublishTaskCreate,
    ) -> PublishTask:
        """创建发布任务（初始状态 = pending）。"""
        # 校验 target_accounts 属于该用户
        target_ids = [t.account_id for t in data.target_accounts]
        result = await self.db.execute(
            select(Account).where(
                Account.id.in_(target_ids),
                Account.user_id == user_id,
            )
        )
        accounts = {acc.id: acc for acc in result.scalars().all()}
        missing = set(target_ids) - set(accounts.keys())
        if missing:
            raise NotFoundError(f"以下账号不存在或不属于您: {missing}")

        # 校验账号状态
        inactive = [
            str(a.id) for a in accounts.values() if a.status != AccountStatus.ACTIVE
        ]
        if inactive:
            raise BusinessError(
                f"以下账号状态不可用: {inactive}", data={"accounts": inactive}
            )

        task = PublishTask(
            user_id=user_id,
            video_id=data.video_id,
            title=data.title,
            description=data.description,
            tags=data.tags,
            cover_url=data.cover_url,
            target_accounts=[t.model_dump(mode="json") for t in data.target_accounts],
            platform_options=data.platform_options,
            schedule_at=data.schedule_at,
            status=PublishStatus.PENDING,
            extra_data=data.extra_data,
        )
        self.db.add(task)
        await self.db.commit()
        await self.db.refresh(task)

        logger.info("Publish task created", task_id=str(task.id), user_id=str(user_id))
        return task

    # ============================================
    # 2. 更新任务
    # ============================================
    async def update_task(
        self,
        user_id: uuid.UUID,
        task_id: uuid.UUID,
        data: PublishTaskUpdate,
    ) -> PublishTask:
        task = await self._get_user_task(user_id, task_id)
        if task.status not in (
            PublishStatus.PENDING,
            PublishStatus.PREPARING,
            PublishStatus.AWAITING_CONFIRM,
        ):
            raise BusinessError(f"当前状态 {task.status} 不允许编辑")

        for field, value in data.model_dump(exclude_unset=True).items():
            if field == "target_accounts" and value is not None:
                value = [t if isinstance(t, dict) else t.model_dump(mode="json")
                         for t in value]
            setattr(task, field, value)

        await self.db.commit()
        await self.db.refresh(task)
        return task

    # ============================================
    # 3. 调度：进入 preparing
    # ============================================
    async def start_preparing(
        self,
        user_id: uuid.UUID,
        task_id: uuid.UUID,
    ) -> PublishTask:
        """进入 preparing 状态（生成视频/封面/...）。

        完成后必须把状态置为 awaiting_confirm。
        """
        task = await self._get_user_task(user_id, task_id)
        if task.status != PublishStatus.PENDING:
            raise BusinessError(f"当前状态 {task.status} 不允许进入 preparing")

        task.status = PublishStatus.PREPARING
        await self.db.commit()
        await self.db.refresh(task)

        # 实际生成/编排交给 Celery 任务（app.tasks.publish.prepare_content）
        from app.tasks.publish import prepare_publish_content

        celery_task = prepare_publish_content.delay(str(task.id))
        task.celery_task_id = celery_task.id
        await self.db.commit()
        await self.db.refresh(task)

        logger.info("Publish task preparing started", task_id=str(task.id))
        return task

    # ============================================
    # 4. 标记为 awaiting_confirm
    # ============================================
    async def mark_awaiting_confirm(
        self,
        task_id: uuid.UUID,
        prepared_data: dict | None = None,
    ) -> PublishTask:
        """Celery 任务完成后调用：把任务状态置为 awaiting_confirm。"""
        result = await self.db.execute(
            select(PublishTask).where(PublishTask.id == task_id)
        )
        task = result.scalar_one_or_none()
        if task is None:
            raise NotFoundError(f"任务不存在: {task_id}")

        task.status = PublishStatus.AWAITING_CONFIRM
        if prepared_data:
            task.extra_data = {**(task.extra_data or {}), **prepared_data}
        await self.db.commit()
        await self.db.refresh(task)

        logger.info("Publish task awaiting user confirm", task_id=str(task.id))
        return task

    # ============================================
    # 5. 用户确认（关键！真正发布的入口）
    # ============================================
    async def confirm_and_publish(
        self,
        user_id: uuid.UUID,
        task_id: uuid.UUID,
    ) -> PublishTask:
        """用户确认发布。

        流程：
            awaiting_confirm → publishing → published / failed
        """
        task = await self._get_user_task(user_id, task_id)
        if task.status != PublishStatus.AWAITING_CONFIRM:
            raise BusinessError(
                f"当前状态 {task.status} 不允许确认（必须在 awaiting_confirm 状态）"
            )

        task.status = PublishStatus.PUBLISHING
        task.confirmed_at = datetime.now(tz=timezone.utc)
        await self.db.commit()
        await self.db.refresh(task)

        # 交给 Celery 真正上传
        from app.tasks.publish import execute_publish

        celery_task = execute_publish.delay(str(task.id))
        task.celery_task_id = celery_task.id
        await self.db.commit()
        await self.db.refresh(task)

        logger.info("Publish task confirmed, executing", task_id=str(task.id))
        return task

    # ============================================
    # 6. 取消
    # ============================================
    async def cancel_task(
        self,
        user_id: uuid.UUID,
        task_id: uuid.UUID,
    ) -> PublishTask:
        task = await self._get_user_task(user_id, task_id)
        if task.status in (PublishStatus.PUBLISHED, PublishStatus.PUBLISHING):
            raise BusinessError("已发布 / 正在发布的任务不能取消")
        task.status = PublishStatus.CANCELLED
        await self.db.commit()
        await self.db.refresh(task)
        return task

    # ============================================
    # 7. 重试
    # ============================================
    async def retry_failed(
        self,
        user_id: uuid.UUID,
        task_id: uuid.UUID,
        target_account_ids: list[uuid.UUID] | None = None,
    ) -> PublishTask:
        task = await self._get_user_task(user_id, task_id)
        if task.status != PublishStatus.FAILED and task.status != PublishStatus.PARTIAL_SUCCESS:
            raise BusinessError("只能重试失败 / 部分成功的任务")

        # 把状态重置回 awaiting_confirm
        task.status = PublishStatus.AWAITING_CONFIRM
        task.retry_count += 1
        task.error_message = None
        await self.db.commit()
        await self.db.refresh(task)
        return task

    # ============================================
    # 内部
    # ============================================
    async def _get_user_task(
        self, user_id: uuid.UUID, task_id: uuid.UUID
    ) -> PublishTask:
        result = await self.db.execute(
            select(PublishTask).where(
                PublishTask.id == task_id,
                PublishTask.user_id == user_id,
            )
        )
        task = result.scalar_one_or_none()
        if task is None:
            raise NotFoundError(f"任务不存在: {task_id}")
        return task
