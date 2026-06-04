# 灵播 MVP - Sprint 计划（Sprint 1-5）

> **总时长**：8 周（每个 Sprint 1.5-2 周）
> **团队规模**：6-8 人（2 后端 + 2 前端 + 1 AI + 1 全栈 + PM + Tech Lead）
> **方法论**：Scrum + 双周迭代

---

## 📅 时间轴总览

```
Week 1-2   ██████████ Sprint 1: 基础架构
Week 3-4   ██████████ Sprint 2: AI 核心
Week 5-6   ██████████ Sprint 3: B 站分发
Week 7     █████      Sprint 4: 数据 & 监控
Week 8     █████      Sprint 5: 内测 & 文档
```

| Sprint | 时间 | 主题 | 演示目标 |
|---|---|---|---|
| **Sprint 1** | Week 1-2 | 基础架构 + 账号系统 | 用户能注册登录，看到空白 Dashboard |
| **Sprint 2** | Week 3-4 | AI 脚本 + 视频生成 | 输入选题 → 生成完整视频 |
| **Sprint 3** | Week 5-6 | B 站 OAuth + 一键发布 | 生成视频 → 自动投稿到 B 站 |
| **Sprint 4** | Week 7 | 数据工作台 + 监控 | 看到发布数据和系统监控 |
| **Sprint 5** | Week 8 | 内测优化 + 文档 | 5 个种子用户可流畅使用 |

---

## Sprint 1: 基础架构（Week 1-2）

### 🎯 目标
搭好项目脚手架，跑通完整的"用户注册 → 登录 → 进入 Dashboard"链路。

### 📦 交付物
- 后端 FastAPI 工程（带 OpenAPI 文档）
- 前端 Next.js 工程（带登录页、Dashboard 框架）
- PostgreSQL + Redis + MinIO 本地可启动
- CI/CD 跑通（PR 自动跑测试）
- 部署到测试环境（staging.lingbo.run 或临时域名）

### 📋 任务清单

#### 后端
- [ ] FastAPI 项目初始化（owner: @backend-lead, 16h）
  - 目录结构、pyproject.toml、ruff/black/mypy 配置
  - 健康检查 `/api/v1/health`
  - 配置管理（pydantic-settings）
- [ ] 数据库设计与迁移（owner: @backend-lead, 8h）
  - users / sessions / api_keys 表
  - Alembic 初始化 + 第一个 migration
- [ ] 用户注册/登录（owner: @backend-1, 16h）
  - 邮箱 + 密码（bcrypt）
  - JWT 签发 + 刷新 token
  - 邮箱验证（可选，Phase 2）
- [ ] Redis 集成（owner: @backend-1, 4h）
  - Token 黑名单
  - 限流中间件（slowapi）
- [ ] 对象存储封装（owner: @backend-1, 8h）
  - 阿里云 OSS / MinIO 抽象层
  - 文件上传 presigned URL
- [ ] 错误处理与日志（owner: @backend-lead, 8h）
  - 统一异常类、Sentry 接入
  - 结构化日志（loguru）
- [ ] Dockerfile + docker-compose（owner: @ops, 8h）

#### 前端
- [ ] Next.js 14 项目初始化（owner: @frontend-lead, 12h）
  - App Router、TypeScript、Tailwind、shadcn/ui
- [ ] 设计系统（owner: @designer, 16h）
  - 颜色、字体、组件库
- [ ] 登录 / 注册页（owner: @frontend-1, 12h）
- [ ] Dashboard 框架（owner: @frontend-1, 8h）
  - 侧边栏、顶栏、用户菜单
- [ ] API 客户端封装（owner: @frontend-2, 8h）
  - TanStack Query + Axios
  - Token 刷新拦截器
- [ ] 状态管理（owner: @frontend-2, 4h）
  - Zustand（轻量）

#### DevOps
- [ ] GitHub Actions（owner: @tech-lead, 8h）
  - PR lint + test
  - 自动部署到 staging
- [ ] 部署到测试 ECS（owner: @ops, 12h）
  - Nginx + HTTPS
  - 域名解析（用临时域名）

