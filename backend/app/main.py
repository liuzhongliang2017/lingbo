"""FastAPI 应用入口。"""
from __future__ import annotations

import time
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse, ORJSONResponse
from sqlalchemy import text

from app.api.v1 import api_v1_router
from app.config import settings
from app.core.exceptions import LingboException, lingbo_exception_handler
from app.core.logging import configure_logging, logger
from app.database import close_db
from app.redis_client import close_redis

# ============================================
# 初始化日志
# ============================================
configure_logging(
    level=settings.LOG_LEVEL,
    log_path=settings.LOG_PATH,
    rotation=settings.LOG_ROTATION,
    retention=settings.LOG_RETENTION,
)

# ============================================
# 应用生命周期
# ============================================
_startup_time: float = 0.0


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用启动/关闭钩子。"""
    global _startup_time
    _startup_time = time.time()
    logger.info(
        "🚀 灵播后端启动",
        env=settings.APP_ENV,
        version=settings.APP_VERSION,
        debug=settings.APP_DEBUG,
    )
    yield
    logger.info("👋 灵播后端关闭")
    await close_db()
    await close_redis()


# ============================================
# FastAPI 应用
# ============================================
app = FastAPI(
    title=f"{settings.APP_NAME} API",
    description="灵播 - AI 内容运营智能体（B 站智能发布助手）",
    version=settings.APP_VERSION,
    docs_url="/docs" if settings.APP_DEBUG else None,
    redoc_url="/redoc" if settings.APP_DEBUG else None,
    openapi_url="/openapi.json" if settings.APP_DEBUG else None,
    default_response_class=ORJSONResponse,
    lifespan=lifespan,
)

# ============================================
# 中间件
# ============================================

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID", "X-Process-Time"],
)

# Gzip
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Trusted Host（生产环境启用）
if settings.is_production:
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["*"],  # TODO: 生产环境收紧
    )


# ============================================
# 请求 ID + 计时中间件
# ============================================
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    import uuid

    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    start_time = time.perf_counter()

    try:
        response = await call_next(request)
    except Exception as exc:
        logger.exception("Request failed", request_id=request_id, path=request.url.path)
        raise

    process_time_ms = (time.perf_counter() - start_time) * 1000
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time"] = f"{process_time_ms:.2f}ms"
    return response


# ============================================
# 异常处理
# ============================================
app.add_exception_handler(LingboException, lingbo_exception_handler)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """请求参数验证失败。"""
    logger.warning("Validation error", path=request.url.path, errors=exc.errors())
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "code": 422,
            "message": "请求参数验证失败",
            "errors": exc.errors(),
        },
    )


# ============================================
# 基础路由
# ============================================
@app.get("/", tags=["health"], summary="根路由")
async def root() -> dict[str, Any]:
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "env": settings.APP_ENV,
        "docs": "/docs",
    }


@app.get("/health", tags=["health"], summary="健康检查")
async def health() -> dict[str, Any]:
    """综合健康检查：DB + Redis。"""
    from app.database import engine
    from app.redis_client import redis_client

    db_ok = False
    redis_ok = False
    db_error = None
    redis_error = None

    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        db_ok = True
    except Exception as e:
        db_error = str(e)

    try:
        await redis_client.ping()
        redis_ok = True
    except Exception as e:
        redis_error = str(e)

    status_str = "healthy" if (db_ok and redis_ok) else "degraded"
    payload: dict[str, Any] = {
        "status": status_str,
        "version": settings.APP_VERSION,
        "env": settings.APP_ENV,
        "components": {
            "database": {"ok": db_ok, "error": db_error},
            "redis": {"ok": redis_ok, "error": redis_error},
        },
        "uptime_seconds": round(time.time() - _startup_time, 2),
    }
    return payload


# ============================================
# 注册 API 路由
# ============================================
app.include_router(api_v1_router, prefix="/api/v1")


# ============================================
# 启动入口
# ============================================
if __name__ == "__main__":  # pragma: no cover
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.APP_HOST,
        port=settings.APP_PORT,
        reload=settings.APP_DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
    )
