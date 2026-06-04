"""测试 - B 站 OAuth / Client。"""
from __future__ import annotations

import json
import uuid
from unittest.mock import AsyncMock, patch

import pytest


@pytest.mark.asyncio
async def test_oauth_build_authorize_url():
    from app.services.bilibili.oauth import BilibiliOAuth

    # patch cache_client 以避免连真实 Redis
    with patch("app.services.bilibili.oauth.cache_client") as mock_cache:
        mock_cache.setex = AsyncMock()
        oauth = BilibiliOAuth()
        url, state = await oauth.build_authorize_url("user-id-123")
        assert "client_id" in url
        assert "state=" in url
        assert state
        # 校验 cache_client.setex 被调用过
        assert mock_cache.setex.called


@pytest.mark.asyncio
async def test_oauth_exchange_code_state_mismatch():
    from app.core.exceptions import AuthenticationError
    from app.services.bilibili.oauth import BilibiliOAuth

    with patch("app.services.bilibili.oauth.cache_client") as mock_cache:
        mock_cache.get = AsyncMock(return_value=None)  # state 不存在
        mock_cache.delete = AsyncMock()

        oauth = BilibiliOAuth()
        with pytest.raises(AuthenticationError):
            await oauth.exchange_code_for_token("code123", "bad-state")


@pytest.mark.asyncio
async def test_oauth_exchange_code_success():
    from app.services.bilibili.oauth import BilibiliOAuth

    state_data = {
        "user_id": "user-uuid-123",
        "scopes": ["USER_INFO"],
    }
    with patch("app.services.bilibili.oauth.cache_client") as mock_cache, patch(
        "app.services.bilibili.oauth.httpx.AsyncClient"
    ) as mock_http:
        mock_cache.get = AsyncMock(return_value=json.dumps(state_data))
        mock_cache.delete = AsyncMock()

        # 模拟 httpx 响应
        mock_resp = AsyncMock()
        mock_resp.status_code = 200
        mock_resp.json = lambda: {
            "code": 0,
            "data": {
                "access_token": "test-access-token",
                "refresh_token": "test-refresh-token",
                "expires_in": 7200,
                "mid": 12345,
            },
        }
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client.post = AsyncMock(return_value=mock_resp)
        mock_http.return_value = mock_client

        oauth = BilibiliOAuth()
        result = await oauth.exchange_code_for_token("code", "state-ok")
        assert result["access_token"] == "test-access-token"
        assert result["mid"] == 12345
        assert result["_user_id"] == "user-uuid-123"


@pytest.mark.asyncio
async def test_oauth_token_failure():
    """B 站返回错误码时抛 BilibiliAPIError。"""
    from app.core.exceptions import BilibiliAPIError
    from app.services.bilibili.oauth import BilibiliOAuth

    state_data = {"user_id": str(uuid.uuid4()), "scopes": []}
    with patch("app.services.bilibili.oauth.cache_client") as mock_cache, patch(
        "app.services.bilibili.oauth.httpx.AsyncClient"
    ) as mock_http:
        mock_cache.get = AsyncMock(return_value=json.dumps(state_data))
        mock_cache.delete = AsyncMock()

        mock_resp = AsyncMock()
        mock_resp.status_code = 200
        mock_resp.json = lambda: {"code": -101, "message": "token 过期"}
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client.post = AsyncMock(return_value=mock_resp)
        mock_http.return_value = mock_client

        oauth = BilibiliOAuth()
        with pytest.raises(BilibiliAPIError):
            await oauth.exchange_code_for_token("code", "state-ok")


@pytest.mark.asyncio
async def test_client_get_video_stat():
    """测试 BilibiliClient 包装。"""
    from app.services.bilibili.client import BilibiliClient

    with patch("app.services.bilibili.client.httpx.AsyncClient") as mock_http:
        mock_resp = AsyncMock()
        mock_resp.status_code = 200
        mock_resp.json = lambda: {
            "code": 0,
            "data": {
                "bvid": "BV1xx",
                "stat": {"view": 100, "like": 10},
            },
        }
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client.request = AsyncMock(return_value=mock_resp)
        mock_http.return_value = mock_client

        client = BilibiliClient("test-token")
        data = await client.get_video_stat("BV1xx")
        assert data["bvid"] == "BV1xx"
        assert data["stat"]["view"] == 100


@pytest.mark.asyncio
async def test_client_api_error():
    from app.core.exceptions import BilibiliAPIError
    from app.services.bilibili.client import BilibiliClient

    with patch("app.services.bilibili.client.httpx.AsyncClient") as mock_http:
        mock_resp = AsyncMock()
        mock_resp.status_code = 200
        mock_resp.json = lambda: {"code": -101, "message": "未登录"}
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client.request = AsyncMock(return_value=mock_resp)
        mock_http.return_value = mock_client

        client = BilibiliClient("test-token")
        with pytest.raises(BilibiliAPIError):
            await client.get_video_stat("BV1xx")
