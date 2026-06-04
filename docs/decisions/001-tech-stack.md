# ADR 001: 技术栈选型

> **状态**：✅ 已接受
> **日期**：2026-06-01
> **决策者**：@tech-lead, @pm
> **影响范围**：整个 MVP 阶段

---

## 📋 背景

灵播 MVP 是一个 Web SaaS 应用，需要在 8 周内交付。需要选择前后端框架、数据库、基础设施。

### 核心需求
- 高性能：支持视频生成等长耗时异步任务
- 高并发：发布到 B 站等可能瞬时高并发
- 快速迭代：MVP 阶段需求变化快
- 团队熟悉：核心团队背景
  - 后端：Python 为主
  - 前端：React 经验
  - AI：Python（LangChain 等生态）
- 成本控制：月成本 < ¥10,000

---

## 🔍 选项对比

### 后端框架

| 方案 | 优点 | 缺点 | 评分 |
|---|---|---|---|
| **FastAPI (Python)** | 异步性能好、自动 OpenAPI、类型友好、LangChain 生态 | 部署略复杂 | ⭐⭐⭐⭐⭐ |
| Django + DRF | 生态成熟、Admin 自带 | 同步为主、async 支持弱 | ⭐⭐⭐ |
| Node.js (NestJS) | TS 类型、前后端语言统一 | AI 生态弱 | ⭐⭐⭐ |
| Go (Gin) | 性能最佳 | 团队不熟、AI 生态弱 | ⭐⭐ |

**决策**：**FastAPI**
- 团队主力 Python，AI 集成友好
- 自动 OpenAPI 文档（前端可生成 SDK）
- 异步原生支持（视频生成等长任务）

### 前端框架

| 方案 | 优点 | 缺点 | 评分 |
|---|---|---|---|
| **Next.js 14 (App Router)** | SSR/SSG、SEO 好、生态丰富 | 学习曲线 | ⭐⭐⭐⭐⭐ |
| Vite + React | 启动快、灵活 | SSR 配置麻烦 | ⭐⭐⭐⭐ |
| Nuxt (Vue) | Vue 友好 | 团队 React 为主 | ⭐⭐ |
| SvelteKit | 包小、性能好 | 生态小 | ⭐⭐⭐ |

**决策**：**Next.js 14 (App Router)**
- SEO 友好（公开页面）
- 内置路由、SSR、API Routes
- 团队 React 经验

### 数据库

| 方案 | 优点 | 缺点 | 评分 |
|---|---|---|---|
| **PostgreSQL 16** | JSONB、全文搜索、成熟 | - | ⭐⭐⭐⭐⭐ |
| MySQL 8 | 普及度高 | JSON 支持弱 | ⭐⭐⭐ |
| MongoDB | 文档模型 | 事务弱、不适合关系数据 | ⭐⭐ |
| SQLite | 轻量 | 不适合生产 | ⭐ |

**决策**：**PostgreSQL 16**
- JSONB 字段（脚本、分镜存储）
- 全文搜索（中文支持）
- 阿里云 RDS 支持好

### 缓存 / 队列

| 方案 | 用途 | 评分 |
|---|---|---|
| **Redis 7** | 缓存 + Celery Broker | ⭐⭐⭐⭐⭐ |

**决策**：**Redis 7**（一站式缓存 + 任务队列 broker）

### 对象存储

| 方案 | 优点 | 缺点 | 评分 |
|---|---|---|---|
| **阿里云 OSS** | 国内快、CDN 集成 | 国内为主 | ⭐⭐⭐⭐ |
| AWS S3 | 全球标准 | 国内慢 | ⭐⭐⭐ |
| MinIO（自建） | 私有、可控 | 运维成本 | ⭐⭐⭐ |

**决策**：**阿里云 OSS**
- 国内用户体验好
- CDN 集成方便
- 成本可控

### 任务队列

| 方案 | 优点 | 缺点 | 评分 |
|---|---|---|---|
| **Celery** | Python 生态成熟 | 配置复杂 | ⭐⭐⭐⭐ |
| RQ | 简单 | 功能弱 | ⭐⭐⭐ |
| Dramatiq | 现代、类型友好 | 生态小 | ⭐⭐⭐ |
| ARQ | async、FastAPI 友好 | 生态小 | ⭐⭐⭐ |

**决策**：**Celery**
- 成熟、生态丰富
- 监控工具完善（Flower）
- 团队熟悉

### 部署

| 方案 | 优点 | 缺点 | 评分 |
|---|---|---|---|
| **Docker + 阿里云 ECS** | 简单、便宜 | 单点 | ⭐⭐⭐⭐（MVP） |
| K8s (ACK) | 可扩展 | 运维复杂 | ⭐⭐⭐（Phase 2） |
| Serverless | 省心 | 冷启动、长任务不友好 | ⭐⭐ |

**决策**：**Docker + 阿里云 ECS（MVP）**
- 1 台 4C8G 跑所有
- 月成本 ¥500
- Phase 2 拆 3 台或上 K8s

---

## ✅ 决策汇总

| 层级 | 技术 |
|---|---|
| 前端 | **Next.js 14 + TypeScript + Tailwind + shadcn/ui** |
| 后端 | **FastAPI (Python 3.11) + SQLAlchemy 2.0 + Pydantic v2** |
| 数据库 | **PostgreSQL 16** |
| 缓存 | **Redis 7** |
| 对象存储 | **阿里云 OSS** |
| 任务队列 | **Celery + Redis** |
| 部署 | **Docker + 阿里云 ECS** |
| 监控 | **Prometheus + Grafana + Sentry** |
| CI/CD | **GitHub Actions** |

---

## 🌍 影响

### 正面
- 团队主力技术栈，学习成本低
- Python 生态对接 AI 友好
- 国内基础设施稳定
- 成本可控（< ¥10,000/月）

### 负面
- FastAPI 生态不如 Django 丰富（Admin 需自建）
- 单机部署存在单点故障
- Celery 配置较复杂

### 风险
- 如果视频生成并发 > 100，需要重新设计任务队列
- 如果用户量 > 10k，需要拆服务

---

## 🔄 替代方案

### 备选 1: Django + Next.js
- 适合：需要 Admin 后台、ORM 优先
- 不选原因：异步性能弱，AI 集成稍麻烦

### 备选 2: 全 TypeScript（Next.js + NestJS）
- 适合：全栈 TS
- 不选原因：AI 生态弱（Python 是主流）

### 备选 3: Serverless
- 适合：低频请求、突发流量
- 不选原因：长任务（视频生成）不友好

---

## 📚 延伸阅读

- [ARCHITECTURE.md](../ARCHITECTURE.md)
- [SPRINT-PLAN.md](../SPRINT-PLAN.md)
- [ONBOARDING.md](../ONBOARDING.md)

---

**最后更新**：2026-06-04
