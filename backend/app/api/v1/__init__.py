"""API v1 路由聚合。"""
from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import (
    accounts,
    analytics,
    auth,
    billing,
    hotspot,
    publish,
    scripts,
    users,
    videos,
)

api_v1_router = APIRouter()
api_v1_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_v1_router.include_router(users.router, prefix="/users", tags=["users"])
api_v1_router.include_router(accounts.router, prefix="/accounts", tags=["accounts"])
api_v1_router.include_router(publish.router, prefix="/publish", tags=["publish"])
api_v1_router.include_router(scripts.router, prefix="/scripts", tags=["scripts"])
api_v1_router.include_router(videos.router, prefix="/videos", tags=["videos"])
api_v1_router.include_router(hotspot.router, prefix="/hotspot", tags=["hotspot"])
api_v1_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
api_v1_router.include_router(billing.router, prefix="/billing", tags=["billing"])
