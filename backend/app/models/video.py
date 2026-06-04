"""AI 视频模型。"""
from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.publish import PublishTask
    from app.models.script import Script
    from app.models.user import User


class VideoStatus(str, enum.Enum):
    """视频生成状态。"""

    PENDING = "pending"
    GENERATING = "generating"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Video(UUIDMixin, TimestampMixin, Base):
    """AI 视频表。"""

    __tablename__ = "videos"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="创建者",
    )
    script_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("scripts.id", ondelete="SET NULL"),
        nullable=True,
        comment="来源脚本",
    )
    # ===== 输入 =====
    prompt: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="视频生成 prompt",
    )
    negative_prompt: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="反向 prompt",
    )
    reference_image_url: Mapped[str | None] = mapped_column(
        String(512),
        nullable=True,
        comment="参考图 URL（图生视频）",
    )
    # ===== 模型 =====
    model: Mapped[str] = mapped_column(
        String(64),
        default="kling-v1",
        nullable=False,
        comment="AI 模型（kling/jimeng/vidu/...）",
    )
    model_params: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="模型参数（duration/resolution/cfg_scale/...）",
    )
    # ===== 输出 =====
    status: Mapped[VideoStatus] = mapped_column(
        Enum(VideoStatus, name="video_status", values_callable=lambda x: [e.value for e in x]),
        default=VideoStatus.PENDING,
        nullable=False,
        index=True,
        comment="生成状态",
    )
    video_url: Mapped[str | None] = mapped_column(
        String(512),
        nullable=True,
        comment="生成后的视频 URL（OSS）",
    )
    cover_url: Mapped[str | None] = mapped_column(
        String(512),
        nullable=True,
        comment="封面图 URL",
    )
    duration_seconds: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="视频时长（秒）"
    )
    resolution: Mapped[str | None] = mapped_column(
        String(16), nullable=True, comment="分辨率（720P/1080P）"
    )
    # ===== 远程任务 =====
    remote_task_id: Mapped[str | None] = mapped_column(
        String(128), nullable=True, comment="AI 服务商返回的 task_id"
    )
    remote_response: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, comment="AI 服务商原始响应"
    )
    error_message: Mapped[str | None] = mapped_column(
        Text, nullable=True, comment="失败信息"
    )
    # ===== 成本 =====
    cost_cny: Mapped[float | None] = mapped_column(
        Float, nullable=True, comment="花费（人民币元）"
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="完成时间"
    )
    # ===== 元数据 =====
    file_size: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="文件大小（字节）"
    )
    celery_task_id: Mapped[str | None] = mapped_column(
        String(64), nullable=True, comment="Celery 任务 ID"
    )

    # ========== 关系 ==========
    user: Mapped["User"] = relationship("User", back_populates="videos")
    script: Mapped["Script | None"] = relationship("Script", back_populates="videos")
    publish_tasks: Mapped[list["PublishTask"]] = relationship(
        "PublishTask",
        back_populates="video",
        lazy="dynamic",
    )

    __table_args__ = (
        Index("ix_videos_user_status", "user_id", "status"),
    )

    def __repr__(self) -> str:
        return f"<Video {self.model} status={self.status}>"