### ✅ 验收标准
- [ ] 后端 `/docs` 可访问，看到所有 API
- [ ] 前端能注册账号、登录、看到 Dashboard
- [ ] 数据库迁移可重复执行
- [ ] 所有 PR 必须通过 CI
- [ ] 部署到测试环境，外网可访问

### ⚠️ 风险 & 依赖
- **依赖**：阿里云账号 + 备案（@boss）
- **风险**：B 站 OAuth 暂时跳过，先用邮箱登录
- **缓解**：用临时域名 `.lingbo.run` 二级域名

### ⏱️ 估时总计
- 后端：68h
- 前端：60h
- DevOps：20h
- **小计**：148h ≈ 2 人 × 2 周

---

## Sprint 2: AI 核心（Week 3-4）

### 🎯 目标
跑通核心 AI 链路：用户输入选题 → 生成脚本 → 生成视频。

### 📦 交付物
- 选题 → 脚本（DeepSeek）
- 脚本 → 配音（阿里云语音/TTS）
- 脚本 → 视频分镜（可灵 AI）
- 视频合成（FFmpeg，拼接 + 字幕）
- AI 任务异步执行 + 进度反馈

### 📋 任务清单

#### 后端
- [ ] LLM 抽象层（owner: @ai-engineer, 12h）
  - 适配 DeepSeek / 通义千问 / OpenAI
  - Prompt 模板管理
- [ ] 脚本生成 API（owner: @ai-engineer, 16h）
  - `POST /api/v1/scripts/generate`
  - 大纲 → 完整脚本 → 分镜
  - 流式响应（SSE）
- [ ] 任务队列（owner: @backend-1, 16h）
  - Celery + Redis
  - 任务状态机
  - 失败重试（指数退避）
- [ ] 视频生成集成（owner: @ai-engineer, 20h）
  - 可灵 AI SDK 封装
  - 异步轮询任务结果
  - 视频下载到 OSS
- [ ] TTS 集成（owner: @backend-1, 12h）
  - 阿里云语音 / 火山引擎
  - 字幕文件生成（SRT）
- [ ] FFmpeg 视频合成（owner: @backend-1, 16h）
  - 多镜头拼接
  - 字幕烧录
  - 背景音乐混音
- [ ] 项目 / 作品数据模型（owner: @backend-lead, 8h）
  - projects / videos / assets 表

#### 前端
- [ ] 创建项目页（owner: @frontend-1, 16h）
  - 多步骤表单（选题 → 风格 → 时长 → 生成）
- [ ] 实时进度展示（owner: @frontend-1, 12h）
  - SSE / WebSocket
  - 进度条 + 阶段状态
- [ ] 视频预览（owner: @frontend-2, 8h）
  - Video.js 播放器
  - 下载 / 分享
- [ ] 项目列表 + 详情（owner: @frontend-2, 12h）

#### AI 工程
- [ ] Prompt 工程（owner: @ai-engineer, 16h）
  - 脚本生成模板（口播/剧情/科普）
  - 评估指标
- [ ] 可灵 API 测试（owner: @ai-engineer, 8h）
  - 文本 → 视频、图生视频
  - 质量评估

### ✅ 验收标准
- [ ] 输入选题 "Python 入门教程" → 30 秒内生成脚本
- [ ] 脚本 → 3 分钟内生成完整视频（含配音字幕）
- [ ] 视频可在 Dashboard 预览和下载
- [ ] 失败任务有清晰错误提示
- [ ] 任务进度实时刷新

### ⚠️ 风险 & 依赖
- **依赖**：可灵 API Key（@tech-lead 申请）
- **依赖**：DeepSeek API Key（@tech-lead 申请）
- **风险**：可灵生成速度慢（单次 60-120 秒），并发受限
- **缓解**：任务队列削峰 + 提示用户"视频生成约 2-3 分钟"

### ⏱️ 估时总计
- 后端：100h
- 前端：48h
- AI：24h
- **小计**：172h ≈ 2.5 人 × 2 周

---

## Sprint 3: B 站分发（Week 5-6）

### 🎯 目标
跑通 "AI 生成视频 → 一键发布到 B 站" 完整链路。

### 📦 交付物
- B 站 OAuth 授权流程
- 视频上传到 B 站
- 视频元数据填写（标题、描述、标签、封面）
- 发布状态同步
- 发布历史记录

### 📋 任务清单

