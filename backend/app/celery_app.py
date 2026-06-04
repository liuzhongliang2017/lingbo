"""Celery 应用配置。

启动方式：
    # Worker
    celery -A app.celery_app:celery_app worker --loglevel=INFO
    # Beat (定时任务)
    celery -A app.celery_app:celery_app beat --loglevel=INFO
    # Flower (监控)
    celery -A app.celery_app:celery_app flower --port=5555
"""
from __future__ import annotations

from celery import Celery
from celery.schedules import crontab
from kombu import Exchange, Queue

from app.config import settings
from app.core.logging import logger

# ============================================
# Celery 应用实例
# ============================================
celery_app: Celery = Celery(
    "lingbo",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.tasks.publish",
        "app.tasks.video",
        "app.tasks.script",
        "app.tasks.analytics",
        "app.tasks.hotspot",
    ],
)

# ============================================
# 基础配置
# ============================================
celery_app.conf.update(
    # 序列化
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    # 时区
    timezone=settings.APP_TIMEZONE,
    enable_utc=True,
    # 任务限制
    task_time_limit=settings.CELERY_TASK_TIME_LIMIT,
    task_soft_time_limit=settings.CELERY_TASK_SOFT_TIME_LIMIT,
    task_acks_late=True,  # 任务被 Worker 中途杀掉后会被重新派发
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=200,
    # 结果
    result_expires=3600 * 24 * 7,  # 7 天后过期
    result_extended=True,
    # 重试
    task_default_retry_delay=10,
    task_default_max_retries=3,
    # 路由
    task_default_queue="default",
    task_default_exchange="default",
    task_default_exchange_type="direct",
    task_default_routing_key="default",
    # 监控
    worker_send_task_events=True,
    task_send_sent_event=True,
)

# ============================================
# 队列定义
# ============================================
default_exchange = Exchange("default", type="direct")
priority_exchange = Exchange("priority", type="direct")

celery_app.conf.task_queues = (
    Queue("default", default_exchange, routing_key="default"),
    Queue("publish", default_exchange, routing_key="publish"),
    Queue("video", default_exchange, routing_key="video"),
    Queue("script", default_exchange, routing_key="script"),
    Queue("analytics", default_exchange, routing_key="analytics"),
    Queue("hotspot", default_exchange, routing_key="hotspot"),
    Queue("priority", priority_exchange, routing_key="priority"),
)

# 任务路由
celery_app.conf.task_routes = {
    "app.tasks.publish.*": {"queue": "publish"},
    "app.tasks.video.*": {"queue": "video"},
    "app.tasks.script.*": {"queue": "script"},
    "app.tasks.analytics.*": {"queue": "analytics"},
    "app.tasks.hotspot.*": {"queue": "hotspot"},
}

# ============================================
# 定时任务（Beat）
# ============================================
celery_app.conf.beat_schedule = {
    # 热点抓取 - B 站每 5 分钟
    "hotspot-crawl-bilibili": {
        "task": "app.tasks.hotspot.crawl_platform",
        "schedule": settings.HOTSPOT_CRAWL_INTERVAL_BILIBILI,
        "args": ("bilibili",),
        "options": {"queue": "hotspot"},
    },
    # 热点抓取 - 微博每 10 分钟
    "hotspot-crawl-weibo": {
        "task": "app.tasks.hotspot.crawl_platform",
        "schedule": settings.HOTSPOT_CRAWL_INTERVAL_WEIBO,
        "args": ("weibo",),
        "options": {"queue": "hotspot"},
    },
    # 数据采集 - 每小时
    "analytics-fetch-all": {
        "task": "app.tasks.analytics.fetch_all_accounts",
        "schedule": crontab(minute=0),  # 每小时整点
        "options": {"queue": "analytics"},
    },
    # 清理过期 token - 每天 03:00
    "cleanup-expired-tokens": {
        "task": "app.tasks.publish.cleanup_expired_tokens",
        "schedule": crontab(hour=3, minute=0),
        "options": {"queue": "default"},
    },
}


@celery_app.task(bind=True, name="celery.debug.ping")
def debug_ping(self) -> dict:
    """健康检查任务。"""
    logger.info("Celery ping received", task_id=self.request.id)
    return {"ok": True, "task_id": self.request.id}
