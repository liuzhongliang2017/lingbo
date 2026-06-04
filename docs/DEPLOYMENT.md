# 部署运维手册

> 灵播 MVP 的部署、运维、灾备手册。

---

## 📋 环境清单

| 环境 | 域名 | 用途 | 部署方式 |
|---|---|---|---|
| **local** | localhost | 个人开发 | docker compose |
| **staging** | staging.lingbo.run | 内部测试 | CI/CD 自动 |
| **production** | lingbo.run | 正式用户 | 手动 + 监控告警 |

---

## 🏗️ 基础设施

### 阿里云资源（生产）

| 资源 | 规格 | 数量 | 用途 |
|---|---|---|---|
| ECS | 4C8G（ecs.c6.xlarge）| 1 | 应用 + DB + Redis（初期） |
| OSS | 标准存储 | 1 Bucket | 视频、音频、封面 |
| CDN | - | 1 | 静态资源加速 |
| 域名 | lingbo.run | 1 | 主域名 |
| 备案号 | - | 1 | ICP |

### 资源预估
- 初期：1 台 ECS 跑所有
- Phase 2：拆 3 台（Web / API / Worker）
- Phase 3：K8s

---

## 🔐 首次部署

### 1. 准备 ECS

```bash
# 1. 阿里云控制台创建 ECS
#    镜像: Ubuntu 22.04
#    规格: 4C8G
#    带宽: 5M（按流量）
#    安全组: 开放 22, 80, 443

# 2. SSH 登录
ssh root@<ecs-ip>

# 3. 创建用户
adduser lingbo
usermod -aG sudo lingbo
su - lingbo
```

### 2. 安装基础软件

```bash
# Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# Docker Compose
sudo apt install docker-compose-plugin

# 工具
sudo apt install -y git curl wget nginx certbot python3-certbot-nginx
```

### 3. 拉取代码

```bash
sudo mkdir -p /opt/lingbo
sudo chown lingbo:lingbo /opt/lingbo
cd /opt/lingbo
git clone https://github.com/lingbo/lingbo.git .
```

### 4. 配置环境变量

```bash
# 创建 .env.prod（**不进 Git**）
cat > /opt/lingbo/.env.prod <<EOF
# 数据库
DATABASE_URL=postgresql+asyncpg://lingbo:***@postgres:5432/lingbo
REDIS_URL=redis://redis:6379/0

# 安全
SECRET_KEY=***（随机 32 位）
JWT_SECRET=***

# 第三方
KLING_ACCESS_KEY=***
KLING_SECRET_KEY=***
DEEPSEEK_API_KEY=***
BILIBILI_APP_KEY=***
BILIBILI_APP_SECRET=***
ALIYUN_ACCESS_KEY_ID=***
ALIYUN_ACCESS_KEY_SECRET=***
ALIYUN_OSS_BUCKET=lingbo-prod
ALIYUN_OSS_ENDPOINT=oss-cn-hangzhou.aliyuncs.com
SMS_SIGN_NAME=灵播科技
SMS_TEMPLATE_CODE=SMS_***

# 环境
ENV=production
DEBUG=false
EOF
chmod 600 /opt/lingbo/.env.prod
```

### 5. 启动服务

```bash
cd /opt/lingbo/infra
docker compose --env-file ../.env.prod -f docker-compose.prod.yml up -d
```

### 6. 数据库迁移

```bash
docker compose exec backend alembic upgrade head
```

### 7. 配置 Nginx + HTTPS

```bash
# /etc/nginx/sites-available/lingbo
server {
    listen 80;
    server_name lingbo.run www.lingbo.run;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name lingbo.run www.lingbo.run;

    ssl_certificate /etc/letsencrypt/live/lingbo.run/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/lingbo.run/privkey.pem;

    # 静态资源 CDN
    location /static/ {
        alias /opt/lingbo/frontend/.next/static/;
        expires 1y;
    }

    # API
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # 前端
    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # 上传大小（视频）
    client_max_body_size 500M;
}
```

```bash
sudo ln -s /etc/nginx/sites-available/lingbo /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx

# 申请证书
sudo certbot --nginx -d lingbo.run -d www.lingbo.run
```

### 8. 验证

```bash
# 健康检查
curl https://lingbo.run/api/v1/health

# 前端
curl -I https://lingbo.run
```

---

## 🚀 持续部署

### CI/CD 流程

```
PR 合并到 develop
   ↓
GitHub Actions: build + test
   ↓
构建 Docker 镜像 → 推送到阿里云 ACR
   ↓
SSH 到 staging ECS
   ↓
docker compose pull
docker compose up -d
   ↓
Health check
   ↓
Slack/飞书通知
```

### GitHub Actions 配置

`.github/workflows/deploy-staging.yml`：
```yaml
name: Deploy Staging

on:
  push:
    branches: [develop]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.11' }
      - run: |
          cd backend
          pip install -r requirements.txt -r requirements-dev.txt
          ruff check .
          pytest --cov=app
      - uses: actions/setup-node@v4
        with: { node-version: '18' }
      - run: |
          cd frontend
          pnpm install
          pnpm lint
          pnpm test
          pnpm build

  deploy:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: appleboy/ssh-action@v1
        with:
          host: ${{ secrets.STAGING_HOST }}
          username: lingbo
          key: ${{ secrets.STAGING_SSH_KEY }}
          script: |
            cd /opt/lingbo
            git pull origin develop
            cd infra
            docker compose --env-file ../.env.prod -f docker-compose.prod.yml up -d --build
            docker compose exec -T backend alembic upgrade head
            sleep 10
            curl -f http://localhost:8000/api/v1/health || exit 1
```

