"""Alembic 环境配置（支持 async + autogenerate）。"""
from __future__ import annotations

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

# 1. 加载应用配置
from app.config import settings  # noqa: E402
from app.database import Base  # noqa: E402
from app.models import (  # noqa: E402, F401
    account,
    publish,
    script,
    user,
    video,
)

# Alembic Config
config = context.config

# 把应用 DATABASE_SYNC_URL 注入到 alembic.ini
config.set_main_option("sqlalchemy.url", settings.DATABASE_SYNC_URL)

# 2. 配置 logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# 3. metadata（autogenerate 用）
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """离线模式（生成 SQL 脚本，不连接 DB）。"""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    """在线模式（连接 DB 跑迁移）。"""
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section) or {},
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
        future=True,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
