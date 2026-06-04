# 灵播 MVP - 技术架构（MVP 阶段）

> 本文档是 MVP 阶段的**简化版**架构。完整版（含 Phase 2-3 演进）见 [ARCHITECTURE-FULL.md](./ARCHITECTURE-FULL.md)（Phase 2 编写）。

---

## 🏛️ 整体架构图

```
┌──────────────────────────────────────────────────────────────────┐
│                          用户层                                   │
│  Web 浏览器 (Next.js SPA)  │  移动浏览器  │  未来: 小程序/APP    │
└────────────────┬─────────────────────────────────────────────────┘
                 │ HTTPS
                 ▼
┌──────────────────────────────────────────────────────────────────┐
│                       CDN + WAF (阿里云)                          │
│              静态资源 + DDoS 防护 + HTTPS 证书                    │
└────────────────┬─────────────────────────────────────────────────┘
                 │
                 ▼
┌──────────────────────────────────────────────────────────────────┐
│                     Nginx 反向代理                                 │
│              /api/* → backend:8000                                │
│              /*    → frontend:3000                                │
└────────────────┬─────────────────────────────────────────────────┘
                 │
       ┌─────────┴─────────┐
       ▼                   ▼
┌──────────────┐    ┌──────────────────────────────────┐
│   Frontend   │    │           Backend (FastAPI)       │
│  Next.js 14  │    │                                  │
│  TypeScript  │    │  ┌────────────┐ ┌────────────┐  │
│  Tailwind    │    │  │   API 层   │ │  业务服务  │  │
│  shadcn/ui   │    │  │ /api/v1/*  │ │  Services  │  │
│              │    │  └────────────┘ └────────────┘  │
│              │    │           │                       │
│              │    │           ▼                       │
│              │    │  ┌────────────────────────────┐ │
│              │    │  │     Celery 任务队列        │ │
│              │    │  │  (异步: 视频生成、上传)   │ │
│              │    │  └────────────────────────────┘ │
└──────────────┘    └──────────┬───────────────────────┘
                              │
        ┌─────────────┬───────┼─────────┬──────────────┐
        ▼             ▼       ▼         ▼              ▼
   ┌────────┐   ┌────────┐ ┌──────┐ ┌──────┐   ┌──────────┐
   │Postgres│   │ Redis  │ │ OSS  │ │ Sentry│   │第三方 API│
   │  16    │   │   7    │ │存储  │ │ 错误 │   │  集成层  │
   └────────┘   └────────┘ └──────┘ └──────┘   └──────────┘
                                                       │
                                            ┌──────────┼──────────┐
                                            ▼          ▼          ▼
                                          可灵AI   DeepSeek   B 站
```

---

## 🎯 设计原则

1. **简单优先** — MVP 阶段不引入不必要的复杂度
2. **快速迭代** — 优先单体，必要时再拆
3. **可观测** — 日志、指标、链路追踪
4. **安全合规** — 数据加密、密钥管理、审计日志
5. **成本可控** — 月度成本 < ¥10,000（Phase 1）

---

## 📦 模块划分

### 后端（FastAPI）

```
backend/app/
├── api/                    # HTTP 路由层
│   ├── v1/
│   │   ├── auth.py         # 登录注册
│   │   ├── users.py        # 用户管理
│   │   ├── projects.py     # 项目 CRUD
│   │   ├── scripts.py      # AI 脚本
│   │   ├── videos.py       # 视频生成
│   │   ├── publications.py # 发布
│   │   └── analytics.py    # 数据
│   └── deps.py             # 依赖注入
│
├── core/                   # 核心配置
│   ├── config.py           # Settings
│   ├── security.py         # JWT、密码
│   ├── logging.py          # 日志
│   └── exceptions.py       # 异常类
│
├── models/                 # SQLAlchemy ORM
│   ├── user.py
│   ├── project.py
│   ├── video.py
│   └── publication.py
│
├── schemas/                # Pydantic Schema
│   ├── user.py
│   ├── project.py
│   └── ...
│
├── services/               # 业务逻辑层
│   ├── user_service.py
│   ├── script_service.py
│   ├── video_service.py
│   ├── publication_service.py
│   └── billing_service.py
│
├── tasks/                  # Celery 任务
│   ├── video_tasks.py      # 视频生成
│   ├── tts_tasks.py        # 配音
│   ├── upload_tasks.py     # B 站上传
│   └── analytics_tasks.py  # 数据拉取
│
├── integrations/           # 第三方集成
│   ├── kling/              # 可灵 AI
│   ├── deepseek/           # DeepSeek
│   ├── bilibili/           # B 站
│   ├── aliyun_oss/         # OSS
│   ├── aliyun_tts/         # TTS
│   └── aliyun_sms/         # 短信
│
├── utils/                  # 工具
│   ├── ffmpeg.py           # 视频处理
│   ├── encryption.py       # 加密
│   └── validators.py
│
└── main.py                 # FastAPI 入口
```

