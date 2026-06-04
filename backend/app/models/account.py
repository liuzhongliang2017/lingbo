"""平台账号模型。"""
from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    Boolean,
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


class AccountStatus(str, enum.Enum):
    """平台账号状态。"""

    ACTIVE = "active"  # 正常
    EXPIRED = "expired"  # token 过期
    DISABLED = "disabled"  # 平台禁用
    PENDING = "pending"  # 等待授权
    BANNED = "banned"  # 平台封禁
    ERROR = "error"  # 异常


class Account(UUIDMixin, TimestampMixin, Base):
    """平台账号表。

    存储用户在第三方平台（B 站 / 抖音 / ...）的授权账号。
    所有敏感凭据（access_token、refresh_token、cookies）均加密存储。
    """

    __tablename__ = "accounts"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="所属用户",
    )
    platform: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        index=True,
        comment="平台标识（bilibili/douyin/...）",
    )
    account_id: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True,
        comment="平台侧用户 ID（mid / uid）",
    )
    account_name: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        comment="账号昵称",
    )
    avatar_url: Mapped[str | None] = mapped_column(
        String(512),
        nullable=True,
        comment="平台头像 URL",
    )
    # ===== 凭据（全部加密） =====
    access_token_enc: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="access_token（AES-256-GCM 加密的 base64）",
    )
    refresh_token_enc: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="refresh_token（AES-256-GCM 加密的 base64）",
    )
    cookies_enc: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="cookies JSON（AES-256-GCM 加密的 base64）",
    )
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="access_token 过期时间",
    )
    # ===== 状态 =====
    status: Mapped[AccountStatus] = mapped_column(
        Enum(AccountStatus, name="account_status", values_callable=lambda x: [e.value for e in x]),
        default=AccountStatus.PENDING,
        nullable=False,
        index=True,
        comment="账号状态",
    )
    is_default: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="是否默认账号",
    )
    last_used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="最后使用时间",
    )
    # ===== 元数据 =====
    extra_data: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="额外元数据（粉丝数 / 等级 / ...）",
    )
    # ===== 限流 / 配额 =====
    daily_publish_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="当日发布次数",
    )
    last_publish_reset_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="发布计数重置时间",
    )

    # ========== 关系 ==========
    user: Mapped["User"] = relationship("User", back_populates="accounts")

    __table_args__ = (
        Index("ix_accounts_user_platform", "user_id", "platform"),
        Index("ix_accounts_platform_account_id", "platform", "account_id"),
    )

    def __repr__(self) -> str:
        return f"<Account {self.platform}:{self.account_name} status={self.status}>"
