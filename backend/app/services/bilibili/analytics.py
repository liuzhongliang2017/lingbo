"""B 站数据抓取。

拉取视频的播放/点赞/评论/收藏/分享等指标。
"""
from __future__ import annotations

from typing import Any

from app.core.exceptions import BilibiliAPIError
from app.core.logging import logger
from app.services.bilibili.client import BilibiliClient


class BilibiliAnalytics:
    """B 站数据抓取器。"""

    def __init__(self, access_token: str) -> None:
        self.client = BilibiliClient(access_token)

    async def get_video_overview(self, bvid: str) -> dict[str, Any]:
        """获取视频基础概览。"""
        try:
            data = await self.client.get_video_stat(bvid)
        except BilibiliAPIError as e:
            logger.warning("Bilibili get_video_stat failed", bvid=bvid, error=str(e))
            return {}

        stat = data.get("stat", {})
        return {
            "bvid": bvid,
            "view": stat.get("view", 0),
            "like": stat.get("like", 0),
            "favorite": stat.get("favorite", 0),
            "coin": stat.get("coin", 0),
            "share": stat.get("share", 0),
            "reply": stat.get("reply", 0),
            "danmaku": stat.get("danmaku", 0),
            "title": data.get("title"),
            "pubdate": data.get("pubdate"),
        }

    async def get_video_trend(self, bvid: str, days: int = 7) -> list[dict[str, Any]]:
        """获取视频近期数据趋势。"""
        try:
            data = await self.client.get_daily_data(bvid)
        except BilibiliAPIError:
            return []

        trend = data.get("data", {}).get("trend", {})
        result = []
        for metric_name, points in trend.items():
            for point in points:
                result.append(
                    {
                        "bvid": bvid,
                        "metric": metric_name,
                        "value": point.get("value", 0),
                        "date": point.get("date", ""),
                    }
                )
        return result

    async def get_account_summary(self, mid: str) -> dict[str, Any]:
        """获取 UP 主账号摘要。"""
        try:
            user_info = await self.client.get_user_info_by_mid(mid)
        except BilibiliAPIError:
            return {}
        return {
            "mid": mid,
            "name": user_info.get("name"),
            "face": user_info.get("face"),
            "fans": user_info.get("follower", 0),
            "level": user_info.get("level_info", {}).get("current_level"),
            "official": user_info.get("official", {}).get("title"),
        }
