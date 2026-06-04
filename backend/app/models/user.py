"""用户模型。"""
from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Enum, String, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.account import Account
    from app.models.publish import PublishTask
    from app.models.script import Script
    from app.models.video import Video


class PlanTier(str, enum.Enum):
    """订阅档位。"""

    FREE = "free"
    PRO = "pro"
    TEAM = "team"
    ENTERPRISE = "enterprise"


class User(UUIDMixin, TimestampMixin, Base):
    """用户表。"""

    __tablename__ = "users"

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
        comment="邮箱（唯一）",
    )
    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="密码哈希（bcrypt）",
    )
    name: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        comment="昵称",
    )
    company: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
        comment="公司名",
    )
    avatar_url: Mapped[str | None] = mapped_column(
        String(512),
        nullable=True,
        comment="头像 URL",
    )
    plan: Mapped[PlanTier] = mapped_column(
        Enum(PlanTier, name="plan_tier", values_callable=lambda x: [e.value for e in x]),
        default=PlanTier.FREE,
        nullable=False,
        index=True,
        comment="订阅档位",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        index=True,
        comment="是否启用",
    )
    is_admin: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="是否管理员",
    )
    last_login_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="最后登录时间",
    )

    # ========== 关系 ==========
    accounts: Mapped[list["Account"]] = relationship(
        "Account",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    publish_tasks: Mapped[list["PublishTask"]] = relationship(
        "PublishTask",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    scripts: Mapped[list["Script"]] = relationship(
        "Script",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    videos: Mapped[list["Video"]] = relationship(
        "Video",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    def __repr__(self) -> str:
        return f"<User {self.email} plan={self.plan}>"