#### 后端
- [ ] B 站 OAuth 集成（owner: @backend-1, 16h）
  - 授权 URL 生成
  - 回调处理、token 存储（加密）
  - 刷新 token 机制
- [ ] 第三方账号绑定（owner: @backend-1, 8h）
  - user_oauth_accounts 表
  - 绑定 / 解绑 API
- [ ] B 站上传 SDK 封装（owner: @backend-2, 20h）
  - 分片上传（视频通常 > 100MB）
  - 断点续传
  - 上传进度回调
- [ ] B 站投稿 API（owner: @backend-2, 12h）
  - 视频元数据（标题、描述、tag、typeid）
  - 定时发布
  - 封面图上传
- [ ] 任务编排（owner: @backend-lead, 12h）
  - Celery 链式任务
  - 上传 → 投稿 → 同步状态
- [ ] 发布历史 & 状态（owner: @backend-2, 8h）
  - publications 表
  - Webhook 接收 B 站回调

#### 前端
- [ ] 第三方账号绑定页（owner: @frontend-1, 12h）
  - B 站、微信（占位）
  - 授权弹窗
- [ ] 发布配置页（owner: @frontend-1, 16h）
  - 标题、描述、标签编辑器
  - 封面选择
  - 定时发布
- [ ] 发布按钮 + 进度（owner: @frontend-2, 8h）
- [ ] 发布历史列表（owner: @frontend-2, 8h）
  - 状态（待发布/上传中/已发布/失败）
  - 失败原因展示

#### 运维 / 集成
- [ ] B 站 API 联调测试（owner: @tech-lead, 8h）
- [ ] 上传带宽监控（owner: @ops, 4h）

### ✅ 验收标准
- [ ] 用户能完成 B 站 OAuth 授权
- [ ] 生成的视频可一键发布到用户 B 站账号
- [ ] B 站 App 端能看到发布的视频
- [ ] 发布失败有明确错误提示（如：标题违规）
- [ ] 100MB 视频上传成功率 > 95%

### ⚠️ 风险 & 依赖
- **依赖**：B 站 App Key + 视频投稿权限（@boss 申请中）
- **风险**：B 站 API 偶发限流（429）
- **风险**：B 站审核拒绝（标题敏感词、版权）
- **缓解**：上传前做合规检查（敏感词过滤）

### ⏱️ 估时总计
- 后端：76h
- 前端：44h
- **小计**：120h ≈ 1.5 人 × 2 周

---

## Sprint 4: 数据工作台 + 监控（Week 7）

### 🎯 目标
让用户能看到发布数据，团队能监控系统状态。

### 📦 交付物
- 作品数据看板（播放、点赞、评论、收藏）
- 系统监控（API 响应时间、错误率、队列堆积）
- 告警（异常短信/邮件）

### 📋 任务清单

#### 后端
- [ ] B 站数据 API 拉取（owner: @backend-2, 12h）
  - 定时任务（每小时）
  - 增量更新
- [ ] 数据统计 API（owner: @backend-2, 8h）
  - 聚合查询
  - 趋势数据
- [ ] Prometheus metrics（owner: @backend-lead, 12h）
  - API 响应时间
  - 任务队列长度
  - 错误率
- [ ] 告警规则（owner: @ops, 8h）
  - API 错误率 > 5%
  - 队列堆积 > 100
  - 磁盘 > 80%

#### 前端
- [ ] 数据看板（owner: @frontend-1, 16h）
  - 总览卡片
  - 趋势图（Recharts）
  - 作品级数据
- [ ] 系统状态页（owner: @frontend-2, 4h）
  - 仅管理员可见

#### 运维
- [ ] Grafana dashboard（owner: @ops, 8h）
- [ ] 告警通道（owner: @ops, 4h）
  - 飞书机器人 / 邮件

### ✅ 验收标准
- [ ] 看板能展示每个视频的播放、点赞、评论
- [ ] Grafana 可访问，看到 API / 队列 / 错误指标
- [ ] 队列堆积超阈值时飞书告警

### ⏱️ 估时总计
- 后端：40h
- 前端：20h
- 运维：12h
- **小计**：72h ≈ 1 人 × 1.5 周

---

## Sprint 5: 内测 & 优化（Week 8）

