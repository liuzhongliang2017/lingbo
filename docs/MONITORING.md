# 监控告警说明

> 灵播 MVP 的可观测性体系：Metrics + Logs + Traces + Alerts。

---

## 🎯 监控目标

| 维度 | 指标 | 工具 |
|---|---|---|
| **可用性** | 错误率、可用时间 | Prometheus + Grafana |
| **性能** | 响应时间、吞吐量 | Prometheus + Grafana |
| **业务** | 注册、付费、视频生成数 | 自建 BI + Grafana |
| **错误** | 异常堆栈 | Sentry |
| **追踪** | 链路追踪 | OpenTelemetry + Jaeger |
| **日志** | 结构化日志 | Docker logs + SLS |

---

## 📊 核心指标

### 应用层（Prometheus）

```python
# FastAPI 自动暴露 /metrics
# 关键指标：

# 1. API 响应时间
http_request_duration_seconds{path, method, status}

# 2. 请求总数
http_requests_total{path, method, status}

# 3. 错误率
rate(http_requests_total{status=~"5.."}[5m])

# 4. 活跃请求
http_requests_in_progress
```

### 业务层（自埋点）

```python
# 用户注册
business_user_signups_total{source}

# 视频生成
business_videos_generated_total{status, model}
business_video_generation_duration_seconds{model}

# 任务队列
celery_tasks_total{state}  # success/failed/retried
celery_tasks_in_progress
celery_queue_length{queue_name}

# 第三方 API
third_party_calls_total{service, endpoint, status}
third_party_call_duration_seconds{service, endpoint}
third_party_cost_yuan_total{service}  # 累计成本
```

### 基础设施

```yaml
# Node Exporter
node_cpu_usage_percent
node_memory_usage_percent
node_disk_usage_percent
node_network_bytes_total

# PostgreSQL
pg_connection_count
pg_database_size_bytes
pg_slow_queries_total

# Redis
redis_memory_used_bytes
redis_connected_clients
redis_key_count
```

---

## 📈 Grafana Dashboard

### 主面板（生产环境）

**Panel 1: API 概览**
- 请求 QPS（按 endpoint）
- 错误率（4xx / 5xx）
- P50/P95/P99 响应时间

**Panel 2: 任务队列**
- 各队列长度
- Worker 状态
- 任务失败率

**Panel 3: 第三方 API**
- 可灵 AI 调用量 + 成本
- DeepSeek 调用量 + 成本
- B 站 API 调用量
- 错误率

**Panel 4: 基础设施**
- CPU / 内存 / 磁盘
- 数据库连接数
- Redis 内存

**Panel 5: 业务**
- 今日注册数
- 今日视频生成数
- 今日发布数
- 累计用户数

---

## 🚨 告警规则

### 飞书机器人告警

| 规则 | 阈值 | 持续时间 | 级别 | 通知 |
|---|---|---|---|---|
| API 错误率 | > 5% | 5min | P1 | @tech-lead |
| API P95 响应时间 | > 3s | 10min | P2 | @oncall |
| 任务队列堆积 | > 100 | 5min | P1 | @oncall |
| 任务失败率 | > 20% | 15min | P1 | @oncall |
| 数据库连接数 | > 80 | 5min | P2 | @ops |
| 磁盘使用率 | > 80% | - | P2 | @ops |
| 内存使用率 | > 85% | 5min | P2 | @ops |
| B 站 API 错误率 | > 10% | 5min | P2 | @backend-lead |
| 可灵 API 错误率 | > 5% | 5min | P1 | @ai-engineer |
| 服务不可用 | 健康检查失败 | 1min | P0 | 全员 |
| 备份失败 | - | - | P2 | @ops |
| 成本超预算 | 日费用 > ¥500 | - | P2 | @pm + @tech-lead |

### 告警配置（Alertmanager）

```yaml
# /opt/lingbo/infra/prometheus/alertmanager.yml
route:
  receiver: 'feishu-default'
  group_by: ['alertname', 'service']
  group_wait: 30s
  group_interval: 5m
  repeat_interval: 4h
  routes:
    - match:
        severity: P0
      receiver: 'feishu-p0'
      repeat_interval: 5m
    - match:
        severity: P1
      receiver: 'feishu-p1'

receivers:
  - name: 'feishu-p0'
    webhook_configs:
      - url: 'https://open.feishu.cn/open-apis/bot/v2/hook/xxx'
        send_resolved: true
```

