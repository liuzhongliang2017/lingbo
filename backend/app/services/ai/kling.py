"""可灵（快手）视频生成 API 客户端。"""
from __future__ import annotations

import asyncio
import time
from typing import Any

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


class KlingClient:
    """可灵 API 客户端。

    文档：https://klingai.docs.kuaishou.com/
    """

    def __init__(
        self,
        api_key: str | None = None,
        api_secret: str | None = None,
        base_url: str | None = None,
    ) -> None:
        self.api_key = api_key or settings.KLING_API_KEY
        self.api_secret = api_secret or settings.KLING_API_SECRET
        self.base_url = (base_url or settings.KLING_API_BASE).rstrip("/")

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def _auth_headers(self) -> dict[str, str]:
        """生成鉴权 header。

        可灵使用 JWT 风格鉴权（简化版：直接 API Key）。
        完整实现需要用 api_key + api_secret 签 token。
        """
        # 简化：直接用 API Key。生产请按官方文档签名。
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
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
        model: str = "kling-v1",
        duration: int = 5,
        mode: str = "std",  # std / pro
        aspect_ratio: str = "16:9",
    ) -> dict[str, Any]:
        """文生视频任务。

        Returns:
            {"task_id": "...", "status": "submitted"}
        """
        if not self.is_configured:
            logger.warning("Kling API key 未配置，返回 mock")
            return {"task_id": f"mock-kling-{int(time.time())}", "status": "submitted"}

        url = f"{self.base_url}/v1/videos/text2video"
        body = {
            "model_name": model,
            "prompt": prompt,
            "duration": duration,
            "mode": mode,
            "aspect_ratio": aspect_ratio,
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(url, headers=self._auth_headers(), json=body)
            data = resp.json()
        if resp.status_code != 200 or data.get("code") != 0:
            raise ThirdPartyError(
                f"可灵 API 错误: {data.get('message')}", data=data
            )
        return {"task_id": data["data"]["task_id"], "status": "submitted"}

    # ============================================
    # 图生视频
    # ============================================
    async def image_to_video(
        self,
        image_url: str,
        prompt: str = "",
        *,
        model: str = "kling-v1",
        duration: int = 5,
        mode: str = "std",
    ) -> dict[str, Any]:
        """图生视频任务。"""
        if not self.is_configured:
            return {"task_id": f"mock-kling-{int(time.time())}", "status": "submitted"}

        url = f"{self.base_url}/v1/videos/image2video"
        body = {
            "model_name": model,
            "image": image_url,
            "prompt": prompt,
            "duration": duration,
            "mode": mode,
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(url, headers=self._auth_headers(), json=body)
            data = resp.json()
        if resp.status_code != 200 or data.get("code") != 0:
            raise ThirdPartyError(f"可灵 API 错误: {data.get('message')}", data=data)
        return {"task_id": data["data"]["task_id"], "status": "submitted"}

    # ============================================
    # 查任务
    # ============================================
    async def get_task(self, task_id: str) -> dict[str, Any]:
        """查询视频生成任务状态。"""
        if task_id.startswith("mock-"):
            # mock 任务：5 秒后成功
            return {
                "task_id": task_id,
                "status": "succeeded",
                "video_url": "https://example.com/mock-video.mp4",
                "duration": 5,
            }

        url = f"{self.base_url}/v1/videos/text2video/{task_id}"
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(url, headers=self._auth_headers())
            data = resp.json()
        if resp.status_code != 200:
            raise ThirdPartyError(f"查询可灵任务失败: {resp.text}", data=data)
        return data.get("data", data)

    # ============================================
    # 轮询直到完成
    # ============================================
    async def wait_for_completion(
        self,
        task_id: str,
        *,
        timeout: int = 300,
        poll_interval: int = 5,
    ) -> dict[str, Any]:
        """轮询任务直到完成 / 失败 / 超时。"""
        deadline = time.time() + timeout
        while time.time() < deadline:
            result = await self.get_task(task_id)
            status = result.get("status")
            if status in ("succeeded", "failed"):
                return result
            await asyncio.sleep(poll_interval)
        raise ThirdPartyError(f"可灵任务超时（{timeout}s）", data={"task_id": task_id})
