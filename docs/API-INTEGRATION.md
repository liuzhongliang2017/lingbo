# 第三方 API 集成指南

> 灵播依赖多个第三方服务。本文档说明每个集成的细节、限流策略、常见错误。

---

## 📋 总览

| 服务 | 用途 | 优先级 | 文档 |
|---|---|---|---|
| 可灵 AI (Kling) | 视频生成 | 核心 | [↓](#1-可灵-ai) |
| DeepSeek | 脚本 / 文案 | 核心 | [↓](#2-deepseek) |
| B 站开放平台 | 视频分发 | 核心 | [↓](#3-b-站开放平台) |
| 阿里云 OSS | 对象存储 | 核心 | [↓](#4-阿里云-oss) |
| 阿里云 TTS | 语音合成 | 核心 | [↓](#5-阿里云-tts) |
| 阿里云短信 | 验证码 | 可选 | [↓](#6-阿里云短信) |

---

## 1. 可灵 AI

### 凭证
- 环境变量：`KLING_ACCESS_KEY` / `KLING_SECRET_KEY`
- 申请入口：https://klingai.kuaishou.com
- 文档：https://klingai.kuaishou.com/docs

### 限流
- 默认：5 QPS
- 提升：提交工单，说明业务量

### 代码位置
`backend/app/integrations/kling/`

### 关键 API

#### 文生视频
```python
from app.integrations.kling import KlingClient

client = KlingClient()
task = await client.text_to_video(
    prompt="A cat playing piano",
    duration=5,  # 秒
    aspect_ratio="16:9",
    model="kling-v1",
)
# 返回 task_id，异步轮询
result = await client.get_task(task.task_id)
```

#### 图生视频
```python
task = await client.image_to_video(
    image_url="https://oss.lingbo.run/xxx.jpg",
    prompt="Camera slowly zooms in",
    duration=5,
)
```

#### 轮询
```python
async def wait_for_kling_task(task_id: str, timeout: int = 600):
    start = time.time()
    while time.time() - start < timeout:
        result = await client.get_task(task_id)
        if result.status in ("succeeded", "failed"):
            return result
        await asyncio.sleep(5)
    raise TimeoutError("Kling task timeout")
```

### 价格
- kling-v1: ¥0.5/秒
- kling-v1-5: ¥1/秒
- **注意**：失败的任务**不退款**

### 错误码
| Code | 含义 | 处理 |
|---|---|---|
| 401 | 凭证错误 | 检查 env |
| 429 | 限流 | 退避重试 |
| 500 | 内部错误 | 重试 1 次，仍失败 → 标记任务失败 |
| 1001 | 内容违规 | 提示用户修改 prompt |

### 成本控制
- 每个 Project 限制最大 10 次视频生成
- 单视频时长 ≤ 60 秒
- 日预算上限：可在 DB 配置

---

## 2. DeepSeek

### 凭证
- 环境变量：`DEEPSEEK_API_KEY`
- 入口：https://platform.deepseek.com

### 模型
- `deepseek-chat`（V3）：通用，价格低
- `deepseek-reasoner`（R1）：复杂推理，价格高 3 倍

### 代码位置
`backend/app/integrations/deepseek/`

### 关键 API

```python
from app.integrations.deepseek import DeepSeekClient

client = DeepSeekClient()
response = await client.chat(
    messages=[
        {"role": "system", "content": "你是一个专业的视频脚本作者..."},
        {"role": "user", "content": "写一个关于'Python 入门'的口播脚本"},
    ],
    model="deepseek-chat",
    temperature=0.7,
    max_tokens=2000,
    stream=True,  # 流式
)
```

### Prompt 模板

存放位置：`backend/app/prompts/`

- `script_outline.txt` — 大纲生成
- `script_full.txt` — 完整脚本
- `script_polish.txt` — 润色
- `script_split_scenes.txt` — 分镜拆解

### 流式响应（SSE）
```python
async def stream_script(project_id: int):
    async for chunk in client.chat_stream(messages):
        yield f"data: {chunk}\n\n"
```

### 错误处理
- 401：API Key 无效
- 429：限流（DeepSeek 较宽松）
- 402：余额不足
- 500：服务端错误（重试）

---

## 3. B 站开放平台

### 凭证
- 环境变量：`BILIBILI_APP_KEY` / `BILIBILI_APP_SECRET`
- 用户级：`user_oauth_accounts.access_token_encrypted`（DB 加密存储）
- 入口：https://openhome.bilibili.com

### OAuth 2.0 流程

```
用户点击"绑定 B 站"
   │
   ▼
后端生成授权 URL:
https://api.bilibili.com/x/web-interfaces/auth/sso
   ?client_id={APP_KEY}
   &redirect_uri={CALLBACK}
   &state={RANDOM}
   &scope=video,user
   │
   ▼
用户浏览器跳转 → 登录 → 授权
   │
   ▼
回调到 /auth/bilibili/callback?code=xxx&state=xxx
   │
   ▼
后端验证 state，调用:
POST https://api.bilibili.com/x/account-oauth2/token
   grant_type=authorization_code
   code=xxx
   client_id, client_secret
   │
   ▼
拿到 access_token + refresh_token
   │
   ▼
加密存 DB（用户 OAuth 表）
   │
   ▼
调用 get_user_info 拿 B 站 UID
```

### 视频上传（分片）

```python
from app.integrations.bilibili import BilibiliClient

client = BilibiliClient(access_token=token)

# 1. 预上传
upload_id = await client.pre_upload(
    name="video.mp4",
    size=file_size,
    chunk_size=4 * 1024 * 1024,  # 4MB
)

# 2. 分片上传
for i, chunk in enumerate(chunks):
    await client.upload_chunk(upload_id, i, chunk)

# 3. 合并
await client.merge_chunks(upload_id)

# 4. 提交投稿
result = await client.add_video(
    title="...",
    desc="...",
    tid=174,  # 分区
    tag=["AI", "教程"],
    cover=cover_url,
    videos=[{"filename": "video.mp4", "title": "..."}],
)
```

### Token 刷新
```python
async def refresh_if_needed(user_oauth):
    if user_oauth.expires_at < datetime.utcnow() + timedelta(days=3):
        new = await client.refresh_token(user_oauth.refresh_token)
        user_oauth.access_token_encrypted = encrypt(new.access_token)
        user_oauth.refresh_token_encrypted = encrypt(new.refresh_token)
        user_oauth.expires_at = new.expires_at
        await db.commit()
```

### 限流
- 上传：5 QPS
- 投稿：10 次/小时
- 数据查询：30 QPS

### 错误码
| Code | 含义 | 处理 |
|---|---|---|
| -101 | 未登录 | 重新授权 |
| -102 | Token 过期 | 刷新 |
| -352 | 风控验证 | 提示用户 |
| 21071 | 标题违规 | 提示用户修改 |
| 21077 | tag 违规 | 提示用户修改 |

---

## 4. 阿里云 OSS

### 凭证
- 环境变量：`ALIYUN_ACCESS_KEY_ID` / `ALIYUN_ACCESS_KEY_SECRET`
- Bucket：`OSS_BUCKET_NAME`（如 `lingbo-prod`）

### 代码位置
`backend/app/integrations/aliyun_oss/`

### 关键操作

#### 上传（服务端）
```python
from app.integrations.aliyun_oss import OSSClient

oss = OSSClient()
key = f"videos/{user_id}/{uuid()}.mp4"
url = await oss.upload_file(local_path, key)
```

#### Presigned URL（前端直传）
```python
url = oss.generate_presigned_upload_url(
    key=f"raw/{user_id}/{uuid()}.mp4",
    expires=3600,
    max_size=500 * 1024 * 1024,  # 500MB
)
# 前端拿到 URL 直接 PUT 到 OSS
```

#### 下载
```python
# 私有文件
signed_url = oss.generate_presigned_download_url(key, expires=3600)
# 公开文件
public_url = f"https://{bucket}.{endpoint}/{key}"
```

### Bucket 设计
```
lingbo-prod/
├── raw/              # 用户上传的原始素材
├── videos/           # 生成的视频
├── audios/           # 配音
├── covers/           # 封面
├── temp/             # 临时文件（30 天清理）
└── exports/          # 导出
```

### 生命周期规则
- `temp/`：30 天后自动删除
- `raw/`：1 年后归档到 IA

---

## 5. 阿里云 TTS

### 凭证
- 环境变量：`ALIYUN_ACCESS_KEY_ID` / `ALIYUN_ACCESS_KEY_SECRET`
- AppKey：`ALIYUN_TTS_APP_KEY`

### 代码位置
`backend/app/integrations/aliyun_tts/`

### 关键 API

```python
from app.integrations.aliyun_tts import TTSClient

tts = TTSClient()
audio_url = await tts.synthesize(
    text="大家好，今天我们来聊聊 Python。",
    voice="zhitian_zh",  # 知甜（女声，温柔）
    rate=0,  # 语速 -500~500
    pitch=0,
    volume=50,
    format="mp3",
    sample_rate=16000,
)
```

### 声音选择
| Voice | 性别 | 风格 | 适用 |
|---|---|---|---|
| `zhitian_zh` | 女 | 温柔 | 知识科普 |
| `zhibei_zh` | 男 | 沉稳 | 商业财经 |
| `xiaoyun` | 女 | 活泼 | 娱乐 |
| `xiaogang` | 男 | 激情 | 体育 |

### 价格
- ¥0.0001 / 字符
- 1000 字 ≈ ¥0.1
- 30 秒脚本 ≈ ¥0.03

### 字幕生成
```python
# 用阿里云长文本语音识别（同步）或 OpenAI Whisper
# 输出 SRT 格式
```

---

## 6. 阿里云短信

### 凭证
- 环境变量：同 OSS
- 签名：`SMS_SIGN_NAME`（如 `灵播科技`）
- 模板：`SMS_TEMPLATE_CODE`（如 `SMS_123456`）

### 用途
- 注册验证码
- 登录提醒
- 监控告警

### 关键 API

```python
from app.integrations.aliyun_sms import SMSClient

sms = SMSClient()
await sms.send(
    phone="13800138000",
    template_code="SMS_123456",
    template_params={"code": "123456"},
)
```

### 模板示例
```
您的验证码是${code}，5分钟内有效。打死也不能告诉别人哦！
```

### 限流
- 同一手机号：1 条/分钟，5 条/小时
- 全局：500 QPS

### 注意事项
- ❌ 模板审核不通过常见原因：含"测试"、未明确用途
- ✅ 提前准备 2-3 个备选模板

---

## 🔄 重试 & 降级策略

### 通用重试
```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    reraise=True,
)
async def call_third_party():
    ...
```

### 降级
- **可灵 AI 失败**：提示用户"AI 服务繁忙，请稍后重试"，任务保持 `pending`
- **DeepSeek 失败**：fallback 到本地模板
- **B 站上传失败**：保留视频，允许手动重试

---

## 📊 成本监控

### 月度预算（Phase 1）
| 服务 | 预算 | 监控 |
|---|---|---|
| 可灵 AI | ¥3,000 | Celery 任务统计 |
| DeepSeek | ¥500 | API 调用次数 |
| 阿里云 OSS | ¥500 | 存储量 + 流量 |
| TTS | ¥200 | 调用次数 |
| 短信 | ¥100 | 发送条数 |
| B 站 API | 免费 | - |
| **合计** | **¥4,300/月** | |

### 告警
- 单日费用 > ¥500 → 飞书告警
- 单用户月费用 > ¥200 → 限制该用户

---

## 🧪 测试

每个集成都有：
- `tests/integrations/test_kling.py` — 单元测试（mock）
- `tests/integrations/test_kling_live.py` — 真实 API（仅 CI 跑）

**本地跑真实测试需设置环境变量**：
```bash
export KLING_ACCESS_KEY=xxx
export KLING_SECRET_KEY=xxx
pytest tests/integrations/test_kling_live.py -m live
```

---

## 📚 相关文档

- [ACCOUNT-SETUP.md](./ACCOUNT-SETUP.md) — 凭证获取
- [ARCHITECTURE.md](./ARCHITECTURE.md) — 整体架构
- [MONITORING.md](./MONITORING.md) — 第三方监控

---

**最后更新**：2026-06-04
**API Integration Owner**：@backend-lead
