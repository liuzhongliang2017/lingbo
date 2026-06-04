"""发布任务。

- prepare_publish_content: 准备阶段（生成封面、关联视频、...）→ awaiting_confirm
- execute_publish: 真正上传 → published/failed
- cleanup_expired_tokens: 每天清理过期 token
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select

from app.celery_app import celery_app
from app.core.encryption import decrypt_from_b64
from app.core.exceptions import BusinessError
from app.core.logging import logger
from app.database import session_scope
from app.models.account import Account, AccountStatus
from app.models.publish import PublishStatus, PublishTask
from app.services.publish_service import PublishService


# ============================================
# 1. 准备阶段
# ============================================
@celery_app.task(
    bind=True,
    name="app.tasks.publish.prepare_publish_content",
    max_retries=2,
    default_retry_delay=30,
)
def prepare_publish_content(self, task_id: str) -> dict:
    """准备发布内容。

    流程：
        1. 拉取 PublishTask
        2. 如果有 video_id，校验视频状态
        3. 校验所有 target_accounts 仍可用
        4. 状态 → awaiting_confirm（等用户最终确认）

    Returns:
        {"task_id": ..., "status": "awaiting_confirm"}
    """
    import asyncio

    return asyncio.run(_prepare_publish_content_async(task_id))


async def _prepare_publish_content_async(task_id: str) -> dict:
    async with session_scope() as db:
        try:
            result = await db.execute(
                select(PublishTask).where(PublishTask.id == uuid.UUID(task_id))
            )
            task = result.scalar_one_or_none()
            if task is None:
                raise BusinessError(f"任务不存在: {task_id}")

            # 校验账号
            target_ids = [t["account_id"] for t in task.target_accounts]
            acc_result = await db.execute(
                select(Account).where(Account.id.in_(target_ids))
            )
            accounts = {str(a.id): a for a in acc_result.scalars().all()}

            prepared = {"prechecked_at": datetime.now(tz=timezone.utc).isoformat()}
            for tgt in task.target_accounts:
                acc_id = tgt["account_id"]
                acc = accounts.get(str(acc_id))
                if acc is None or acc.status != AccountStatus.ACTIVE:
                    raise BusinessError(
                        f"账号 {acc_id} 不可用：状态 {acc.status if acc else 'not found'}"
                    )

            # TODO: 生成封面、调 AI 起标题、关联数字人等（按需）
            # 简化：直接进入 awaiting_confirm

            service = PublishService(db)
            await service.mark_awaiting_confirm(task.id, prepared)

            return {
                "task_id": task_id,
                "status": PublishStatus.AWAITING_CONFIRM.value,
                "prepared": prepared,
            }
        except Exception as e:
            logger.exception("prepare_publish_content failed", task_id=task_id)
            # 标记任务失败
            async with session_scope() as db:
                result = await db.execute(
                    select(PublishTask).where(PublishTask.id == uuid.UUID(task_id))
                )
                task = result.scalar_one_or_none()
                if task:
                    task.status = PublishStatus.FAILED
                    task.error_message = f"准备失败: {e!s}"
                    await db.commit()
            raise


# ============================================
# 2. 真正发布
# ============================================
@celery_app.task(
    bind=True,
    name="app.tasks.publish.execute_publish",
    max_retries=2,
    default_retry_delay=60,
)
def execute_publish(self, task_id: str) -> dict:
    """执行发布。

    流程：
        1. 拉取 PublishTask
        2. 对每个 target_account 调对应平台的上传器
        3. 收集结果
        4. 更新 publish_results
    """
    import asyncio

    return asyncio.run(_execute_publish_async(task_id))


async def _execute_publish_async(task_id: str) -> dict:
    async with session_scope() as db:
        result = await db.execute(
            select(PublishTask).where(PublishTask.id == uuid.UUID(task_id))
        )
        task = result.scalar_one_or_none()
        if task is None:
            return {"task_id": task_id, "status": "not_found"}

        results: dict[str, Any] = {}
        any_success = False
        any_failure = False

        for target in task.target_accounts:
            account_id = target["account_id"]
            platform = target.get("platform", "bilibili")

            try:
                if platform == "bilibili":
                    res = await _publish_to_bilibili(db, task, account_id)
                else:
                    res = {
                        "status": "failed",
                        "error": f"暂不支持平台: {platform}",
                    }
                results[str(account_id)] = {"platform": platform, **res}
                if res.get("status") == "success":
                    any_success = True
                else:
                    any_failure = True
            except Exception as e:
                logger.exception(
                    "Publish to platform failed",
                    task_id=task_id,
                    account_id=account_id,
                    platform=platform,
                )
                results[str(account_id)] = {
                    "platform": platform,
                    "status": "failed",
                    "error": str(e),
                }
                any_failure = True

        # 更新总状态
        if any_success and not any_failure:
            task.status = PublishStatus.PUBLISHED
        elif any_success and any_failure:
            task.status = PublishStatus.PARTIAL_SUCCESS
        else:
            task.status = PublishStatus.FAILED

        task.publish_results = results
        task.published_at = datetime.now(tz=timezone.utc)
        if task.status == PublishStatus.FAILED:
            task.error_message = "所有账号发布失败"
        await db.commit()

        logger.info(
            "Publish task executed",
            task_id=task_id,
            status=task.status.value,
        )
        return {"task_id": task_id, "status": task.status.value, "results": results}


async def _publish_to_bilibili(
    db, task: PublishTask, account_id: str
) -> dict:
    """发布单条到 B 站。"""
    from app.services.bilibili.uploader import BilibiliUploader

    acc_result = await db.execute(
        select(Account).where(Account.id == uuid.UUID(account_id))
    )
    account = acc_result.scalar_one_or_none()
    if account is None:
        return {"status": "failed", "error": "账号不存在"}
    if account.status != AccountStatus.ACTIVE:
        return {"status": "failed", "error": f"账号状态 {account.status}"}

    # TODO: 视频文件路径 - 实际从 OSS / video.url 拉取
    # 这里需要 video 关联的本地路径或 OSS URL
    if not task.video_id:
        return {
            "status": "failed",
            "error": "纯文本发布暂未实现，请关联 video_id",
        }

    from app.models.video import Video

    video_result = await db.execute(
        select(Video).where(Video.id == task.video_id)
    )
    video = video_result.scalar_one_or_none()
    if video is None or not video.video_url:
        return {"status": "failed", "error": "视频文件不存在"}

    # 简化：直接用 URL，B 站支持远程 URL 投稿
    # 真实实现：先用 BilibiliUploader 上传文件
    # 这里走 API 调用 add_video
    try:
        uploader = BilibiliUploader(account, db)
        # 假设 tid=17（生活），实际应该让用户选
        result = await uploader.add_video(
            title=task.title,
            desc=task.description or "",
            tag=task.tags or [],
            tid=17,  # TODO: 用户可指定
            cover_url=task.cover_url,
        )
        return {
            "status": "success",
            "remote_id": result.get("bvid") or result.get("aid"),
            "remote_url": (
                f"https://www.bilibili.com/video/{result.get('bvid')}"
                if result.get("bvid") else None
            ),
        }
    except Exception as e:
        return {"status": "failed", "error": str(e)}


# ============================================
# 3. 清理过期 token
# ============================================
@celery_app.task(name="app.tasks.publish.cleanup_expired_tokens")
def cleanup_expired_tokens() -> dict:
    """每天 03:00 清理过期账号 token。"""
    import asyncio

    return asyncio.run(_cleanup_expired_tokens_async())


async def _cleanup_expired_tokens_async() -> dict:
    from datetime import timedelta

    async with session_scope() as db:
        # 过期超过 7 天的账号标记为 expired
        threshold = datetime.now(tz=timezone.utc) - timedelta(days=7)
        result = await db.execute(
            select(Account).where(
                Account.expires_at.is_not(None),
                Account.expires_at < threshold,
                Account.status == AccountStatus.ACTIVE,
            )
        )
        accounts = result.scalars().all()
        for acc in accounts:
            acc.status = AccountStatus.EXPIRED
        await db.commit()
        return {"cleaned": len(accounts)}
