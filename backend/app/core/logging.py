"""统一日志（loguru）。"""
from __future__ import annotations

import logging
import os
import sys

from loguru import logger

# 拦截标准库 logging（uvicorn / sqlalchemy / celery 都会用）
class _InterceptHandler(logging.Handler):
    """将标准库 logging 路由到 loguru。"""

    def emit(self, record: logging.LogRecord) -> None:  # type: ignore[override]
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        frame, depth = logging.currentframe(), 2
        while frame.f_back and frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back
            depth += 1

        logger.opt(depth=depth, exception=record.exc_info).log(
            level, record.getMessage()
        )


def configure_logging(
    *,
    level: str = "INFO",
    log_path: str = "./logs",
    rotation: str = "100 MB",
    retention: str = "30 days",
) -> None:
    """配置全局日志。

    Args:
        level: 日志级别（DEBUG/INFO/WARNING/ERROR）
        log_path: 日志目录
        rotation: 切分大小
        retention: 保留时间
    """
    # 1. 移除默认 handler
    logger.remove()

    # 2. 控制台输出（彩色）
    logger.add(
        sys.stdout,
        level=level,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
            "<level>{message}</level>"
        ),
        backtrace=True,
        diagnose=settings_debug(),
        enqueue=True,  # 异步安全（多进程）
    )

    # 3. 文件输出（全量 + 错误）
    try:
        os.makedirs(log_path, exist_ok=True)
        logger.add(
            os.path.join(log_path, "lingbo-{time:YYYY-MM-DD}.log"),
            level=level,
            format=(
                "{time:YYYY-MM-DD HH:mm:ss.SSS} | "
                "{level: <8} | "
                "{name}:{function}:{line} - "
                "{message}"
            ),
            rotation=rotation,
            retention=retention,
            encoding="utf-8",
            enqueue=True,
            backtrace=True,
            diagnose=settings_debug(),
        )
        # 错误日志单独存
        logger.add(
            os.path.join(log_path, "lingbo-error-{time:YYYY-MM-DD}.log"),
            level="ERROR",
            format=(
                "{time:YYYY-MM-DD HH:mm:ss.SSS} | "
                "{level: <8} | "
                "{name}:{function}:{line} - "
                "{message}"
            ),
            rotation=rotation,
            retention=retention,
            encoding="utf-8",
            enqueue=True,
            backtrace=True,
            diagnose=settings_debug(),
        )
    except Exception:
        # 文件日志失败也不影响 stdout
        pass

    # 4. 拦截标准库 logging
    logging.root.handlers = [_InterceptHandler()]
    logging.root.setLevel(level)

    for noisy in ("uvicorn", "uvicorn.error", "uvicorn.access", "sqlalchemy.engine", "celery"):
        l = logging.getLogger(noisy)
        l.handlers = [_InterceptHandler()]
        l.propagate = False

    logger.info(f"日志初始化完成 level={level}")


def settings_debug() -> bool:
    """从环境读取 DEBUG（避免循环导入 config）。"""
    from app.config import settings

    return settings.APP_DEBUG


__all__ = ["logger", "configure_logging"]