### 前端（Next.js）

```
frontend/
├── app/                    # App Router
│   ├── (marketing)/        # 营销页（公开）
│   │   ├── page.tsx        # 首页
│   │   └── pricing/
│   ├── (auth)/             # 认证页
│   │   ├── login/
│   │   └── register/
│   ├── (dashboard)/        # Dashboard（需登录）
│   │   ├── layout.tsx
│   │   ├── projects/
│   │   ├── videos/
│   │   ├── publications/
│   │   ├── analytics/
│   │   └── settings/
│   ├── api/                # BFF（API 路由）
│   └── layout.tsx
│
├── components/             # 组件
│   ├── ui/                 # shadcn/ui 基础组件
│   ├── forms/
│   ├── layouts/
│   └── features/
│       ├── project/
│       ├── video/
│       └── publication/
│
├── lib/                    # 工具
│   ├── api.ts              # API 客户端
│   ├── auth.ts             # 认证
│   └── utils.ts
│
├── hooks/                  # 自定义 Hook
├── stores/                 # Zustand 状态
└── types/                  # TypeScript 类型
```

---

## 🔌 数据流

### 1. AI 视频生成流程

```
用户提交选题 (Web)
   │
   ▼
POST /api/v1/projects
   │
   ▼
创建 Project (status=draft)
   │
   ▼
POST /api/v1/scripts/generate
   │
   ▼
LLM Service → DeepSeek API
   │
   ▼
返回脚本 → 保存到 DB
   │
   ▼
用户点击"生成视频"
   │
   ▼
Celery 任务链:
   1. 拆解分镜
   2. 生成配音 (TTS)
   3. 生成视频 (可灵 AI) × N
   4. 下载视频到 OSS
   5. FFmpeg 合成
   6. 烧录字幕
   │
   ▼
更新 Project (status=ready)
   │
   ▼
SSE 推送进度到前端
```

### 2. B 站发布流程

```
用户点击"发布到 B 站"
   │
   ▼
检查 OAuth Token (有效?)
   │
   ├─ 无效 → 触发授权流程
   │
   ▼
Celery 任务:
   1. 下载视频到本地临时目录
   2. B 站分片上传 (进度回调)
   3. 提交投稿 (标题/描述/标签)
   4. 设置封面
   5. 提交发布
   │
   ▼
保存 Publication (status=published, bvid=xxx)
   │
   ▼
Webhook 接收 B 站回调 → 更新状态
```

---

## 🗄️ 数据库设计（核心表）

> 详细 ER 图见 [docs/db-schema.md](./db-schema.md)（Sprint 1 完善）

### users
```sql
id BIGINT PK
email VARCHAR(255) UNIQUE
phone VARCHAR(20) UNIQUE
password_hash VARCHAR(255)
display_name VARCHAR(100)
avatar_url VARCHAR(500)
status SMALLINT  -- 0=active, 1=disabled
created_at, updated_at TIMESTAMPTZ
```

### user_oauth_accounts
```sql
id BIGINT PK
user_id BIGINT FK
platform VARCHAR(20)  -- bilibili / wechat
platform_user_id VARCHAR(100)
access_token_encrypted BYTEA  -- AES-256 加密
refresh_token_encrypted BYTEA
expires_at TIMESTAMPTZ
raw_profile JSONB
```

### projects
```sql
id BIGINT PK
user_id BIGINT FK
title VARCHAR(200)
topic TEXT  -- 选题
style VARCHAR(50)  -- 风格
status VARCHAR(20)  -- draft/generating/ready/failed
created_at, updated_at TIMESTAMPTZ
```