---

## 💾 数据备份

### 数据库备份

**定时任务**（每天凌晨 3 点）：
```bash
# /opt/lingbo/scripts/backup-db.sh
#!/bin/bash
BACKUP_DIR=/opt/lingbo/backups/db
mkdir -p $BACKUP_DIR
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
docker compose exec -T postgres pg_dump -U lingbo lingbo | gzip > $BACKUP_DIR/db_$TIMESTAMP.sql.gz

# 保留最近 7 天
find $BACKUP_DIR -name "*.sql.gz" -mtime +7 -delete

# 上传到 OSS（异地备份）
ossutil cp $BACKUP_DIR/db_$TIMESTAMP.sql.gz oss://lingbo-backups/db/
```

**Cron**：
```bash
0 3 * * * /opt/lingbo/scripts/backup-db.sh >> /var/log/lingbo-backup.log 2>&1
```

### 恢复

```bash
# 从本地恢复
gunzip -c db_20260101_030000.sql.gz | docker compose exec -T postgres psql -U lingbo lingbo

# 从 OSS 恢复
ossutil cp oss://lingbo-backups/db/db_20260101_030000.sql.gz /tmp/
gunzip -c /tmp/db_20260101_030000.sql.gz | docker compose exec -T postgres psql -U lingbo lingbo
```

### OSS 备份
- 重要文件：`videos/`、`audios/`
- OSS 自带跨可用区冗余
- 关键文件额外同步到 `lingbo-backups` bucket

---

## 🔄 升级流程

### 应用升级（零停机）

```bash
# 1. 拉新代码
cd /opt/lingbo
git pull origin main

# 2. 构建新镜像
cd infra
docker compose --env-file ../.env.prod -f docker-compose.prod.yml build

# 3. 滚动重启（先 worker，再 backend，再 frontend）
docker compose --env-file ../.env.prod -f docker-compose.prod.yml up -d --no-deps celery_worker
sleep 30  # 等待任务完成
docker compose --env-file ../.env.prod -f docker-compose.prod.yml up -d --no-deps backend
sleep 10
docker compose --env-file ../.env.prod -f docker-compose.prod.yml up -d --no-deps frontend

# 4. 验证
curl https://lingbo.run/api/v1/health
```

### 数据库迁移

```bash
# 1. 查看待执行迁移
docker compose exec backend alembic current
docker compose exec backend alembic history

# 2. 执行迁移
docker compose exec backend alembic upgrade head

# 3. 回滚（如需要）
docker compose exec backend alembic downgrade -1
```

⚠️ **大表迁移**：
- 先在 staging 验证
- 备份后再执行
- 凌晨低峰期操作

---

## 🚨 事故响应

### 严重程度

| 级别 | 影响 | 响应时间 | 例子 |
|---|---|---|---|
| **P0** | 全站不可用 | 立即 | DB 挂了 |
| **P1** | 核心功能不可用 | 1h | 视频无法生成 |
| **P2** | 部分功能不可用 | 4h | B 站上传失败 |
| **P3** | 体验问题 | 24h | 页面加载慢 |

### 应急 Runbook

#### P0: 全站不可用
```bash
# 1. 确认问题
curl -I https://lingbo.run
docker compose ps

# 2. 看日志
docker compose logs --tail=200 backend

# 3. 常见原因
# - 磁盘满: df -h
# - 内存爆: free -h
# - DB 连接数耗尽
# - 配置错误
```

#### P1: 视频生成失败
```bash
# 1. 看 Celery
docker compose exec celery_worker celery -A app.tasks inspect active

# 2. 看队列堆积
docker compose exec redis redis-cli LLEN celery

# 3. 重启 worker
docker compose restart celery_worker
```

#### 数据库挂了
```bash
# 1. 重启
docker compose restart postgres
sleep 30

# 2. 不行就恢复备份
gunzip -c /opt/lingbo/backups/db/latest.sql.gz | docker compose exec -T postgres psql -U lingbo lingbo
```

---

## 📜 运维清单

### 每日
- [ ] 看监控 dashboard（Grafana）
- [ ] 看错误日志（Sentry）
- [ ] 确认备份成功

### 每周
- [ ] 检查磁盘空间
- [ ] 检查安全更新
- [ ] 清理 OSS 临时文件

### 每月
- [ ] 续费检查（域名、ECS）
- [ ] 容量规划
- [ ] 成本 review

---

## 🔑 关键链接

- 阿里云控制台：https://ecs.console.aliyun.com
- ACR 镜像仓库：https://cr.console.aliyun.com
- Grafana：（内网）http://monitor.lingbo.run:3000
- Sentry：https://sentry.io/organizations/lingbo
- 备份 OSS：oss://lingbo-backups/

---

**最后更新**：2026-06-04
**Ops Owner**：@ops
