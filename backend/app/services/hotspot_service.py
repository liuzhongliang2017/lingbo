"""热点服务。

抓取 / 查询 / 归一化各平台热点。
MVP 阶段先用 B 站 + 微博，其他平台先留接口。
"""
from __future__ import annotations

import hashlib
from typing import Any

import httpx

from app.core.logging import logger


class HotspotService:
    """热点服务。"""

    # B 站热门（公开 API）
    BILI_HOT_URL = "https://api.bilibili.com/x/web-interface/ranking/v2"
    BILI_HOT_SEARCH_URL = "https://api.bilibili.com/x/web-interface/search/square"

    # 微博热搜（公开接口）
    WEIBO_HOT_URL = "https://weibo.com/ajax/side/hotSearch"

    async def fetch_bilibili_hot(self, limit: int = 50) -> list[dict[str, Any]]:
        """抓取 B 站热门。"""
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(
                    self.BILI_HOT_URL,
                    params={"rid": 0, "type": "all"},
                    headers={"User-Agent": "Mozilla/5.0 Lingbo/1.0"},
                )
                data = resp.json()
            items = data.get("data", {}).get("list", [])
        except Exception as e:
            logger.warning("Bilibili hot fetch failed", error=str(e))
            return []

        return [
            self._normalize_bilibili(item)
            for item in items[:limit]
        ]

    async def fetch_weibo_hot(self, limit: int = 50) -> list[dict[str, Any]]:
        """抓取微博热搜。"""
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(
                    self.WEIBO_HOT_URL,
                    headers={
                        "User-Agent": "Mozilla/5.0 Lingbo/1.0",
                        "Referer": "https://weibo.com/",
                    },
                )
                data = resp.json()
            items = data.get("data", {}).get("realtime", [])
        except Exception as e:
            logger.warning("Weibo hot fetch failed", error=str(e))
            return []

        return [self._normalize_weibo(item) for item in items[:limit]]

    # ============================================
    # 归一化
    # ============================================
    def _normalize_bilibili(self, item: dict[str, Any]) -> dict[str, Any]:
        title = item.get("title", "")
        bvid = item.get("bvid", "")
        return {
            "platform": "bilibili",
            "topic_id": bvid,
            "title": title,
            "url": f"https://www.bilibili.com/video/{bvid}" if bvid else "",
            "heat_score": int(item.get("stat", {}).get("view", 0)),
            "category": item.get("tname", ""),
            "keywords": [],
            "publish_time": None,
            "crawl_time": self._now_iso(),
            "fingerprint": self._fingerprint("bilibili", bvid, title),
        }

    def _normalize_weibo(self, item: dict[str, Any]) -> dict[str, Any]:
        word = item.get("word", "")
        return {
            "platform": "weibo",
            "topic_id": str(item.get("mid", "")),
            "title": word,
            "url": f"https://s.weibo.com/weibo?q=%23{word}%23",
            "heat_score": int(item.get("num", 0)),
            "category": item.get("category", ""),
            "keywords": [],
            "publish_time": None,
            "crawl_time": self._now_iso(),
            "fingerprint": self._fingerprint("weibo", word, word),
        }

    @staticmethod
    def _fingerprint(*parts: str) -> str:
        return hashlib.sha1("|".join(parts).encode()).hexdigest()

    @staticmethod
    def _now_iso() -> str:
        from datetime import datetime, timezone

        return datetime.now(tz=timezone.utc).isoformat()
