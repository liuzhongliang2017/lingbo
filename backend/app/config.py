"""应用配置（基于 pydantic-settings）。

启动时从 .env 文件加载，分层覆盖：环境变量 > .env > 默认值。
"""
from __future__ import annotations

import os
from functools import lru_cache
from typing import Any

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """全局配置。"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # ===== 应用基础 =====
    APP_NAME: str = "lingbo-backend"
    APP_ENV: str = Field(default="development", description="development / staging / production")
    APP_VERSION: str = "0.1.0"
    APP_DEBUG: bool = True
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    APP_TIMEZONE: str = "Asia/Shanghai"
    APP_BASE_URL: str = "http://localhost:8000"

    # ===== 安全 =====
    SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 天
    ENCRYPTION_KEY: str = ""

    # ===== 数据库 =====
    DATABASE_URL: str = "postgresql+asyncpg://lingbo:lingbo@localhost:5432/lingbo"
    DATABASE_SYNC_URL: str = "postgresql+psycopg2://lingbo:lingbo@localhost:5432/lingbo"
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_TIMEOUT: int = 30
    DB_ECHO: bool = False

    # ===== Redis =====
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_CACHE_URL: str = "redis://localhost:6379/1"
    REDIS_BROKER_URL: str = "redis://localhost:6379/2"
    REDIS_RESULT_BACKEND: str = "redis://localhost:6379/3"

    # ===== Celery =====
    CELERY_BROKER_URL: str = "redis://localhost:6379/2"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/3"
    CELERY_TASK_TIME_LIMIT: int = 600
    CELERY_TASK_SOFT_TIME_LIMIT: int = 540

    # ===== B 站 =====
    BILIBILI_APP_KEY: str = ""
    BILIBILI_APP_SECRET: str = ""
    BILIBILI_REDIRECT_URI: str = "http://localhost:3000/callback/bilibili"
    BILIBILI_LOGIN_URL: str = "https://api.bilibili.com/x/web-interface/nav"
    BILIBILI_API_BASE: str = "https://api.bilibili.com"
    BILIBILI_OAUTH_BASE: str = "https://openapi.bilibili.com"
    BILIBILI_UPLOAD_CHUNK_SIZE: int = 5 * 1024 * 1024  # 5MB

    # ===== AI 服务 =====
    KLING_API_KEY: str = ""
    KLING_API_SECRET: str = ""
    KLING_API_BASE: str = "https://api.klingai.com"

    JIMENG_ACCESS_KEY: str = ""
    JIMENG_SECRET_KEY: str = ""
    JIMENG_API_BASE: str = "https://ark.cn-beijing.volces.com/api/v3"
    JIMENG_MODEL_NAME: str = "doubao-seedance-1-0-pro-250528"

    DEEPSEEK_API_KEY: str = ""
    DEEPSEEK_API_BASE: str = "https://api.deepseek.com/v1"
    DEEPSEEK_MODEL_NAME: str = "deepseek-chat"

    QWEN_API_KEY: str = ""
    QWEN_API_BASE: str = "https://dashscope.aliyuncs.com/api/v1"
    QWEN_MODEL_NAME: str = "qwen-plus"

    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_API_BASE: str = "https://api.anthropic.com"
    CLAUDE_MODEL_NAME: str = "claude-3-5-sonnet-20241022"

    OPENAI_API_KEY: str = ""
    OPENAI_API_BASE: str = "https://api.openai.com/v1"
    OPENAI_MODEL_NAME: str = "gpt-4o-mini"

    # ===== OSS =====
    OSS_ACCESS_KEY_ID: str = ""
    OSS_ACCESS_KEY_SECRET: str = ""
    OSS_BUCKET_NAME: str = "lingbo-media"
    OSS_ENDPOINT: str = "oss-cn-hangzhou.aliyuncs.com"
    OSS_REGION: str = "cn-hangzhou"
    OSS_BASE_URL: str = "https://lingbo-media.oss-cn-hangzhou.aliyuncs.com"

    # ===== 日志 =====
    LOG_LEVEL: str = "INFO"
    LOG_PATH: str = "./logs"
    LOG_ROTATION: str = "100 MB"
    LOG_RETENTION: str = "30 days"

    # ===== 限流 =====
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_BURST: int = 100

    # ===== CORS =====
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"

    # ===== 业务 =====
    SIGNUP_REQUIRE_EMAIL_VERIFY: bool = False
    PUBLISH_MAX_DELAY_SECONDS: int = 30 * 24 * 3600  # 30 天
    VIDEO_GEN_MAX_CONCURRENCY: int = 10
    HOTSPOT_CRAWL_INTERVAL_BILIBILI: int = 300
    HOTSPOT_CRAWL_INTERVAL_WEIBO: int = 600

    # ===== 派生属性 =====
    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"

    @property
    def is_development(self) -> bool:
        return self.APP_ENV == "development"

    @field_validator("DATABASE_URL")
    @classmethod
    def _validate_asyncpg_url(cls, v: str) -> str:
        if not v.startswith("postgresql+asyncpg://"):
            raise ValueError("DATABASE_URL 必须使用 asyncpg 异步驱动 (postgresql+asyncpg://)")
        return v

    @field_validator("DATABASE_SYNC_URL")
    @classmethod
    def _validate_sync_url(cls, v: str) -> str:
        if "postgresql+" not in v or "asyncpg" in v:
            raise ValueError("DATABASE_SYNC_URL 必须是同步驱动 (postgresql+psycopg2://)")
        return v


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """获取缓存的 Settings 单例。"""
    return Settings()


# 全局可导入实例
settings = get_settings()
