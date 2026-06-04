"""B 站视频上传（分片）。

B 站投稿流程（开放平台 4.x）：
    1. 预上传 (preupload)         → 获取 upload_id
    2. 分片上传 (upload)           → 按 5MB 分片
    3. 合并分片 (merge)            → 通知服务器合并
    4. 提交投稿 (add/edit)         → 填写标题/简介/标签/分区
    5. 等待审核                    → 异步

为简化 MVP：这里封装分片上传逻辑，并提供 publish_video 一站式接口。
"""
from __future__ import annotations

import asyncio
import os
from pathlib import Path
from typing import Any

import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import settings
from app.core.encryption import decrypt_from_b64
from app.core.exceptions import BilibiliAPIError
from app.core.logging import logger
from app.models.account import Account
from app.services.bilibili.client import BilibiliClient

# 进度回调签名
ProgressCallback = "callable[[int, int], None]"  # (uploaded_bytes, total_bytes)


class BilibiliUploader:
    """B 站视频上传器。"""

    UPLOAD_PRE_URL = "https://member.bilibili.com/preupload"
    UPLOAD_CHUNK_URL = "https://upos-sz-upcdntxy.bilivideo.com/"
    UPLOAD_END_URL = "https://member.bilibili.com/upload/v3/finish"
    ADD_ARTICLE_URL = "https://member.bilibili.com/x/vu/web/add/v3"

    def __init__(
        self,
        account: Account,
        db: AsyncSession,
    ) -> None:
        self.account = account
        self.db = db
        # 解密 access_token
        self.access_token = decrypt_from_b64(
            account.access_token_enc or "",
            associated_data=str(account.id).encode(),
        )
        self.client = BilibiliClient(self.access_token, timeout=60.0)
        self.chunk_size = settings.BILIBILI_UPLOAD_CHUNK_SIZE

    # ============================================
    # 1. 预上传
    # ============================================
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((httpx.HTTPError,)),
        reraise=True,
    )
    async def preupload(self, file_size: int, file_name: str) -> dict[str, Any]:
        """获取上传 ID 和分片上传 URL。"""
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                self.UPLOAD_PRE_URL,
                data={
                    "access_key": self.access_token,
                    "profile": "ugcfr/pc3",
                    "name": file_name,
                    "size": str(file_size),
                    "type": "video",
                    "ssl": "1",
                },
                headers={"User-Agent": "Mozilla/5.0 Lingbo/1.0"},
            )
            data = resp.json()
        if data.get("OK") != 1:
            raise BilibiliAPIError(f"预上传失败: {data}", data=data)
        return data

    # ============================================
    # 2. 分片上传
    # ============================================
    async def upload_chunks(
        self,
        file_path: str,
        upload_url: str,
        total_size: int,
        on_progress: ProgressCallback | None = None,
    ) -> None:
        """按 chunk 上传文件。"""
        uploaded = 0
        chunk_num = 0
        file_path_obj = Path(file_path)
        with open(file_path_obj, "rb") as f:
            while True:
                chunk = f.read(self.chunk_size)
                if not chunk:
                    break

                chunk_num += 1
                async with httpx.AsyncClient(timeout=120.0) as client:
                    resp = await client.put(
                        f"{upload_url}?partNumber={chunk_num}&uploadId=&chunkSize={self.chunk_size}&totalSize={total_size}",
                        content=chunk,
                        headers={
                            "Content-Type": "application/octet-stream",
                            "X-Upos-Auth": await self._get_upos_auth(),
                        },
                    )
                if resp.status_code not in (200, 201, 204):
                    raise BilibiliAPIError(
                        f"分片 {chunk_num} 上传失败: {resp.status_code} {resp.text}"
                    )

                uploaded += len(chunk)
                if on_progress:
                    try:
                        on_progress(uploaded, total_size)
                    except Exception:
                        pass

        logger.info("Bilibili upload chunks done", chunks=chunk_num, total=total_size)

    # ============================================
    # 3. 提交投稿
    # ============================================
    async def add_video(
        self,
        *,
        title: str,
        desc: str,
        tag: str | list[str],
        tid: int,
        cover_url: str | None = None,
        source: str = "Lingbo",
        no_reprint: bool = False,
        open_elec: bool = False,
        dtime: int | None = None,  # 定时发布时间戳
    ) -> dict[str, Any]:
        """提交投稿（创建视频）。"""
        if isinstance(tag, list):
            tag = ",".join(tag)

        payload: dict[str, Any] = {
            "access_key": self.access_token,
            "title": title,
            "tag": tag,
            "desc": desc,
            "tid": tid,
            "source": source,
            "no_reprint": 1 if no_reprint else 0,
            "open_elec": 1 if open_elec else 0,
        }
        if cover_url:
            payload["cover"] = cover_url
        if dtime:
            payload["dtime"] = dtime

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                self.ADD_ARTICLE_URL,
                data=payload,
                headers={"User-Agent": "Mozilla/5.0 Lingbo/1.0"},
            )
            data = resp.json()
        if data.get("code") != 0:
            raise BilibiliAPIError(
                f"投稿失败: {data.get('message')}", data=data
            )
        return data.get("data", {})

    # ============================================
    # 4. 一站式发布（高级）
    # ============================================
    async def publish_video(
        self,
        *,
        file_path: str,
        title: str,
        description: str,
        tags: list[str],
        tid: int,
        cover_url: str | None = None,
        on_progress: ProgressCallback | None = None,
    ) -> dict[str, Any]:
        """一站式发布视频（预上传 + 分片 + 投稿）。

        Returns:
            {"bvid": "...", "aid": ..., "status": ...}
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"视频文件不存在: {file_path}")

        file_size = os.path.getsize(file_path)
        file_name = os.path.basename(file_path)

        # 1. 预上传
        pre_data = await self.preupload(file_size, file_name)
        upload_url = pre_data.get("url")
        if not upload_url:
            raise BilibiliAPIError("预上传响应缺少上传 URL")

        # 2. 分片上传
        await self.upload_chunks(file_path, upload_url, file_size, on_progress)

        # 3. 提交投稿
        result = await self.add_video(
            title=title,
            desc=description,
            tag=tags,
            tid=tid,
            cover_url=cover_url,
        )

        logger.info(
            "Bilibili video published",
            bvid=result.get("bvid"),
            aid=result.get("aid"),
        )
        return result

    # ============================================
    # 5. 内部工具
    # ============================================
    async def _get_upos_auth(self) -> str:
        """生成 upos 上传鉴权字符串。"""
        # 简化实现：实际生成规则复杂（带时间戳/签名）
        # 完整实现可参考 bilibili-api 项目
        return "LingboUpload"
