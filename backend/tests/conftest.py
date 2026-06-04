"""Pytest 配置 & 共享 fixtures。

测试策略：
    - 默认用 SQLite 内存数据库（无 PG 也能跑）
    - 关闭真实 Redis 连接
    - 关闭真实 Celery（直接 .apply()）
    - 关闭真实外部 API（httpx mock）
"""
from __future__ import annotations

import asyncio
import os
import uuid
from collections.abc import AsyncIterator
from typing import Any

# 测试期环境变量必须在 import app.* 之前
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("APP_DEBUG", "false")
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-pytest-only")
os.environ.setdefault(
    "ENCRYPTION_KEY",
    "VGhpcyBpcyBhIDMyLWJ5dGUga2V5IGZvciB0ZXN0cyEhIQ==",  # 32 字节 base64
)
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("DATABASE_SYNC_URL", "sqlite:///:memory:")
os.environ.setdefault("DB_ECHO", "false")

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

# 引入 models 以注册到 Base.metadata
from app.database import Base  # noqa: E402
from app.models import account, publish, script, user, video  # noqa: E402, F401


# ============================================
# Session 级别：建表一次
# ============================================
@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def test_engine():
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
        future=True,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(test_engine) -> AsyncIterator[AsyncSession]:
    SessionLocal = async_sessionmaker(
        bind=test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    async with SessionLocal() as session:
        yield session
        await session.rollback()


# ============================================
# 覆盖依赖：DB / Redis
# ============================================
@pytest_asyncio.fixture
async def app_client(db_session) -> AsyncIterator[AsyncClient]:
    """带覆盖依赖的 FastAPI 客户端。"""
    # 必须先 import app，然后才能覆盖
    from app.api import deps as api_deps
    from app.database import get_db
    from app.main import app

    async def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db

    # Redis：使用 fakeredis
    import fakeredis.aioredis

    fake_redis = fakeredis.aioredis.FakeRedis(decode_responses=True)
    app.dependency_overrides[api_deps.get_current_user.__wrapped__] = lambda: None  # type: ignore

    from app.api.deps import _bearer_scheme  # noqa

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client

    app.dependency_overrides.clear()


# ============================================
# 工具 fixtures
# ============================================
@pytest_asyncio.fixture
async def test_user(db_session: AsyncSession):
    """插入一个测试用户。"""
    from app.core.security import hash_password
    from app.models.user import PlanTier, User

    user = User(
        id=uuid.uuid4(),
        email="test@lingbo.ai",
        password_hash=hash_password("test-password-123"),
        name="Tester",
        plan=PlanTier.PRO,
        is_active=True,
        is_admin=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def auth_headers(test_user) -> dict[str, str]:
    """生成测试用户的 Authorization 头。"""
    from app.core.security import create_access_token

    token = create_access_token(
        subject=test_user.id,
        extra={"email": test_user.email, "plan": test_user.plan.value},
    )
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def test_account(db_session: AsyncSession, test_user):
    """插入一个 B 站测试账号。"""
    from app.models.account import Account, AccountStatus

    acc = Account(
        id=uuid.uuid4(),
        user_id=test_user.id,
        platform="bilibili",
        account_id="12345678",
        account_name="Test Bili",
        access_token_enc="dGVzdA==",  # base64 "test"（仅占位）
        status=AccountStatus.ACTIVE,
        is_default=True,
    )
    db_session.add(acc)
    await db_session.commit()
    await db_session.refresh(acc)
    return acc
