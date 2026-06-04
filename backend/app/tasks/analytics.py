"""数据采集 / 分析任务。"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select

from app.celery_app import celery_app
from app.core.encryption import decrypt_from_b64
from app.core.logging import logger
from app.database import session_scope
from app.models.account import Account, AccountStatus
from app.services.bilibili.analytics import BilibiliAnalytics


@celery_app.task(name="app.tasks.analytics.fetch_all_accounts")
def fetch_all_accounts() -> dict:
    """每小时拉取所有 B 站账号的最近视频数据。"""
    import asyncio

    return asyncio.run(_fetch_all_accounts_async())


async def _fetch_all_accounts_async() -> dict:
    """拉取所有 active 账号的最近数据。"""
    async with session_scope() as db:
        result = await db.execute(
            select(Account).where(Account.platform == "bilibili")
        )
        accounts = result.scalars().all()

        success = 0
        failed = 0
        for acc in accounts:
            if not acc.access_token_enc:
                continue
            try:
                access_token = decrypt_from_b64(
                    acc.access_token_enc,
                    associated_data=str(acc.id).encode(),
                )
                analytics = BilibiliAnalytics(access_token)
                # 拉取账号最近视频（简化：只拿前 5 条）
                user_videos = await analytics.client.list_user_videos(
                    mid=acc.account_id, pn=1, ps=5
                )
                vlist = user_videos.get("list", {}).get("vlist", [])
                for v in vlist:
                    overview = await analytics.get_video_overview(v.get("bvid", ""))
                    # TODO: 持久化到 ClickHouse / PG
                    logger.debug("Video stat fetched", stat=overview)
                acc.last_used_at = datetime.now(tz=timezone.utc)
                success += 1
            except Exception as e:
                logger.warning(
                    "Account analytics fetch failed",
                    account_id=str(acc.id),
                    error=str(e),
                )
                failed += 1
        await db.commit()

    return {"total": len(accounts), "success": success, "failed": failed}


@celery_app.task(name="app.tasks.analytics.refresh_account_token")
def refresh_account_token(account_id: str) -> dict:
    """刷新单个账号的 token。"""
    import asyncio

    return asyncio.run(_refresh_account_token_async(account_id))


async def _refresh_account_token_async(account_id: str) -> dict:
    async with session_scope() as db:
        result = await db.execute(
            select(Account).where(Account.id == uuid.UUID(account_id))
        )
        acc = result.scalar_one_or_none()
        if acc is None:
            return {"account_id": account_id, "status": "not_found"}
        if acc.platform != "bilibili":
            return {"account_id": account_id, "status": "unsupported_platform"}

    from app.services.bilibili.oauth import BilibiliOAuth

    oauth = BilibiliOAuth()
    async with session_scope() as db:
        result = await db.execute(
            select(Account).where(Account.id == uuid.UUID(account_id))
        )
        acc = result.scalar_one()
        try:
            await oauth.refresh_access_token(acc, db)
            return {"account_id": account_id, "status": "refreshed"}
        except Exception as e:
            return {"account_id": account_id, "status": "failed", "error": str(e)}
