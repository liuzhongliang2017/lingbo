"""测试 - 用户认证。"""
from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_and_login(db_session):
    """端到端：注册 → 登录 → 拿 token → 访问 /me。"""
    from app.main import app
    from app.database import get_db
    from httpx import ASGITransport

    async def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            # 1. 注册
            resp = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": "newuser@lingbo.ai",
                    "password": "secure-pass-123",
                    "name": "NewUser",
                },
            )
            assert resp.status_code == 201, resp.text
            data = resp.json()
            assert "access_token" in data
            assert data["user"]["email"] == "newuser@lingbo.ai"

            # 2. 登录
            resp = await client.post(
                "/api/v1/auth/login",
                json={"email": "newuser@lingbo.ai", "password": "secure-pass-123"},
            )
            assert resp.status_code == 200, resp.text
            token = resp.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            # 3. 访问 /me
            resp = await client.get("/api/v1/auth/me", headers=headers)
            assert resp.status_code == 200
            assert resp.json()["email"] == "newuser@lingbo.ai"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_register_duplicate_email(db_session):
    from app.main import app
    from app.database import get_db
    from httpx import ASGITransport
    from app.core.security import hash_password
    from app.models.user import PlanTier, User
    import uuid as _uuid

    # 先插一个用户
    user = User(
        id=_uuid.uuid4(),
        email="dup@lingbo.ai",
        password_hash=hash_password("whatever12345"),
        name="dup",
        plan=PlanTier.FREE,
    )
    db_session.add(user)
    await db_session.commit()

    async def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": "dup@lingbo.ai",
                    "password": "another-password",
                    "name": "Dup",
                },
            )
            assert resp.status_code in (400, 422), resp.text
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_login_wrong_password(db_session, test_user):
    from app.main import app
    from app.database import get_db
    from httpx import ASGITransport

    async def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.post(
                "/api/v1/auth/login",
                json={"email": test_user.email, "password": "wrong-password"},
            )
            assert resp.status_code == 401
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_password_hashing():
    from app.core.security import hash_password, verify_password

    plain = "my-secret-123456"
    hashed = hash_password(plain)
    assert hashed != plain
    assert verify_password(plain, hashed)
    assert not verify_password("wrong", hashed)


@pytest.mark.asyncio
async def test_jwt_roundtrip():
    import uuid
    from app.core.security import create_access_token, decode_token, verify_token_type

    uid = uuid.uuid4()
    token = create_access_token(subject=uid, extra={"foo": "bar"})
    payload = decode_token(token)
    assert payload["sub"] == str(uid)
    assert payload["foo"] == "bar"
    assert payload["type"] == "access"
    verify_token_type(payload, "access")
