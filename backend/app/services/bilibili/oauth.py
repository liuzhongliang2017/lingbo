"""B 站开放平台 OAuth 2.0 流程。

参考：https://openhome.bilibili.com/doc/4

流程：
    1. /api/v1/accounts/bilibili/login
        → 生成 state，存 Redis，返回 authorize_url 让前端跳转
    2. 用户在 B 站授权后，回跳到 BILIBILI_REDIRECT_URI?code=xxx&state=xxx
    3. /api/v1/accounts/bilibili/callback?code=xxx&state=xxx
        → 校验 state，用 code 换 access_token
        → 用 access_token 拉用户信息
        → 加密存入 accounts 表
"""
from __future__ import annotations

import json
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import urlencode

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.encryption import encrypt_to_b64
from app.core.exceptions import AuthenticationError, BilibiliAPIError
from app.core.logging import logger
from app.core.security import generate_state
from app.models.account import Account, AccountStatus
from app.models.user import User
from app.redis_client import cache_client

# OAuth state TTL（10 分钟）
_STATE_TTL = 600


class BilibiliOAuth:
    """B 站 OAuth 服务。"""

    OAUTH_AUTHORIZE_URL = "https://account.bilibili.com/oauth/authorize"
    OAUTH_TOKEN_URL = "https://api.bilibili.com/account/oauth2/token"
    OAUTH_REVOKE_URL = "https://api.bilibili.com/account/oauth2/revoke"
    OAUTH_USERINFO_URL = "https://api.bilibili.com/account/oauth2/userinfo"

    def __init__(
        self,
        app_key: str | None = None,
        app_secret: str | None = None,
        redirect_uri: str | None = None,
    ) -> None:
        self.app_key = app_key or settings.BILIBILI_APP_KEY
        self.app_secret = app_secret or settings.BILIBILI_APP_SECRET
        self.redirect_uri = redirect_uri or settings.BILIBILI_REDIRECT_URI

    # ============================================
    # 1. 生成授权 URL
    # ============================================
    async def build_authorize_url(
        self,
        user_id: str,
        scopes: list[str] | None = None,
    ) -> tuple[str, str]:
        """生成 B 站授权 URL 和 state。

        Args:
            user_id: 当前用户 ID（绑定到 state）
            scopes: 授权范围，默认 ["USER_INFO", "VIDEO_UPLOAD", "DATA_QUERY"]

        Returns:
            (authorize_url, state)
        """
        if scopes is None:
            scopes = ["USER_INFO", "VIDEO_UPLOAD", "DATA_QUERY"]

        state = generate_state()
        # 绑定 user_id 到 state（防 CSRF + 标识回调归属）
        await cache_client.setex(
            f"bilibili:oauth:state:{state}",
            _STATE_TTL,
            json.dumps({"user_id": str(user_id), "scopes": scopes}),
        )

        params = {
            "client_id": self.app_key,
            "response_type": "code",
            "redirect_uri": self.redirect_uri,
            "state": state,
            "scope": ",".join(scopes),
        }
        url = f"{self.OAUTH_AUTHORIZE_URL}?{urlencode(params)}"
        logger.info("Bilibili authorize URL built", user_id=user_id, state=state)
        return url, state

    # ============================================
    # 2. 校验 state 并换取 token
    # ============================================
    async def exchange_code_for_token(
        self,
        code: str,
        state: str,
    ) -> dict[str, Any]:
        """校验 state，code → access_token。

        Returns:
            包含 access_token / refresh_token / expires_in / mid / ... 的字典
        """
        # 1. 校验 state
        cached = await cache_client.get(f"bilibili:oauth:state:{state}")
        if not cached:
            raise AuthenticationError("OAuth state 无效或已过期")
        state_data = json.loads(cached)
        await cache_client.delete(f"bilibili:oauth:state:{state}")

        # 2. 换 token
        params = {
            "client_id": self.app_key,
            "client_secret": self.app_secret,
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": self.redirect_uri,
        }

        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(self.OAUTH_TOKEN_URL, params=params)
            data = resp.json()

        if resp.status_code != 200 or data.get("code") != 0:
            raise BilibiliAPIError(
                f"B 站 OAuth 失败: {data.get('message', 'unknown')}",
                data=data,
            )

        token_data = data["data"]
        logger.info(
            "Bilibili token exchanged",
            user_id=state_data["user_id"],
            mid=token_data.get("mid"),
            expires_in=token_data.get("expires_in"),
        )
        return {**token_data, "_user_id": state_data["user_id"], "_scopes": state_data["scopes"]}

    # ============================================
    # 3. 拉取用户信息
    # ============================================
    async def get_user_info(self, access_token: str) -> dict[str, Any]:
        """用 access_token 拉取 B 站用户信息。"""
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                self.OAUTH_USERINFO_URL,
                params={"access_token": access_token},
            )
            data = resp.json()

        if resp.status_code != 200 or data.get("code") != 0:
            raise BilibiliAPIError(
                f"获取 B 站用户信息失败: {data.get('message', 'unknown')}",
                data=data,
            )

        info = data["data"]
        return {
            "mid": str(info.get("mid", "")),
            "uname": info.get("uname", ""),
            "face": info.get("face", ""),
            "level": info.get("level", 0),
            "sign": info.get("sign", ""),
        }

    # ============================================
    # 4. 完整回调：保存到 accounts 表
    # ============================================
    async def handle_callback(
        self,
        db: AsyncSession,
        code: str,
        state: str,
    ) -> Account:
        """处理 OAuth 回调并落库。"""
        # 1. 换 token
        token_data = await self.exchange_code_for_token(code, state)
        access_token = token_data["access_token"]
        refresh_token = token_data.get("refresh_token", "")
        expires_in = token_data.get("expires_in", 0)
        user_id_str = token_data["_user_id"]

        # 2. 拉用户信息
        user_info = await self.get_user_info(access_token)

        # 3. 查 user
        try:
            import uuid as _uuid
            user_uuid = _uuid.UUID(user_id_str)
        except ValueError as e:
            raise AuthenticationError("OAuth state 中 user_id 格式错误") from e

        result = await db.execute(select(User).where(User.id == user_uuid))
        user = result.scalar_one_or_none()
        if user is None:
            raise AuthenticationError("用户不存在")

        # 4. 查/建 account
        result = await db.execute(
            select(Account).where(
                Account.user_id == user.id,
                Account.platform == "bilibili",
                Account.account_id == user_info["mid"],
            )
        )
        account = result.scalar_one_or_none()

        expires_at = (
            datetime.now(tz=timezone.utc) + timedelta(seconds=expires_in)
            if expires_in
            else None
        )

        if account is None:
            account = Account(
                user_id=user.id,
                platform="bilibili",
                account_id=user_info["mid"],
                account_name=user_info["uname"],
                avatar_url=user_info.get("face"),
                status=AccountStatus.ACTIVE,
                is_default=True,
                extra_data={
                    "level": user_info.get("level"),
                    "sign": user_info.get("sign"),
                    "scopes": token_data.get("_scopes", []),
                },
            )
            db.add(account)
        else:
            account.account_name = user_info["uname"]
            account.avatar_url = user_info.get("face")
            account.status = AccountStatus.ACTIVE
            if account.extra_data is None:
                account.extra_data = {}
            account.extra_data.update(
                {
                    "level": user_info.get("level"),
                    "sign": user_info.get("sign"),
                }
            )

        # 5. 加密敏感字段
        account.access_token_enc = encrypt_to_b64(
            access_token,
            associated_data=str(account.id).encode(),
        )
        if refresh_token:
            account.refresh_token_enc = encrypt_to_b64(
                refresh_token,
                associated_data=str(account.id).encode(),
            )
        account.expires_at = expires_at

        await db.commit()
        await db.refresh(account)

        logger.info(
            "Bilibili account saved",
            account_id=str(account.id),
            mid=user_info["mid"],
        )
        return account

    # ============================================
    # 5. 刷新 token
    # ============================================
    async def refresh_access_token(
        self,
        account: Account,
        db: AsyncSession,
    ) -> Account:
        """用 refresh_token 刷新 access_token。"""
        from app.core.encryption import decrypt_from_b64

        if not account.refresh_token_enc:
            raise BilibiliAPIError("账号缺少 refresh_token，无法刷新")

        refresh_token = decrypt_from_b64(
            account.refresh_token_enc,
            associated_data=str(account.id).encode(),
        )

        params = {
            "client_id": self.app_key,
            "client_secret": self.app_secret,
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        }

        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(self.OAUTH_TOKEN_URL, params=params)
            data = resp.json()

        if resp.status_code != 200 or data.get("code") != 0:
            account.status = AccountStatus.EXPIRED
            await db.commit()
            raise BilibiliAPIError(
                f"刷新 B 站 token 失败: {data.get('message', 'unknown')}",
                data=data,
            )

        token_data = data["data"]
        account.access_token_enc = encrypt_to_b64(
            token_data["access_token"],
            associated_data=str(account.id).encode(),
        )
        if token_data.get("refresh_token"):
            account.refresh_token_enc = encrypt_to_b64(
                token_data["refresh_token"],
                associated_data=str(account.id).encode(),
            )
        if token_data.get("expires_in"):
            account.expires_at = datetime.now(tz=timezone.utc) + timedelta(
                seconds=token_data["expires_in"]
            )
        account.status = AccountStatus.ACTIVE
        await db.commit()
        await db.refresh(account)
        return account

    # ============================================
    # 6. 撤销授权
    # ============================================
    async def revoke(self, access_token: str) -> bool:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                self.OAUTH_REVOKE_URL,
                params={"access_token": access_token},
            )
            data = resp.json()
            return data.get("code") == 0