### 🎯 目标
打磨体验，引入种子用户，输出正式文档。

### 📦 交付物
- 5 个种子用户内测报告
- 性能优化（首屏 < 2s，API P95 < 500ms）
- 用户文档（帮助中心）
- 反馈收集机制

### 📋 任务清单

#### 优化
- [ ] 前端性能优化（owner: @frontend-lead, 12h）
  - Lighthouse 评分 > 80
  - 图片懒加载、骨架屏
- [ ] 后端性能优化（owner: @backend-lead, 12h）
  - 慢 SQL 优化
  - Redis 缓存命中率 > 80%
- [ ] 错误处理完善（owner: @fullstack, 8h）
  - 友好错误页
  - 自动重试
- [ ] 安全加固（owner: @tech-lead, 8h）
  - Rate limit
  - CSRF
  - 密码强度

#### 内容
- [ ] 用户帮助中心（owner: @pm, 12h）
- [ ] FAQ（owner: @pm, 8h）
- [ ] 引导流程（owner: @designer + @frontend, 12h）
  - 首次使用引导
  - 关键功能 tooltip

#### 运营
- [ ] 种子用户招募（owner: @pm, 8h）
- [ ] 反馈收集（owner: @pm, 持续）
- [ ] 内测报告（owner: @pm, 8h）

#### 文档
- [ ] API 文档完善（owner: @backend-lead, 4h）
- [ ] 部署手册验证（owner: @ops, 8h）
- [ ] README / ONBOARDING 校对（owner: @tech-lead, 4h）

### ✅ 验收标准
- [ ] 5 个种子用户完成内测，反馈无 P0/P1 问题
- [ ] 首页加载 < 2 秒
- [ ] API P95 < 500ms
- [ ] 帮助中心可访问
- [ ] 部署手册可被新人按步骤执行

### ⏱️ 估时总计
- 优化：40h
- 内容：32h
- 运营：16h
- 文档：16h
- **小计**：104h ≈ 1.5 人 × 1 周

---

## 📊 Sprint 节奏

### 每周固定会议
| 时间 | 会议 | 时长 | 参与人 |
|---|---|---|---|
| 周一 10:00 | Sprint 计划 | 1h | 全员 |
| 周三 16:00 | 中期 Check-in | 30min | 核心成员 |
| 周五 17:00 | Sprint 评审 + 回顾 | 1.5h | 全员 |
| 每天 10:00 | 站会 | 15min | 全员 |

### 看板状态
```
Backlog → Ready → In Progress → In Review → QA → Done
```

### Definition of Done
- [ ] 代码通过 CI
- [ ] Code Review 至少 1 人 approve
- [ ] 单元测试覆盖率 ≥ 60%
- [ ] 已在 staging 验证
- [ ] 文档已更新

---

## 🎯 整体里程碑

| 里程碑 | 日期 | 标准 |
|---|---|---|
| **M1: 工程跑通** | Sprint 1 结束 | 部署上线，注册登录可用 |
| **M2: AI 跑通** | Sprint 2 结束 | 选题 → 视频全链路通 |
| **M3: 分发跑通** | Sprint 3 结束 | 视频能发到 B 站 |
| **M4: 可观测** | Sprint 4 结束 | 监控看板可用 |
| **M5: 内测就绪** | Sprint 5 结束 | 5 个种子用户可流畅使用 |

---

## ⚠️ 全局风险

| 风险 | 概率 | 影响 | 缓解 |
|---|---|---|---|
| B 站 API 变更 | 中 | 高 | 关注官方公告，留 buffer |
| 可灵 API 限流 | 中 | 中 | 提前申请 QPS 提升 |
| ICP 备案延迟 | 高 | 高 | 同时申请多个备案服务商 |
| 核心人员请假 | 中 | 中 | 知识共享、双人 review |
| 第三方服务宕机 | 低 | 高 | 多供应商备选 |

---

## 📞 升级机制

- **Sprint 内阻塞 > 4h**：飞书群 @tech-lead
- **跨 Sprint 影响**：Sprint 评审时讨论
- **项目级风险**：找 @pm 调整范围
- **紧急情况**：打电话

---

**最后更新**：2026-06-04
**Sprint Owner**：@pm + @tech-lead
**详细任务**：飞书项目 / Jira
