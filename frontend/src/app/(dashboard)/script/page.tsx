'use client';

import React, { useState } from 'react';
import { Card, Input, Select, Button, Tag, Space, Empty, Segmented, message, Tooltip } from 'antd';
import {
  ThunderboltOutlined,
  EditOutlined,
  StarOutlined,
  CopyOutlined,
  ClockCircleOutlined,
} from '@ant-design/icons';
import { copyToClipboard } from '@/lib/utils';

const TEMPLATES = [
  { key: 'tutorial', label: '📚 教程' },
  { key: 'review', label: '⭐ 测评' },
  { key: 'story', label: '💡 故事' },
  { key: 'opinion', label: '💬 观点' },
  { key: 'news', label: '📰 资讯' },
  { key: 'comedy', label: '😂 段子' },
];

const PLATFORMS = [
  { value: 'bilibili', label: 'B 站' },
  { value: 'douyin', label: '抖音' },
  { value: 'xiaohongshu', label: '小红书' },
  { value: 'weibo', label: '微博' },
  { value: 'zhihu', label: '知乎' },
];

const DURATIONS = [
  { value: 30, label: '30s' },
  { value: 60, label: '1min' },
  { value: 180, label: '3min' },
  { value: 300, label: '5min' },
  { value: 600, label: '10min+' },
];

const SAMPLE_SCRIPT = `【开场 - 0:00】
"我用了 30 天 AI 写脚本，粉丝从 0 涨到了 5 万。今天揭秘我的完整流程。"

【第一段 - 选题 - 0:05】
第一步：用灵播的「热点雷达」找到 3 个当下最火的话题
（画面：操作演示）

【第二段 - 脚本 - 0:25】
第二步：选一个适合你的"人设 + 平台"组合
- B 站：年轻化、有梗、有观点
- 小红书：标题党 + 视觉冲击
- 抖音：前 3 秒抓眼球

【第三段 - 生成 - 0:45】
第三步：把选题丢给 AI，30 秒出初稿
（画面：灵播脚本工厂截图）

【结尾 - 1:30】
记住：AI 不是替代你，而是放大你。

【互动引导】
"你最想用 AI 做什么？评论区告诉我"`;

export default function ScriptPage() {
  const [topic, setTopic] = useState('');
  const [platform, setPlatform] = useState('bilibili');
  const [template, setTemplate] = useState('tutorial');
  const [duration, setDuration] = useState(60);
  const [generating, setGenerating] = useState(false);
  const [script, setScript] = useState<string | null>(null);

  const handleGenerate = async () => {
    if (!topic.trim()) {
      message.warning('请先输入选题');
      return;
    }
    setGenerating(true);
    setScript(null);
    // MVP：模拟 1.2s 后返回示例脚本
    await new Promise((r) => setTimeout(r, 1200));
    setScript(SAMPLE_SCRIPT);
    setGenerating(false);
    message.success('脚本已生成');
  };

  const handleCopy = async () => {
    if (!script) return;
    const ok = await copyToClipboard(script);
    message[ok ? 'success' : 'error'](ok ? '已复制到剪贴板' : '复制失败');
  };

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-bold text-ink flex items-center gap-2">
          <EditOutlined style={{ color: '#1E40AF' }} /> AI 脚本工厂
          <Tag color="blue" className="!text-xs">BETA</Tag>
        </h1>
        <p className="text-sm text-ink-muted mt-1">输入选题，30 秒生成可发布的视频脚本</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card title="配置生成参数" className="soft-card" styles={{ body: { padding: 18 } }}>
          <div className="space-y-4">
            <div>
              <label className="text-sm font-medium text-ink block mb-1.5">
                选题 / 关键词 <span className="text-danger">*</span>
              </label>
              <Input.TextArea
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                placeholder="例如：AI 工具能帮小白做出爆款视频吗？"
                autoSize={{ minRows: 3, maxRows: 5 }}
                maxLength={200}
                showCount
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-sm font-medium text-ink block mb-1.5">目标平台</label>
                <Select
                  value={platform}
                  onChange={setPlatform}
                  options={PLATFORMS}
                  className="!w-full"
                />
              </div>
              <div>
                <label className="text-sm font-medium text-ink block mb-1.5">视频时长</label>
                <Segmented
                  block
                  value={duration}
                  onChange={(v) => setDuration(v as number)}
                  options={DURATIONS}
                />
              </div>
            </div>

            <div>
              <label className="text-sm font-medium text-ink block mb-1.5">脚本类型</label>
              <div className="flex flex-wrap gap-1.5">
                {TEMPLATES.map((t) => (
                  <Tag.CheckableTag
                    key={t.key}
                    checked={template === t.key}
                    onChange={(c) => c && setTemplate(t.key)}
                    className="!px-3 !py-1 !text-sm !rounded-md"
                  >
                    {t.label}
                  </Tag.CheckableTag>
                ))}
              </div>
            </div>

            <Button
              type="primary"
              size="large"
              block
              icon={<ThunderboltOutlined />}
              loading={generating}
              onClick={handleGenerate}
              className="publish-cta"
            >
              {generating ? '正在生成…' : '一键生成脚本'}
            </Button>

            <div className="text-xs text-ink-muted text-center">
              本次生成将消耗 <b>10</b> 积分
            </div>
          </div>
        </Card>

        <Card
          title={
            <Space>
              <span>生成结果</span>
              {script && (
                <Tag color="success" className="!text-[10px]">已生成</Tag>
              )}
            </Space>
          }
          className="soft-card"
          styles={{ body: { padding: 18 } }}
          extra={
            script && (
              <Space>
                <Tooltip title="复制全文">
                  <Button type="text" icon={<CopyOutlined />} onClick={handleCopy} size="small" />
                </Tooltip>
                <Button type="primary" size="small" icon={<StarOutlined />}>
                  用于发布
                </Button>
              </Space>
            )
          }
        >
          {generating ? (
            <div className="space-y-3">
              <div className="text-sm text-ink-muted">AI 正在思考…</div>
              <div className="h-3 bg-gray-100 rounded animate-pulse" />
              <div className="h-3 bg-gray-100 rounded animate-pulse w-4/5" />
              <div className="h-3 bg-gray-100 rounded animate-pulse w-3/5" />
              <div className="h-3 bg-gray-100 rounded animate-pulse w-5/6" />
            </div>
          ) : script ? (
            <pre className="whitespace-pre-wrap text-sm text-ink font-sans leading-relaxed max-h-[600px] overflow-y-auto">
              {script}
            </pre>
          ) : (
            <Empty
              image={Empty.PRESENTED_IMAGE_SIMPLE}
              description={
                <div className="text-ink-muted text-sm">
                  填写左侧表单后，点击「一键生成脚本」<br />
                  系统将基于大模型生成可发布脚本
                </div>
              }
            />
          )}
        </Card>
      </div>

      <Card title="历史脚本" className="soft-card" styles={{ body: { padding: 16 } }}>
        <Empty
          image={Empty.PRESENTED_IMAGE_SIMPLE}
          description={<span className="text-ink-muted text-sm">暂无历史脚本</span>}
        />
      </Card>
    </div>
  );
}
