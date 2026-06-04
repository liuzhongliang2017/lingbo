"""Redis 客户端（缓存 / 限流）。"""
from __future__ import annotations

from typing import Any

import redis.asyncio as redis

from app.config import settings

# 业务缓存 Redis
cache_client: redis.Redis = redis.from_url(
    settings.REDIS_CACHE_URL,
    encoding="utf-8",
    decode_responses=True,
    max_connections=50,
    socket_timeout=5,
    socket_connect_timeout=5,
    retry_on_timeout=True,
)

# 通用 Redis（限流、计数器等）
redis_client: redis.Redis = redis.from_url(
    settings.REDIS_URL,
    encoding="utf-8",
    decode_responses=True,
    max_connections=50,
    socket_timeout=5,
    socket_connect_timeout=5,
    retry_on_timeout=True,
)


async def get_redis() -> redis.Redis:
    """FastAPI 依赖：注入 Redis 客户端。"""
    return redis_client


async def get_cache() -> redis.Redis:
    """FastAPI 依赖：注入缓存 Redis。"""
    return cache_client


# ========== 常用缓存方法 ==========
async def cache_get(key: str) -> Any | None:
    return await cache_client.get(key)


async def cache_set(key: str, value: str, ttl: int = 300) -> None:
    await cache_client.setex(key, ttl, value)


async def cache_delete(key: str) -> None:
    await cache_client.delete(key)


async def incr_with_ttl(key: str, ttl: int) -> int:
    """原子自增 + 首次设置 TTL。"""
    async with cache_client.pipeline() as pipe:
        await pipe.incr(key)
        await pipe.expire(key, ttl)
        results = await pipe.execute()
    return int(results[0])


async def close_redis() -> None:
    """关闭 Redis 连接池。"""
    await redis_client.close()
    await cache_client.close()
