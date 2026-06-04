# 灵播 (Lingbo) MVP

> AI 驱动的视频内容自动化生产与多平台分发平台

[![Status](https://img.shields.io/badge/status-MVP%20Phase%201-blue)]() [![License](https://img.shields.io/badge/license-Proprietary-red)]() [![Python](https://img.shields.io/badge/python-3.11+-green)]() [![Next.js](https://img.shields.io/badge/next.js-14-black)]()

---

## 🎯 项目简介

**灵播 (Lingbo)** 是一个 AI 驱动的视频内容自动化生产与多平台分发 SaaS 平台。用户输入一段文案或一个选题，平台自动完成脚本生成、配音、AI 视频生成、剪辑、字幕，并一键分发到 B 站、抖音、小红书等主流平台。

**目标用户**：
- 自媒体创作者 / MCN 机构
- 中小企业内容营销团队
- 知识付费讲师
- 电商直播运营

**核心价值**：把"一周才能产出的视频"压缩到"一杯咖啡的时间"。

---

## 🚦 当前阶段

**MVP Phase 1**（预计 8 周交付）

- ✅ 需求梳理 & 技术选型（已完成）
- 🔄 账号开通 & 基础设施建设（进行中）
- ⏳ Sprint 1-5 迭代开发
- ⏳ 内部灰度发布
- ⏳ 首批种子用户公测

> 详细进度见 [SPRINT-PLAN.md](./SPRINT-PLAN.md)

---

## 🛠️ 技术栈一览

| 层级 | 技术 | 说明 |
|---|---|---|
| **前端** | Next.js 14 + TypeScript | App Router、Tailwind CSS、shadcn/ui |
| **后端** | FastAPI (Python 3.11+) | 异步、高性能、自动 OpenAPI 文档 |
| **数据库** | PostgreSQL 16 | 主库 + 业务数据 |
| **缓存** | Redis 7 | 会话、限流、热点数据 |
| **对象存储** | 阿里云 OSS / MinIO | 视频、音频、图片 |
| **任务队列** | Celery + Redis | 异步任务（视频生成、转码） |
| **AI 视频** | 可灵 AI (Kling) | 文生视频、图生视频 |
| **AI 语言** | DeepSeek | 脚本生成、文案润色 |
| **TTS** | 火山引擎 / 阿里云语音 | 配音合成 |
| **B 站** | B 站开放平台 OAuth 2.0 | 视频投稿、用户信息 |
| **部署** | Docker + 阿里云 ECS | 容器化部署 |
| **监控** | Sentry + Prometheus + Grafana | 错误追踪 + 指标监控 |
| **CI/CD** | GitHub Actions | 自动化测试与部署 |

---

## 📁 目录结构

```
lingbo/
├── docs/                          # 📚 项目文档（你在这里）
│   ├── README.md                  # 项目总览（本文件）
│   ├── ACCOUNT-SETUP.md           # ⭐ 账号开通清单（用户必读）
│   ├── SPRINT-PLAN.md             # Sprint 计划
│   ├── ARCHITECTURE.md            # MVP 架构
│   ├── ONBOARDING.md              # 开发者上手
│   ├── CONTRIBUTING.md            # 贡献指南
│   ├── API-INTEGRATION.md         # 第三方 API 集成
│   ├── DEPLOYMENT.md              # 部署运维
│   ├── MONITORING.md              # 监控告警
│   ├── FAQ.md                     # 常见问题
│   └── decisions/                 # 重要技术决策
│
├── backend/                       # 🐍 FastAPI 后端
│   ├── app/
│   │   ├── api/                   # API 路由
│   │   ├── core/                  # 核心配置
│   │   ├── models/                # ORM 模型
│   │   ├── schemas/               # Pydantic Schema
│   │   ├── services/              # 业务逻辑
│   │   ├── tasks/                 # Celery 任务
│   │   └── utils/                 # 工具函数
│   ├── tests/
│   ├── alembic/                   # 数据库迁移
│   ├── pyproject.toml
│   └── Dockerfile
│
├── frontend/                      # ⚛️ Next.js 前端
│   ├── app/                       # App Router 页面
│   ├── components/                # 组件
│   ├── lib/                       # 工具
│   ├── hooks/                     # 自定义 Hook
│   ├── public/
│   ├── package.json
│   └── Dockerfile
│
├── infra/                         # 🏗️ 基础设施
│   ├── docker-compose.yml
│   ├── nginx/
│   ├── scripts/                   # 运维脚本
│   └── terraform/                 # （Phase 2）
│
├── .github/                       # 🔄 CI/CD
│   └── workflows/
│
└── README.md                      # 仓库根 README（指向 docs/）
```

---

## ⚡ 快速开始（5 分钟本地启动）

> 完整步骤见 [ONBOARDING.md](./ONBOARDING.md)

### 前置要求
- Node.js 18+
- Python 3.11+
- Docker & Docker Compose
- Git

### 启动步骤

```bash
# 1. 克隆仓库
git clone https://github.com/lingbo/lingbo.git
cd lingbo

# 2. 启动基础设施（数据库、Redis、MinIO）
cd infra
docker compose up -d postgres redis minio
cd ..

# 3. 启动后端
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env       # 填入本地配置
alembic upgrade head
uvicorn app.main:app --reload
# ✅ 后端运行在 http://localhost:8000

# 4. 启动前端（新终端）
cd frontend
pnpm install
cp .env.example .env.local
pnpm dev
# ✅ 前端运行在 http://localhost:3000
```

### 验证
- 打开 http://localhost:3000 应看到登录页
- API 文档：http://localhost:8000/docs
- MinIO 控制台：http://localhost:9001（minio / minio123）

---

## ✨ 核心功能（MVP Phase 1）

### 1. 账号系统
- 邮箱 + 密码注册登录
- 手机号验证码登录（可选）
- 第三方 OAuth（B 站、微信）

### 2. AI 脚本生成
- 选题 → 脚本大纲 → 完整脚本
- 多风格（口播、剧情、知识科普）
- 一键润色、改写

### 3. AI 视频生成
- 文本 → 视频（基于可灵 AI）
- 图片 → 视频
- 多镜头自动拼接
- AI 配音（火山引擎 TTS）
- 自动字幕

### 4. 一键分发
- B 站（OAuth 授权后自动投稿）
- 抖音 / 小红书（Phase 2）
- 定时发布
- 数据回收（播放、点赞、评论）

### 5. 团队工作台
- 多人协作
- 素材库（视频、音频、模板）
- 评论与审批流

---

## 🗺️ 路线图

### ✅ Phase 0 — 基础准备（Week 0）
- 需求文档、技术选型、ADR
- 账号开通（域名、备案、第三方服务）
- 仓库脚手架

### 🔄 Phase 1 — MVP（Week 1-8）
- Sprint 1: 基础架构 + 账号系统
- Sprint 2: AI 脚本 + 视频生成 MVP
- Sprint 3: B 站 OAuth + 自动投稿
- Sprint 4: 数据工作台 + 基础监控
- Sprint 5: 内测优化 + 文档完善

### ⏳ Phase 2 — 公测（Week 9-16）
- 多平台分发（抖音、小红书、视频号）
- 高级剪辑模板
- 数字人 / 虚拟主播
- 付费订阅

### ⏳ Phase 3 — 商业化（Week 17+）
- SaaS 多租户
- 计费系统
- 开放 API & 开发者生态
- 海外版

---

## 👥 团队

| 角色 | 姓名 | 职责 |
|---|---|---|
| 产品负责人 | @pm | 需求优先级、PRD |
| 技术负责人 | @tech-lead | 架构、Code Review |
| 后端工程师 | @backend-1, @backend-2 | API、数据库、任务 |
| 前端工程师 | @frontend-1, @frontend-2 | Web、控制台 |
| AI 工程师 | @ai-engineer | 模型对接、提示工程 |
| 运维 / SRE | @ops | 部署、监控、备案 |
| 设计 | @designer | UI/UX、品牌 |

**联系方式**：
- 项目群：飞书「灵播 MVP」
- 邮件：dev@lingbo.run
- 站会：每天 10:00（线上）

---

## 📜 许可证

Copyright (c) 2026 Lingbo. All rights reserved.

本仓库为**专有软件**（Proprietary），未授权禁止复制、修改、分发。

---

## 🙏 致谢

- [FastAPI](https://fastapi.tiangolo.com/) — 高性能 Python Web 框架
- [Next.js](https://nextjs.org/) — React 全栈框架
- [可灵 AI](https://klingai.kuaishou.com/) — 视频生成模型
- [DeepSeek](https://platform.deepseek.com/) — 大语言模型
- [B 站开放平台](https://openhome.bilibili.com/) — 视频分发
- 所有贡献者

---

## 📚 文档导航

| 我想看… | 文档 |
|---|---|
| 项目是什么 | [README.md](./README.md) ← 你在这里 |
| 我要注册一堆账号 | [ACCOUNT-SETUP.md](./ACCOUNT-SETUP.md) ⭐ |
| 整体怎么搭 | [ARCHITECTURE.md](./ARCHITECTURE.md) |
| 这周做什么 | [SPRINT-PLAN.md](./SPRINT-PLAN.md) |
| 新人入职 | [ONBOARDING.md](./ONBOARDING.md) |
| 怎么贡献代码 | [CONTRIBUTING.md](./CONTRIBUTING.md) |
| 第三方 API 怎么接 | [API-INTEGRATION.md](./API-INTEGRATION.md) |
| 怎么部署上线 | [DEPLOYMENT.md](./DEPLOYMENT.md) |
| 线上出问题了 | [MONITORING.md](./MONITORING.md) |
| 卡住了怎么办 | [FAQ.md](./FAQ.md) |
| 为什么这么选 | [decisions/](./decisions/) |

---

**最后更新**：2026-06-04
**维护者**：@tech-lead
