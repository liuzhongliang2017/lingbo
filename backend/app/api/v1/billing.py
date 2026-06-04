"""计费 / 订阅 API（MVP 阶段仅占位）。"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_current_active_user
from app.models.user import PlanTier, User
from app.schemas.common import MessageResponse

router = APIRouter()


@router.get(
    "/plans",
    summary="可用订阅计划",
)
async def list_plans() -> dict:
    """MVP 阶段的定价档位。完整版本会接支付。"""
    return {
        "plans": [
            {
                "id": "free",
                "name": "免费",
                "price_cny_month": 0,
                "features": [
                    "每月 5 条 AI 脚本",
                    "每月 2 条 AI 视频",
                    "1 个 B 站账号",
                ],
            },
            {
                "id": "pro",
                "name": "专业版",
                "price_cny_month": 99,
                "features": [
                    "每月 100 条 AI 脚本",
                    "每月 30 条 AI 视频",
                    "5 个 B 站账号",
                    "热点雷达",
                ],
            },
            {
                "id": "team",
                "name": "团队版",
                "price_cny_month": 299,
                "features": [
                    "无限 AI 脚本",
                    "每月 200 条 AI 视频",
                    "20 个 B 站账号",
                    "多用户协作",
                    "数据看板",
                ],
            },
            {
                "id": "enterprise",
                "name": "企业定制",
                "price_cny_month": None,
                "features": ["联系商务定制", "API 接入", "私有化部署"],
            },
        ]
    }


@router.get(
    "/subscription",
    summary="我的订阅",
)
async def my_subscription(
    user: User = Depends(get_current_active_user),
) -> dict:
    return {
        "user_id": str(user.id),
        "plan": user.plan,
        "is_active": user.is_active,
        "created_at": user.created_at,
    }


@router.post(
    "/upgrade",
    response_model=MessageResponse,
    summary="升级订阅（占位）",
)
async def upgrade(
    plan: str,
    user: User = Depends(get_current_active_user),
) -> MessageResponse:
    try:
        new_plan = PlanTier(plan)
    except ValueError as e:
        from app.core.exceptions import ValidationError

        raise ValidationError(f"无效的计划: {plan}") from e

    # TODO: 接支付（MVP 先手动改库）
    return MessageResponse(
        message=f"升级到 {new_plan.value} 功能开发中，请联系商务",
        data={"target_plan": new_plan.value},
    )


@router.get(
    "/usage",
    summary="本月用量",
)
async def my_usage(
    user: User = Depends(get_current_active_user),
) -> dict:
    # TODO: 真实统计
    return {
        "user_id": str(user.id),
        "period": "current_month",
        "scripts_generated": 0,
        "videos_generated": 0,
        "publishes_completed": 0,
        "cost_cny": 0.0,
    }
