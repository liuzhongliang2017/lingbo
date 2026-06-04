"""用户认证服务。"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.exceptions import AuthenticationError, BusinessError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
    verify_token_type,
)
from app.models.user import PlanTier, User
from app.schemas.user import UserCreate


class AuthService:
    """认证服务。"""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    # ============================================
    # 注册
    # ============================================
    async def register(self, data: UserCreate) -> User:
        """注册新用户。"""
        # 查重
        result = await self.db.execute(
            select(User).where(
                or_(User.email == data.email, User.name == data.name)
            )
        )
        if result.scalar_one_or_none():
            raise BusinessError("邮箱或用户名已被注册")

        user = User(
            email=data.email,
            password_hash=hash_password(data.password),
            name=data.name,
            company=data.company,
            avatar_url=data.avatar_url,
            plan=PlanTier.FREE,
            is_active=True,
            is_admin=False,
        )
        self.db.add(user)
        try:
            await self.db.commit()
        except IntegrityError as e:
            await self.db.rollback()
            raise BusinessError("注册失败：邮箱可能已存在") from e
        await self.db.refresh(user)
        return user

    # ============================================
    # 登录
    # ============================================
    async def login(self, email: str, password: str) -> tuple[User, str, str]:
        """登录，返回 (user, access_token, refresh_token)。"""
        result = await self.db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        if user is None:
            raise AuthenticationError("邮箱或密码错误")
        if not user.is_active:
            raise AuthenticationError("账号已停用")
        if not verify_password(password, user.password_hash):
            raise AuthenticationError("邮箱或密码错误")

        user.last_login_at = datetime.now(tz=timezone.utc)
        await self.db.commit()
        await self.db.refresh(user)

        access = create_access_token(
            subject=user.id,
            extra={"email": user.email, "plan": user.plan.value},
        )
        refresh = create_refresh_token(subject=user.id)
        return user, access, refresh

    # ============================================
    # 刷新 token
    # ============================================
    async def refresh(self, refresh_token: str) -> tuple[str, str]:
        """用 refresh_token 换新的 access/refresh。"""
        payload = decode_token(refresh_token)
        verify_token_type(payload, "refresh")

        user_id_str = payload.get("sub")
        try:
            user_id = uuid.UUID(user_id_str) if user_id_str else None
        except ValueError as e:
            raise AuthenticationError("token 中 sub 格式错误") from e

        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if user is None or not user.is_active:
            raise AuthenticationError("用户不存在或已停用")

        access = create_access_token(
            subject=user.id,
            extra={"email": user.email, "plan": user.plan.value},
        )
        new_refresh = create_refresh_token(subject=user.id)
        return access, new_refresh

    # ============================================
    # 修改密码
    # ============================================
    async def change_password(
        self,
        user: User,
        old_password: str,
        new_password: str,
    ) -> None:
        if not verify_password(old_password, user.password_hash):
            raise AuthenticationError("原密码错误")
        user.password_hash = hash_password(new_password)
        await self.db.commit()

    # ============================================
    # 辅助
    # ============================================
    @staticmethod
    def access_token_expire_seconds() -> int:
        return settings.JWT_EXPIRE_MINUTES * 60