### scripts
```sql
id BIGINT PK
project_id BIGINT FK
outline JSONB
content TEXT  -- 完整脚本
scenes JSONB  -- 分镜
tokens_used INT
created_at TIMESTAMPTZ
```

### videos
```sql
id BIGINT PK
project_id BIGINT FK
oss_key VARCHAR(500)  -- OSS 路径
duration_sec INT
status VARCHAR(20)
error_message TEXT
generated_at TIMESTAMPTZ
```

### publications
```sql
id BIGINT PK
project_id BIGINT FK
user_id BIGINT FK
platform VARCHAR(20)  -- bilibili
platform_video_id VARCHAR(100)  -- bvid
title VARCHAR(200)
description TEXT
tags JSONB
status VARCHAR(20)  -- pending/uploading/published/failed
published_at TIMESTAMPTZ
```

---

## 🔐 安全设计

### 认证 & 授权
- **密码**：bcrypt（cost=12）
- **Token**：JWT（access 2h + refresh 30d）
- **Refresh Token Rotation**：每次刷新换新
- **OAuth State 参数**：防 CSRF

### 数据加密
- **传输**：TLS 1.2+ 全站 HTTPS
- **存储**：
  - 第三方 Token：DB 字段级加密（AES-256，密钥从 KMS 取）
  - 密码：bcrypt（不可逆）
  - OSS：服务端加密（SSE-KMS）

### 密钥管理
- **生产环境**：阿里云 KMS
- **开发环境**：.env 文件（**禁止进 Git**）
- **CI/CD**：GitHub Secrets

### 限流
- 全局：100 req/min/IP
- 登录：5 次失败/15min
- 视频生成：10 次/小时/用户

### 审计日志
- 所有敏感操作写 `audit_logs` 表
- 保留 180 天

---

## 📈 可观测性

### 日志
- **结构化**：JSON 格式
- **字段**：timestamp, level, request_id, user_id, message, extra
- **存储**：本地 + 阿里云 SLS（7 天热 + 30 天冷）

### 指标（Prometheus）
- API 响应时间（P50/P95/P99）
- 错误率（4xx/5xx）
- Celery 任务状态（pending/active/failed）
- 第三方 API 调用次数 / 失败率

### 链路追踪
- OpenTelemetry
- FastAPI → Celery → 第三方 全链路 request_id 串联

### 告警
- 飞书机器人
- 告警规则见 [MONITORING.md](./MONITORING.md)

---

## 🌐 部署架构

### MVP 阶段：单 ECS 单机部署
```
┌─────────────────────────────┐
│     阿里云 ECS (4C8G)        │
│  ┌─────────┐  ┌──────────┐ │
│  │ Docker  │  │  Docker  │ │
│  │ Backend │  │ Frontend │ │
│  └─────────┘  └──────────┘ │
│  ┌─────────┐  ┌──────────┐ │
│  │Postgres │  │  Redis   │ │
│  └─────────┘  └──────────┘ │
└─────────────────────────────┘
```

### Phase 2 演进（参考）
- ECS 拆 3 台（Web / API / Worker）
- RDS 托管
- Redis 托管
- OSS 跨区域复制
- K8s（用户量 > 10k 时）

---

## 🛠️ 技术决策摘要

| 决策 | 选择 | 文档 |
|---|---|---|
| 后端框架 | FastAPI | [decisions/001-tech-stack.md](./decisions/001-tech-stack.md) |
| 前端框架 | Next.js 14 | [decisions/001-tech-stack.md](./decisions/001-tech-stack.md) |
| 数据库 | PostgreSQL | [decisions/001-tech-stack.md](./decisions/001-tech-stack.md) |
| AI 视频模型 | 可灵 AI | [decisions/003-ai-video-model.md](./decisions/003-ai-video-model.md) |
| B 站集成 | 官方 OAuth 2.0 | [decisions/002-bilibili-oauth.md](./decisions/002-bilibili-oauth.md) |

---

## 📚 延伸阅读

- [SPRINT-PLAN.md](./SPRINT-PLAN.md) — 实施计划
- [API-INTEGRATION.md](./API-INTEGRATION.md) — 第三方对接细节
- [DEPLOYMENT.md](./DEPLOYMENT.md) — 部署运维
- [MONITORING.md](./MONITORING.md) — 监控告警

---

**最后更新**：2026-06-04
**架构 Owner**：@tech-lead
