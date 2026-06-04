# 灵播 LingBo — Frontend

AI 内容运营智能体的前端工程。MVP 阶段只做 **B 站智能发布助手**。

## 技术栈

- **Next.js 14** (App Router)
- **TypeScript** (strict)
- **Ant Design 5** + **@ant-design/pro-components**
- **Tailwind CSS**（自定义样式 / 设计系统）
- **Zustand**（状态管理）
- **Axios**（HTTP 客户端，拦截器自动加 Token）
- **Day.js**（日期处理）
- **Recharts**（数据图表）

## 快速开始

```bash
# 1. 安装依赖
npm install

# 2. 复制环境变量
cp .env.example .env.local
# 编辑 .env.local，至少设置 NEXT_PUBLIC_API_BASE

# 3. 启动开发服务器
npm run dev
# 默认监听 http://localhost:3000

# 4. 类型检查 / 构建
npm run type-check
npm run build
npm start
```

## 目录结构

```
src/
├── app/                 # Next.js App Router 路由
│   ├── (auth)/          # 路由组：登录、注册（无侧边栏布局）
│   └── (dashboard)/     # 路由组：主工作台（带侧边栏 + 顶部）
├── components/
│   ├── layout/          # 布局组件（Sidebar / Header / Breadcrumb）
│   ├── publish/         # 智能发布专用组件（核心）
│   └── common/          # 通用组件
├── lib/                 # API 客户端 / 工具方法
├── stores/              # Zustand 状态
├── types/               # TypeScript 类型
└── styles/              # 全局样式 / 主题
```

## 设计规范

| 用途 | 颜色 |
| --- | --- |
| 主色（深） | `#1E40AF` |
| 主色（亮） | `#3B82F6` |
| 强调（CTA） | `#F97316` |
| 背景 | `#F9FAFB` |
| 卡片 | `#FFFFFF` |
| 文字（主） | `#111827` |
| 文字（次） | `#6B7280` |
| 边框 | `#E5E7EB` |

- 圆角：按钮 `6px` / 卡片 `8px`
- 字体：`PingFang SC`、`system-ui`

## 核心路由

| 路径 | 说明 |
| --- | --- |
| `/login` | 登录 |
| `/register` | 注册 |
| `/dashboard` | 工作台 |
| `/hotspot` | 热点雷达（简化版） |
| `/script` | AI 脚本工厂（简化版） |
| `/video` | 视频生成（简化版） |
| `/accounts` | 账号管理 |
| `/publish` | **智能发布助手**（核心） |
| `/analytics` | 数据看板 |
| `/settings` | 设置 |
| `/billing` | 计费 |

## API 对接

- 基础地址：`process.env.NEXT_PUBLIC_API_BASE`（默认 `http://localhost:8000/api/v1`）
- Token 存 `localStorage.lingbo_token`，axios 拦截器自动加 `Authorization: Bearer <token>`
- 401 响应自动跳 `/login`
- WebSocket 地址：`NEXT_PUBLIC_WS_BASE`，用于发布状态实时推送

## 已知约束

- 这是 MVP 脚手架，部分页面（hotspot / script / video / analytics）是占位版
- 关键功能：登录、发布页（含视频上传、平台选择、确认发布）有可工作代码
- 平台账号体系 MVP 仅 B 站，其余 P2 阶段接入