---

## 📝 日志规范

### 结构化日志

```python
import structlog

logger = structlog.get_logger()

# ✅ 好
logger.info(
    "video_generated",
    user_id=123,
    project_id=456,
    duration_sec=120,
    cost_yuan=0.5,
    kling_task_id="abc",
)

# ❌ 避免
logger.info(f"Video generated for user 123 in project 456")
```

### 关键字段

每个日志都包含：
- `timestamp`
- `level`
- `service` (backend / celery_worker / frontend)
- `request_id`
- `user_id`（如果适用）
- `event`（事件名）
- `extra`（业务字段）

### 日志查询（阿里云 SLS）

```sql
* | SELECT count(*) as cnt WHERE event = "video_generated" GROUP BY status
```

---

## 🔍 链路追踪

### OpenTelemetry 集成

```python
from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

tracer = trace.get_tracer(__name__)

# 自动埋点
FastAPIInstrumentor.instrument_app(app)

# 手动埋点
with tracer.start_as_current_span("call_kling_api"):
    result = await kling_client.text_to_video(...)
```

### 关键 Span

- `http_request` — API 请求
- `db_query` — 数据库查询
- `redis_op` — Redis 操作
- `celery_task` — 异步任务
- `kling_api` — 可灵调用
- `deepseek_api` — DeepSeek 调用
- `bilibili_api` — B 站调用
- `ffmpeg_process` — 视频处理

### Jaeger UI

`http://monitor.lingbo.run:16686`

按 request_id 搜索，可看到完整调用链。

---

## 🐛 错误追踪（Sentry）

### 集成

```python
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.celery import CeleryIntegration

sentry_sdk.init(
    dsn=os.getenv("SENTRY_DSN"),
    integrations=[
        FastApiIntegration(),
        CeleryIntegration(),
    ],
    environment=os.getenv("ENV", "development"),
    traces_sample_rate=0.1,  # 10% 采样
    profiles_sample_rate=0.1,
)
```

### 关键配置

- **环境**：`production` / `staging` / `development`
- **Release**：用 Git commit SHA
- **采样**：生产 10%，staging 100%
- **过滤**：忽略 4xx（除 401/403）

### 告警

Sentry 内置告警：
- 新 Issue
- 高频 Issue
- Release Regression

通知到飞书 #alerts 频道。

---

## 📅 SLO / SLA

### 当前 SLO（目标）

| 指标 | SLO |
|---|---|
| API 可用性 | 99.5% |
| 视频生成成功率 | 95% |
| B 站发布成功率 | 90% |
| API P95 响应时间 | < 1s |
| 错误预算（每月） | 4 小时 |

### 错误预算追踪

```promql
# 月度错误预算剩余
1 - (
  sum(rate(http_requests_total{status=~"5.."}[30d]))
  / sum(rate(http_requests_total[30d]))
) / 0.005
```

---

## 🔧 故障排查 Checklist

### 用户反馈"视频生成失败"
- [ ] 看 Celery worker 状态
- [ ] 看失败任务日志
- [ ] 看可灵 API 是否正常
- [ ] 看用户 prompt 是否违规

### 用户反馈"页面很慢"
- [ ] 看 API P95 响应时间
- [ ] 看 DB 慢查询
- [ ] 看 Redis 命中率
- [ ] 看 CDN 缓存命中率

### 全站不可用
- [ ] 看健康检查
- [ ] 看 ECS 状态
- [ ] 看 DB 连接数
- [ ] 看最近部署

---

## 📚 工具链接

| 工具 | 链接 |
|---|---|
| Grafana | http://monitor.lingbo.run:3000 |
| Prometheus | http://monitor.lingbo.run:9090 |
| Alertmanager | http://monitor.lingbo.run:9093 |
| Jaeger | http://monitor.lingbo.run:16686 |
| Sentry | https://sentry.io/organizations/lingbo |
| SLS（日志） | https://sls.console.aliyun.com |

---

**最后更新**：2026-06-04
**Monitoring Owner**：@ops + @tech-lead
