"""Prompt 模板管理（内嵌 YAML / Jinja2）。

MVP 阶段先用 Python 字符串，简化部署。
"""
from __future__ import annotations

from typing import Any


class PromptManager:
    """Prompt 模板管理器。"""

    # 系统 prompt（按风格）
    SYSTEM_PROMPTS: dict[str, str] = {
        "news": (
            "你是一位资深的短视频脚本编辑，擅长把热点新闻改写成 "
            "适合 B 站、抖音等平台的爆款短视频脚本。"
            "你的风格：信息密度高、节奏感强、年轻人爱看。"
            "要求：不得编造事实，不得违反平台规范。"
        ),
        "recommend": (
            "你是一位擅长种草带货的短视频创作者，"
            "能基于产品 / 体验给出真实有说服力的推荐。"
        ),
        "story": (
            "你是一位短视频剧情编剧，擅长 60 秒内制造反转、冲突、情绪共鸣。"
        ),
        "sales": (
            "你是一位带货主播，擅长产品介绍 + 限时优惠话术 + 引导下单。"
        ),
    }

    # 平台调性
    PLATFORM_TONES: dict[str, str] = {
        "bilibili": "年轻化、有梗、有观点、爱用网络用语",
        "douyin": "前 3 秒必须有冲击、节奏快、热门 BGM 暗示",
        "xiaohongshu": "种草感、emoji 适度、女性视角、生活美学",
        "weibo": "情绪化、观点鲜明、短句多、易传播",
    }

    # 用户 prompt 模板
    USER_TEMPLATE = """请基于以下信息生成一条 {duration} 秒的 {style_zh} 风格短视频脚本。

【主题】
{topic}

【平台调性】
{platform_tone_zh}

【额外上下文】
{extra_context}

【要求】
1. 开头 3 秒必须抓人（疑问/冲突/数据冲击）
2. 中间 80% 给出 2-3 个关键信息点
3. 结尾引导互动（评论/点赞/关注）
4. 总字数控制在 {word_count} 字以内
5. 不得编造事实，不得违反平台规范

【输出格式】严格 JSON：
{{
  "title": "视频标题（不超过 30 字）",
  "hook": "开头 3 秒的口播",
  "script": "完整口播稿",
  "scenes": ["分镜 1 描述", "分镜 2 描述", "..."],
  "tags": ["标签 1", "标签 2", "..."],
  "cover_text": "封面文字"
}}
"""

    STYLE_ZH: dict[str, str] = {
        "news": "资讯",
        "recommend": "种草",
        "story": "剧情",
        "sales": "带货",
        "entertainment": "娱乐",
        "tutorial": "教程",
        "other": "通用",
    }

    def get_script_prompt(
        self,
        style: str,
        topic: str,
        platform_tone: str = "bilibili",
        duration_seconds: int = 60,
        extra_context: str = "无",
    ) -> tuple[str, str]:
        """获取 (system_prompt, user_prompt)。"""
        sys_prompt = self.SYSTEM_PROMPTS.get(style, self.SYSTEM_PROMPTS["news"])
        style_zh = self.STYLE_ZH.get(style, "通用")
        platform_tone_zh = self.PLATFORM_TONES.get(
            platform_tone, self.PLATFORM_TONES["bilibili"]
        )
        # 字数估算：每秒 3-4 字
        word_count = duration_seconds * 3

        user_prompt = self.USER_TEMPLATE.format(
            style_zh=style_zh,
            duration=duration_seconds,
            topic=topic,
            platform_tone_zh=platform_tone_zh,
            extra_context=extra_context,
            word_count=word_count,
        )
        return sys_prompt, user_prompt

    def list_styles(self) -> list[str]:
        return list(self.STYLE_ZH.keys())

    def list_platforms(self) -> list[str]:
        return list(self.PLATFORM_TONES.keys())
