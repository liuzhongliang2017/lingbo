"""DeepSeek API 客户端（OpenAI 兼容接口）。

用于脚本生成（主力）。
"""
from __future__ import annotations

import json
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


class DeepSeekClient:
    """DeepSeek API 客户端。"""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
    ) -> None:
        self.api_key = api_key or settings.DEEPSEEK_API_KEY
        self.base_url = base_url or settings.DEEPSEEK_API_BASE
        self.model = model or settings.DEEPSEEK_MODEL_NAME

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((httpx.HTTPError,)),
        reraise=True,
    )
    async def chat(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        response_format: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """通用 chat 调用。

        Args:
            messages: [{"role": "system|user|assistant", "content": "..."}]
            model: 覆盖默认模型
            temperature: 0-2
            max_tokens: 最大输出
            response_format: {"type": "json_object"} 强制 JSON
        """
        if not self.is_configured:
            # 兜底返回 mock（MVP 占位）
            logger.warning("DeepSeek API key 未配置，返回 mock 结果")
            return self._mock_response(messages)

        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        body: dict[str, Any] = {
            "model": model or self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
        if response_format:
            body["response_format"] = response_format

        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, headers=headers, json=body)
            data = resp.json()

        if resp.status_code != 200 or "choices" not in data:
            raise ThirdPartyError(
                f"DeepSeek API 错误 {resp.status_code}: {data}",
                data=data,
            )
        return data

    async def generate_script(
        self,
        topic: str,
        *,
        style: str = "news",
        platform_tone: str = "bilibili",
        duration_seconds: int = 60,
        extra_context: str = "",
    ) -> dict[str, Any]:
        """生成视频脚本（JSON 格式）。

        Returns:
            {
                "title": "...",
                "hook": "...",
                "script": "...",
                "tags": ["...", "..."],
                "cover_text": "...",
                "usage": {"prompt_tokens": ..., "completion_tokens": ..., "total_tokens": ...}
            }
        """
        from app.services.ai.prompt import PromptManager

        prompt_mgr = PromptManager()
        sys_prompt, user_prompt = prompt_mgr.get_script_prompt(
            style=style,
            topic=topic,
            platform_tone=platform_tone,
            duration_seconds=duration_seconds,
            extra_context=extra_context,
        )

        try:
            data = await self.chat(
                messages=[
                    {"role": "system", "content": sys_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.8,
                max_tokens=min(duration_seconds * 6, 4000),
                response_format={"type": "json_object"},
            )
            content = data["choices"][0]["message"]["content"]
            usage = data.get("usage", {})
            parsed = json.loads(content)
            parsed["usage"] = usage
            return parsed
        except Exception as e:
            logger.warning("DeepSeek generate_script failed, fallback to mock", error=str(e))
            return self._mock_script(topic, style)

    # ============================================
    # Mock（API Key 缺失时使用）
    # ============================================
    def _mock_response(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        return {
            "id": "mock-deepseek",
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": json.dumps(
                            {
                                "title": "[Mock] 这是一个测试标题",
                                "hook": "你有没有想过，AI 时代普通人能做什么？",
                                "script": "这是灵播 MVP 的占位脚本。配置 DEEPSEEK_API_KEY 后将自动启用真实生成。",
                                "tags": ["AI", "内容运营", "MVP"],
                                "cover_text": "AI 时代普通人能做什么",
                            },
                            ensure_ascii=False,
                        ),
                    },
                    "finish_reason": "stop",
                }
            ],
            "usage": {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150},
        }

    def _mock_script(self, topic: str, style: str) -> dict[str, Any]:
        return {
            "title": f"[Mock] {topic}",
            "hook": "你有没有想过...",
            "script": f"这是一个 {style} 风格的占位脚本，主题：{topic}。",
            "tags": ["AI", "Mock", style],
            "cover_text": topic,
            "usage": {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150},
        }
