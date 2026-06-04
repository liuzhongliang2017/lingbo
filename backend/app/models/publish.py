"""发布任务模型。"""
from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    DateTime,
    Enum,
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
    from app.models.user import User
    from app.models.video import Video


class PublishStatus(str, enum.Enum):
    """发布任务状态。

    状态机：
        pending → preparing → awaiting_confirm → publishing → published
                                                ↘ failed
                                                ↘ cancelled
    """

    PENDING = "pending"  # 已创建，等待调度
    PREPARING = "preparing"  # 准备中（生成视频/封面/...）
    AWAITING_CONFIRM = "awaiting_confirm"  # ⭐ 等待用户最终确认
    SCHEDULED = "scheduled"  # 已排期
    PUBLISHING = "publishing"  # 正在发布
    PUBLISHED = "published"  # 已发布
    FAILED = "failed"  # 失败
    CANCELLED = "cancelled"  # 用户取消
    PARTIAL_SUCCESS = "partial_success"  # 部分账号成功


class PublishTask(UUIDMixin, TimestampMixin, Base):
    """发布任务表。"""

    __tablename__ = "publish_tasks"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="创建者",
    )
    video_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("videos.id", ondelete="SET NULL"),
        nullable=True,
        comment="关联视频（可空，纯文本发布无视频）",
    )
    # ===== 内容 =====
    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="发布标题",
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="发布描述/简介",
    )
    tags: Mapped[list[str] | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="标签列表（JSON array）",
    )
    cover_url: Mapped[str | None] = mapped_column(
        String(512),
        nullable=True,
        comment="封面 URL",
    )
    # ===== 目标 =====
    target_accounts: Mapped[list[dict]] = mapped_column(
        JSONB,
        nullable=False,
        comment="目标账号列表 [{account_id, platform}, ...]",
    )
    platform_options: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="各平台特定参数（分区、版权、@用户...）",
    )
    # ===== 排期 =====
    schedule_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
        comment="排期发布时间（NULL 表示立即）",
    )
    # ===== 状态 =====
    status: Mapped[PublishStatus] = mapped_column(
        Enum(PublishStatus, name="publish_status", values_callable=lambda x: [e.value for e in x]),
        default=PublishStatus.PENDING,
        nullable=False,
        index=True,
        comment="任务状态",
    )
    publish_results: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="每个账号的发布结果 {account_id: {platform, status, remote_id, error}}",
    )
    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="最后一次失败信息",
    )
    retry_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="重试次数",
    )
    # ===== 审计 =====
    confirmed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="用户确认时间",
    )
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
        comment="实际发布时间",
    )
    celery_task_id: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
        comment="Celery 任务 ID",
    )
    extra_data: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="扩展元数据",
    )

    # ========== 关系 ==========
    user: Mapped["User"] = relationship("User", back_populates="publish_tasks")
    video: Mapped["Video | None"] = relationship("Video", back_populates="publish_tasks")

    __table_args__ = (
        Index("ix_publish_tasks_user_status", "user_id", "status"),
        Index("ix_publish_tasks_status_schedule", "status", "schedule_at"),
    )

    def __repr__(self) -> str:
        return f"<PublishTask {self.title[:30]} status={self.status}>"
