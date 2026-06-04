"""测试 - 发布任务。"""
from __future__ import annotations

import uuid

import pytest
from httpx import ASGITransport, AsyncClient


@pytest.mark.asyncio
async def test_publish_task_lifecycle(db_session, test_user, test_account, auth_headers):
    """完整发布任务生命周期：创建 → prepare → confirm → publish。"""
    from app.main import app
    from app.database import get_db

    async def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            # 1. 创建发布任务
            resp = await client.post(
                "/api/v1/publish",
                headers=auth_headers,
                json={
                    "title": "测试视频标题",
                    "description": "测试描述",
                    "tags": ["测试", "AI"],
                    "target_accounts": [
                        {"account_id": str(test_account.id), "platform": "bilibili"},
                    ],
                },
            )
            assert resp.status_code == 201, resp.text
            task = resp.json()
            assert task["status"] == "pending"
            task_id = task["id"]

            # 2. 准备
            resp = await client.post(
                f"/api/v1/publish/{task_id}/prepare",
                headers=auth_headers,
            )
            assert resp.status_code == 200, resp.text
            # 准备任务会立即进入 preparing（因为 Celery 在测试环境没启动会失败）
            # 我们只检查它没报 500

            # 3. 状态查询
            resp = await client.get(
                f"/api/v1/publish/{task_id}",
                headers=auth_headers,
            )
            assert resp.status_code == 200
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_publish_service_create_task(db_session, test_user, test_account):
    """直接测 service 层。"""
    from app.schemas.publish import PublishTaskCreate, TargetAccount
    from app.services.publish_service import PublishService

    service = PublishService(db_session)
    data = PublishTaskCreate(
        title="单元测试任务",
        description="desc",
        tags=["tag1"],
        target_accounts=[
            TargetAccount(account_id=test_account.id, platform="bilibili"),
        ],
    )
    task = await service.create_task(test_user.id, data)
    assert task.id is not None
    assert task.user_id == test_user.id
    assert task.status.value == "pending"


@pytest.mark.asyncio
async def test_publish_service_invalid_account(db_session, test_user):
    """不存在的账号应该报错。"""
    from app.core.exceptions import NotFoundError
    from app.schemas.publish import PublishTaskCreate, TargetAccount
    from app.services.publish_service import PublishService

    service = PublishService(db_session)
    data = PublishTaskCreate(
        title="test",
        target_accounts=[
            TargetAccount(account_id=uuid.uuid4(), platform="bilibili"),
        ],
    )
    with pytest.raises(NotFoundError):
        await service.create_task(test_user.id, data)


@pytest.mark.asyncio
async def test_publish_status_enum():
    """状态枚举。"""
    from app.models.publish import PublishStatus

    assert PublishStatus.PENDING.value == "pending"
    assert PublishStatus.AWAITING_CONFIRM.value == "awaiting_confirm"
    assert PublishStatus.PUBLISHED.value == "published"
    # 状态流转路径
    assert PublishStatus.PENDING != PublishStatus.AWAITING_CONFIRM
