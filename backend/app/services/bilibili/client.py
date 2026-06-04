"""B 站 API 客户端。

调用各种 B 站创作中心 / 互动 API。
"""
from __future__ import annotations

from typing import Any

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import settings
from app.core.exceptions import BilibiliAPIError
from app.core.logging import logger


class BilibiliClient:
    """B 站 API 客户端（基于 access_token）。"""

    def __init__(self, access_token: str, timeout: float = 15.0) -> None:
        self.access_token = access_token
        self.base = settings.BILIBILI_API_BASE
        self.timeout = timeout

    # ============================================
    # 通用请求
    # ============================================
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((httpx.HTTPError,)),
        reraise=True,
    )
    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        url = f"{self.base}{path}"
        params = params or {}
        params.setdefault("access_key", self.access_token)
        hdrs = {
            "User-Agent": "Mozilla/5.0 Lingbo/1.0",
            "Accept": "application/json",
            **(headers or {}),
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.request(
                method,
                url,
                params=params,
                json=json_body,
                headers=hdrs,
            )

        # 业务错误（40103/-101 token 过期等）
        try:
            data = resp.json()
        except Exception:
            data = {"raw": resp.text}

        if resp.status_code != 200:
            raise BilibiliAPIError(
                f"B 站 HTTP {resp.status_code}: {data}",
                data={"status": resp.status_code, "body": data},
            )

        if isinstance(data, dict) and data.get("code") not in (0, None):
            raise BilibiliAPIError(
                f"B 站业务错误 {data.get('code')}: {data.get('message')}",
                data=data,
            )
        return data.get("data", data) if isinstance(data, dict) else data

    # ============================================
    # 用户信息
    # ============================================
    async def get_user_info(self) -> dict[str, Any]:
        """获取当前用户信息。"""
        return await self._request("GET", "/x/web-interface/nav")

    async def get_user_info_by_mid(self, mid: str) -> dict[str, Any]:
        """获取指定用户信息。"""
        return await self._request(
            "GET",
            "/x/space/wbi/acc/info",
            params={"mid": mid, "token": "", "platform": "web", "web_location": "1550101"},
        )

    # ============================================
    # 视频
    # ============================================
    async def get_video_stat(self, bvid: str) -> dict[str, Any]:
        """获取视频统计（播放/点赞/评论/...）。"""
        return await self._request(
            "GET",
            "/x/web-interface/view",
            params={"bvid": bvid},
        )

    async def list_user_videos(
        self,
        mid: str,
        pn: int = 1,
        ps: int = 20,
    ) -> dict[str, Any]:
        """获取 UP 主的视频列表。"""
        return await self._request(
            "GET",
            "/x/space/wbi/arc/search",
            params={"mid": mid, "pn": pn, "ps": ps, "order": "pubdate"},
        )

    async def get_daily_data(self, bvid: str) -> dict[str, Any]:
        """获取视频日报数据。"""
        return await self._request(
            "GET",
            "/data/v2/stat/video/data",
            params={"bvid": bvid},
        )

    # ============================================
    # 标签 / 分区
    # ============================================
    async def list_video_tags(self) -> dict[str, Any]:
        """获取可用标签列表。"""
        return await self._request("GET", "/x/tag/archive/tags")

    async def get_type_list(self) -> dict[str, Any]:
        """获取视频分区列表。"""
        return await self._request("GET", "/x/web-interface/archive/type/list")
