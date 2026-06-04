"""即梦（字节火山引擎）视频生成 API 客户端。"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import time
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import settings
from app.core.exceptions import ThirdPartyError
from app.core.logging import logger


class JimengClient:
    """即梦 API 客户端（火山引擎方舟 Ark）。

    文档：https://www.volcengine.com/docs/82379
    """

    def __init__(
        self,
        access_key: str | None = None,
        secret_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
    ) -> None:
        self.access_key = access_key or settings.JIMENG_ACCESS_KEY
        self.secret_key = secret_key or settings.JIMENG_SECRET_KEY
        self.base_url = (base_url or settings.JIMENG_API_BASE).rstrip("/")
        self.model = model or settings.JIMENG_MODEL_NAME

    @property
    def is_configured(self) -> bool:
        return bool(self.access_key and self.secret_key)

    def _sign(self, method: str, path: str, query: dict, body: str) -> dict[str, str]:
        """火山引擎 V4 签名（简化版）。"""
        # 生产环境建议用官方 SDK；这里给出骨架
        now = datetime.now(tz=timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        # ... 完整实现见火山引擎文档
        return {
            "Authorization": f"HMAC-SHA256 Credential={self.access_key}/{now}, SignedHeaders=host",
            "X-Date": now,
        }

    # ============================================
    # 文生视频
    # ============================================
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((httpx.HTTPError,)),
        reraise=True,
    )
    async def text_to_video(
        self,
        prompt: str,
        *,
        duration: int = 5,
        resolution: str = "720P",
        ratio: str = "16:9",
    ) -> dict[str, Any]:
        """即梦文生视频。"""
        if not self.is_configured:
            logger.warning("Jimeng credentials 未配置，返回 mock")
            return {"task_id": f"mock-jimeng-{int(time.time())}", "status": "queued"}

        url = f"{self.base_url}/contents/generations/tasks"
        headers = {
            "Authorization": f"Bearer {self.access_key}",
            "Content-Type": "application/json",
        }
        body = {
            "model": self.model,
            "content": [{"type": "text", "text": prompt}],
            "parameters": {
                "resolution": resolution,
                "ratio": ratio,
                "duration": duration,
            },
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(url, headers=headers, json=body)
            data = resp.json()
        if resp.status_code != 200 or "id" not in data:
            raise ThirdPartyError(
                f"即梦 API 错误: {resp.status_code} {data}", data=data
            )
        return {"task_id": data["id"], "status": "queued"}

    async def get_task(self, task_id: str) -> dict[str, Any]:
        """查询任务。"""
        if task_id.startswith("mock-"):
            return {
                "task_id": task_id,
                "status": "succeeded",
                "video_url": "https://example.com/mock-jimeng.mp4",
            }

        url = f"{self.base_url}/contents/generations/tasks/{task_id}"
        headers = {"Authorization": f"Bearer {self.access_key}"}
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(url, headers=headers)
            data = resp.json()
        if resp.status_code != 200:
            raise ThirdPartyError(f"查询即梦任务失败: {resp.text}", data=data)
        return data

    async def wait_for_completion(
        self,
        task_id: str,
        *,
        timeout: int = 300,
        poll_interval: int = 5,
    ) -> dict[str, Any]:
        deadline = time.time() + timeout
        while time.time() < deadline:
            result = await self.get_task(task_id)
            status = result.get("status", "").lower()
            if status in ("succeeded", "failed", "cancelled"):
                return result
            await asyncio.sleep(poll_interval)
        raise ThirdPartyError(f"即梦任务超时（{timeout}s）", data={"task_id": task_id})
