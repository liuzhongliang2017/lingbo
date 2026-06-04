# 灵播 MVP 后端

> AI 内容运营智能体（B 端 SaaS）MVP 后端 — B 站智能发布助手
>
> Python 3.11+ · FastAPI 0.110+ · SQLAlchemy 2.0 (async) · Celery · Redis · PostgreSQL

## 目录

- [技术栈](#技术栈)
- [项目结构](#项目结构)
- [快速开始](#快速开始)
- [数据库迁移](#数据库迁移)
- [启动服务](#启动服务)
- [API 文档](#api-文档)
- [测试](#测试)
- [部署](#部署)
- [安全说明](#安全说明)

## 技术栈

| 类别 | 选型 |
|------|------|
| Web 框架 | FastAPI 0.110+ |
| 数据验证 | Pydantic v2 |
| 数据库 | PostgreSQL 16 + SQLAlchemy 2.0 (async) + asyncpg |
| 迁移 | Alembic |
| 缓存/队列 | Redis 5 |
| 异步任务 | Celery 5 |
| 安全 | JWT (python-jose) + bcrypt (passlib) + AES-256-GCM (cryptography) |
| HTTP 客户端 | httpx |
| 日志 | loguru |
| 测试 | pytest + pytest-asyncio |

## 项目结构

```
backend/
├── app/
│   ├── main.py                  # FastAPI 入口
│   ├── config.py                # pydantic-settings 配置
│   ├── database.py              # 异步 SQLAlchemy 引擎
│   ├── redis_client.py          # Redis 客户端
│   ├── celery_app.py            # Celery 配置
│   ├── dependencies.py          # FastAPI 依赖注入
│   ├── api/
│   │   ├── deps.py              # 公共依赖
│   │   └── v1/
│   │       ├── auth.py          # 登录/注册/Token
│   │       ├── users.py
│   │       ├── accounts.py      # 平台账号管理（含 B 站 OAuth）
│   │       ├── publish.py       # ⭐ 发布任务
│   │       ├── scripts.py       # AI 脚本生成
│   │       ├── videos.py        # AI 视频生成
│   │       ├── hotspot.py       # 热点雷达
│   │       ├── analytics.py     # 数据看板
│   │       └── billing.py
│   ├── models/                  # SQLAlchemy 模型
│   ├── schemas/                 # Pydantic schemas
│   ├── services/
│   │   ├── auth_service.py
│   │   ├── publish_service.py
│   │   ├── hotspot_service.py
│   │   ├── bilibili/            # B 站集成
│   │   │   ├── oauth.py         # OAuth 2.0
│   │   │   ├── client.py        # B 站 API 客户端
│   │   │   ├── uploader.py      # 视频上传
│   │   │   └── analytics.py
│   │   └── ai/                  # AI 模型
│   │       ├── kling.py
│   │       ├── jimeng.py
│   │       ├── deepseek.py
│   │       └── prompt.py
│   ├── tasks/                   # Celery 任务
│   │   ├── publish.py
│   │   ├── video.py
│   │   ├── script.py
│   │   └── analytics.py
│   ├── core/                    # 核心工具
│   │   ├── security.py          # 密码 + JWT
│   │   ├── encryption.py        # AES-256
│   │   ├── exceptions.py
│   │   └── logging.py
│   └── utils/
│       ├── time.py
│       └── validators.py
├── alembic/
│   ├── env.py
│   └── versions/                # 迁移文件
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_publish.py
│   └── test_bilibili.py
├── pyproject.toml               # Poetry
├── requirements.txt             # pip
├── alembic.ini
├── Dockerfile
└── .env.example
```

## 快速开始

### 1. 环境准备

```bash
# Python 3.11+
python --version

# PostgreSQL 16+ (本地或 Docker)
# Redis 5+ (本地或 Docker)
```

### 2. 安装依赖

```bash
# 方式一：pip
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 方式二：Poetry
poetry install
poetry shell
```

### 3. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env 填入实际配置
```

### 4. 启动 PostgreSQL & Redis

```bash
# Docker 一键启动
docker run -d --name lingbo-postgres -p 5432:5432 \
    -e POSTGRES_USER=lingbo -e POSTGRES_PASSWORD=lingbo \
    -e POSTGRES_DB=lingbo postgres:16

docker run -d --name lingbo-redis -p 6379:6379 redis:7-alpine
```

### 5. 数据库迁移

```bash
# 创建初始迁移
alembic revision --autogenerate -m "initial schema"

# 升级
alembic upgrade head
```

### 6. 启动服务

```bash
# API 服务（开发模式）
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Celery Worker
celery -A app.celery_app:celery_app worker --loglevel=INFO

# Celery Beat（定时任务）
celery -A app.celery_app:celery_app beat --loglevel=INFO
```

## API 文档

启动后访问：

- Swagger UI: <http://localhost:8000/docs>
- ReDoc: <http://localhost:8000/redoc>
- OpenAPI JSON: <http://localhost:8000/openapi.json>
- 健康检查: <http://localhost:8000/health>

## 测试

```bash
# 全部测试
pytest

# 带覆盖率
pytest --cov=app --cov-report=html

# 单个测试文件
pytest tests/test_auth.py -v
```

## 部署

### Docker

```bash
# 构建
docker build -t lingbo-backend:latest .

# 运行 API
docker run -d --name lingbo-api -p 8000:8000 \
    --env-file .env \
    lingbo-backend:latest

# 运行 Celery Worker
docker run -d --name lingbo-celery \
    --env-file .env \
    lingbo-backend:latest celery \
    -A app.celery_app:celery_app worker --loglevel=INFO
```

## 安全说明

- **密码**：bcrypt（passlib）
- **Token**：JWT（HS256）
- **账号 access_token**：AES-256-GCM 加密（密钥由环境变量 `ENCRYPTION_KEY` 提供，生产环境建议接 KMS）
- **SQL 注入防护**：全程使用 SQLAlchemy 参数化查询
- **生产环境必须**：
  - 启用 HTTPS
  - 强随机 `SECRET_KEY`（`openssl rand -hex 32`）
  - 强随机 `ENCRYPTION_KEY`（`python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`）
  - 数据库连接使用 SSL
  - 日志脱敏（不要打印 token、access_key）

## 业务流程要点

### B 站 OAuth 2.0 流程

```
1. 前端 → GET /api/v1/accounts/bilibili/login
        → 后端生成 state，重定向到 B 站授权页
2. 用户在 B 站同意授权
3. B 站 → GET /api/v1/accounts/bilibili/callback?code=xxx&state=xxx
        → 后端用 code 换 access_token
        → 用 access_token 拉取用户信息
        → 加密存储到 accounts 表
4. 完成
```

### 发布任务「三步确认」

```
1. 用户创建任务（content + 目标账号 + 排期）
2. 后端调度 → 准备内容（生成脚本/视频/封面）
3. **最后一步返回 status='awaiting_confirm'**
4. 用户在前端点击「确认发布」
5. 后端才真正调 B 站 API 上传
```

这是灵播的合规护城河：**技术可以全自动，但最后一步必须人工确认**。

## License

Proprietary — 灵播团队
