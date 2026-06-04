# 灵播 MVP - 开发者上手指南

> 🎉 欢迎加入灵播！本文档帮你**第一天就跑起来**，**第一周就能提 PR**。

---

## ⏱️ 时间预估

| 步骤 | 估时 |
|---|---|
| 准备环境 | 1-2 小时 |
| 跑通本地开发 | 1 小时 |
| 读懂项目结构 | 2 小时 |
| 提交第一个 PR | 1-2 天 |

---

## 🛠️ 环境要求

### 必备
| 工具 | 版本 | 用途 | 安装 |
|---|---|---|---|
| **Git** | 2.30+ | 版本控制 | https://git-scm.com |
| **Python** | 3.11+ | 后端 | https://www.python.org |
| **Node.js** | 18+ | 前端 | https://nodejs.org |
| **pnpm** | 8+ | 前端包管理 | `npm i -g pnpm` |
| **Docker** | 24+ | 基础设施 | https://www.docker.com |
| **Docker Compose** | v2+ | 编排 | 跟随 Docker |
| **VSCode** | 最新 | IDE（推荐） | https://code.visualstudio.com |

### 推荐
- **Make**（macOS/Linux 自带，Windows 用 WSL）
- **TablePlus / pgAdmin**：数据库 GUI
- **RedisInsight**：Redis GUI
- **Postman / Insomnia**：API 调试

### VSCode 插件（推荐）
- Python
- Pylance
- ESLint + Prettier
- Tailwind CSS IntelliSense
- Docker
- GitLens
- Error Lens
- Thunder Client（轻量 API 调试）

---

## 🚀 本地启动（5 步走）

### Step 1: 克隆代码

```bash
git clone https://github.com/lingbo/lingbo.git
cd lingbo
```

### Step 2: 启动基础设施

```bash
cd infra
docker compose up -d
# 启动: postgres, redis, minio
docker compose ps  # 查看状态
```

**预期输出**：4 个容器状态 `healthy` 或 `running`

**本地连接信息**：
| 服务 | 地址 | 用户名 | 密码 |
|---|---|---|---|
| PostgreSQL | localhost:5432 | lingbo | lingbo_dev |
| Redis | localhost:6379 | - | - |
| MinIO | localhost:9000 (API) / 9001 (Console) | minio | minio123 |

### Step 3: 启动后端

```bash
cd backend

# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
pip install -r requirements-dev.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env，至少修改 SECRET_KEY 为随机字符串

# 数据库迁移
alembic upgrade head

# 启动
uvicorn app.main:app --reload
```

**验证**：
- 打开 http://localhost:8000/docs 看到 Swagger 文档
- 访问 http://localhost:8000/api/v1/health 返回 `{"status": "ok"}`

### Step 4: 启动前端

新开一个终端：

```bash
cd frontend

# 安装依赖
pnpm install

# 配置环境变量
cp .env.example .env.local

# 启动
pnpm dev
```

**验证**：
- 打开 http://localhost:3000 看到登录页

### Step 5: 端到端验证

1. 访问 http://localhost:3000/register 注册一个账号
2. 登录
3. 看到 Dashboard
4. 浏览器 Network 面板确认 `/api/v1/*` 请求 200

🎉 **完成！** 你已经成功跑起了灵播 MVP。

---

## 📁 项目结构导读

```
lingbo/
├── backend/                  # Python 后端
│   ├── app/
│   │   ├── api/v1/          # 路由（先看这里）
│   │   ├── services/        # 业务逻辑
│   │   ├── tasks/           # Celery 任务
│   │   ├── integrations/    # 第三方对接
│   │   └── models/          # 数据库模型
│   ├── tests/               # 测试
│   ├── alembic/             # 数据库迁移
│   └── pyproject.toml       # Python 依赖
│
├── frontend/                 # Next.js 前端
│   ├── app/                 # 页面（App Router）
│   ├── components/          # 组件
│   ├── lib/                 # 工具
│   └── package.json
│
├── infra/                    # 基础设施
│   ├── docker-compose.yml
│   └── scripts/
│
├── docs/                     # 📚 你正在看的文档
│
└── .github/                  # CI/CD
    └── workflows/
```

**建议阅读顺序**：
1. `backend/app/main.py` — 入口
2. `backend/app/api/v1/` — 路由
3. `backend/app/models/` — 数据模型
4. `frontend/app/` — 页面结构

---

## 📐 代码规范

### Python（后端）

**格式化 & Lint**：
```bash
# 格式化
ruff format .

# Lint
ruff check .

# 类型检查
mypy app/
```

**命名约定**：
- 文件/函数/变量：`snake_case`
- 类：`PascalCase`
- 常量：`UPPER_SNAKE_CASE`
- 私有：`_leading_underscore`

**导入顺序**（isort 自动）：
1. 标准库
2. 第三方
3. 本地（`from app.xxx`）

**类型注解**：
```python
# ✅ 好
async def get_user(user_id: int) -> User | None:
    ...

# ❌ 避免
async def get_user(user_id):
    ...
```

### TypeScript（前端）

**格式化 & Lint**：
```bash
pnpm lint
pnpm format
```

**命名约定**：
- 组件文件：`PascalCase.tsx`（`UserCard.tsx`）
- 工具文件：`camelCase.ts`（`formatDate.ts`）
- 类型/接口：`PascalCase`
- 变量/函数：`camelCase`
- 常量：`UPPER_SNAKE_CASE`

