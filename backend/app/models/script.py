"""AI 脚本模型。"""
from __future__ import annotations

import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Enum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.video import Video


class ScriptStyle(str, enum.Enum):
    """脚本风格。"""

    NEWS = "news"  # 资讯
    RECOMMEND = "recommend"  # 种草
    STORY = "story"  # 剧情
    SALES = "sales"  # 带货
    ENTERTAINMENT = "entertainment"  # 娱乐
    TUTORIAL = "tutorial"  # 教程
    OTHER = "other"


class Script(UUIDMixin, TimestampMixin, Base):
    """AI 脚本表。"""

    __tablename__ = "scripts"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="创建者",
    )
    topic: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="主题/标题",
    )
    style: Mapped[ScriptStyle] = mapped_column(
        Enum(ScriptStyle, name="script_style", values_callable=lambda x: [e.value for e in x]),
        default=ScriptStyle.NEWS,
        nullable=False,
        comment="脚本风格",
    )
    # ===== 输入 =====
    source_hotspot_id: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
        comment="来源热点 ID",
    )
    reference_materials: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="参考资料（原文/链接/...）",
    )
    duration_seconds: Mapped[int] = mapped_column(
        Integer,
        default=60,
        nullable=False,
        comment="目标时长（秒）",
    )
    target_platform: Mapped[str | None] = mapped_column(
        String(32),
        nullable=True,
        comment="目标平台调性",
    )
    # ===== 输出 =====
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="脚本内容（口播稿）",
    )
    structured_output: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="结构化输出 {title, hook, scenes, tags, cover_text, ...}",
    )
    # ===== AI 资源 =====
    model: Mapped[str] = mapped_column(
        String(64),
        default="deepseek-v3",
        nullable=False,
        comment="使用的 LLM 模型",
    )
    prompt_tokens: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="prompt token 数"
    )
    completion_tokens: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="completion token 数"
    )
    total_tokens: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="总 token 数"
    )
    cost_cny: Mapped[float] = mapped_column(
        # 用 Float 简化 MVP；后续可换 Numeric
        nullable=True,
        comment="花费（人民币元）",
    )

    # ========== 关系 ==========
    user: Mapped["User"] = relationship("User", back_populates="scripts")
    videos: Mapped[list["Video"]] = relationship(
        "Video",
        back_populates="script",
        lazy="dynamic",
    )

    def __repr__(self) -> str:
        return f"<Script {self.topic[:30]} style={self.style}>"