**组件结构**：
```tsx
// ✅ 函数组件 + 显式类型
interface UserCardProps {
  user: User;
  onClick?: () => void;
}

export function UserCard({ user, onClick }: UserCardProps) {
  return <div onClick={onClick}>{user.name}</div>;
}
```

### Git Commit

**格式**（Conventional Commits）：
```
<type>(<scope>): <subject>

<body>

<footer>
```

**Type**：
- `feat`：新功能
- `fix`：修复
- `docs`：文档
- `style`：格式（不改逻辑）
- `refactor`：重构
- `test`：测试
- `chore`：构建/工具

**示例**：
```
feat(auth): add email login

- Add login form
- Add JWT token storage
- Add auth guard

Closes #123
```

---

## 🔀 Git Workflow

### 分支策略
- `main` — 生产分支（受保护）
- `develop` — 主开发分支
- `feat/*` — 功能分支
- `fix/*` — 修复分支
- `chore/*` — 杂项

### 工作流
```bash
# 1. 拉最新 develop
git checkout develop
git pull origin develop

# 2. 创建功能分支
git checkout -b feat/user-profile

# 3. 开发 + 提交
git add .
git commit -m "feat(user): add profile page"

# 4. 推送
git push origin feat/user-profile

# 5. 在 GitHub 创建 PR → develop

# 6. CI 通过 + 至少 1 人 Review → 合并
```

### 合并策略
- **Squash Merge**（默认）：所有 commit 合并成 1 个
- 合并后删除功能分支

### 保护规则
- `main` 分支：必须 PR + 2 个 Review + CI 通过
- `develop` 分支：必须 PR + 1 个 Review + CI 通过

---

## 🧪 测试规范

### 后端（pytest）

```bash
# 跑所有测试
pytest

# 跑指定文件
pytest tests/test_auth.py

# 带覆盖率
pytest --cov=app --cov-report=html
```

**测试结构**（AAA 模式）：
```python
async def test_create_project():
    # Arrange
    user = await create_test_user()
    data = {"title": "Test"}

    # Act
    result = await project_service.create(user.id, data)

    # Assert
    assert result.title == "Test"
```

**测试类型**：
- 单元测试（service 层）— 覆盖率 ≥ 60%
- 集成测试（API 层）— 关键路径
- 不强制 100%，但新功能必须有测试

### 前端（Vitest + Testing Library）

```bash
pnpm test
pnpm test:ui  # 交互式
```

**组件测试**：
```tsx
import { render, screen } from '@testing-library/react';
import { UserCard } from './UserCard';

test('renders user name', () => {
  render(<UserCard user={{ name: 'Alice' }} />);
  expect(screen.getByText('Alice')).toBeInTheDocument();
});
```

---

## 🐛 调试技巧

### 后端

**断点调试（VSCode）**：
```json
// .vscode/launch.json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "FastAPI",
      "type": "python",
      "request": "launch",
      "module": "uvicorn",
      "args": ["app.main:app", "--reload"],
      "jinja": true
    }
  ]
}
```

**打印 SQL**：
```python
# 在 .env 开启
SQLALCHEMY_ECHO=true
```

**看 Celery 任务**：
```bash
# 启动 worker
celery -A app.tasks worker --loglevel=info

# 看队列
celery -A app.tasks inspect active
celery -A app.tasks inspect scheduled
```

### 前端

**React DevTools**：装插件
**Network 面板**：看 API 请求
**Console**：`console.log` + `debugger`

**TanStack Query Devtools**：
```tsx
<ReactQueryDevtools initialIsOpen={false} />
```

### 数据库

**连本地 PG**：
```bash
psql -h localhost -U lingbo -d lingbo_dev
# 密码: lingbo_dev
```

**看慢查询**：
```sql
SELECT * FROM pg_stat_statements
ORDER BY total_time DESC
LIMIT 20;
```

**Redis**：
```bash
redis-cli -h localhost
> KEYS *
> GET "key"
```

---

## 📚 学习资源

### 项目内
- [ARCHITECTURE.md](./ARCHITECTURE.md) — 架构
- [SPRINT-PLAN.md](./SPRINT-PLAN.md) — 计划
- [API-INTEGRATION.md](./API-INTEGRATION.md) — 第三方对接
- [FAQ.md](./FAQ.md) — 常见问题

### 外部
- [FastAPI 官方文档](https://fastapi.tiangolo.com/)
- [Next.js App Router](https://nextjs.org/docs/app)
- [SQLAlchemy 2.0 教程](https://docs.sqlalchemy.org/en/20/)
- [Celery 文档](https://docs.celeryq.dev/)
- [可灵 AI 文档](https://klingai.kuaishou.com/docs)
- [B 站开放平台](https://openhome.bilibili.com/doc)

---

## ❓ 卡住了怎么办？

| 场景 | 找谁 |
|---|---|
| 环境问题 | 飞书群 #dev-help |
| 代码不理解 | 找原作者 / @tech-lead |
| 设计决策 | [FAQ.md](./FAQ.md) 或 @tech-lead |
| 第三方 API 报错 | [API-INTEGRATION.md](./API-INTEGRATION.md) |
| 生产事故 | @ops + @tech-lead |

---

## ✅ 第一周 Checklist

- [ ] 本地环境跑通
- [ ] 阅读完 README + ARCHITECTURE
- [ ] 找一个 `good first issue` 标签的 Issue
- [ ] 提交第一个 PR
- [ ] 通过第一个 PR 合并
- [ ] 加入值班轮换

---

**最后更新**：2026-06-04
**Onboarding Owner**：@tech-lead
