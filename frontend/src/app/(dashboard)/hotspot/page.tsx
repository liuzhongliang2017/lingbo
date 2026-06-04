'use client';

import React, { useState } from 'react';
import { Card, Tabs, Tag, Empty, Row, Col, Progress, Button, Segmented, Tooltip } from 'antd';
import { FireOutlined, ThunderboltOutlined, ClockCircleOutlined, RiseOutlined } from '@ant-design/icons';
import { cn, formatNumber } from '@/lib/utils';

const PLATFORMS = [
  { key: 'all', label: '全网' },
  { key: 'bilibili', label: 'B 站' },
  { key: 'weibo', label: '微博' },
  { key: 'douyin', label: '抖音' },
  { key: 'xiaohongshu', label: '小红书' },
  { key: 'zhihu', label: '知乎' },
];

const MOCK_HOTSPOTS = [
  {
    id: 1,
    title: 'GPT-5 正式发布，能力比 GPT-4 强 10 倍？',
    platform: '全网',
    category: '科技',
    heat: 98,
    growth: 245,
    desc: 'OpenAI 在最新发布会上展示了 GPT-5 的多模态能力，业内震动。',
    keywords: ['GPT-5', 'OpenAI', 'AI 工具'],
    publishTime: '2026-06-04 09:30',
  },
  {
    id: 2,
    title: '年轻人开始「反向消费」，存钱才是真潮流',
    platform: '小红书',
    category: '生活',
    heat: 92,
    growth: 189,
    desc: '2026 年消费降级话题持续发酵，"反向消费"成为年轻人新标签。',
    keywords: ['消费降级', '存钱', '生活方式'],
    publishTime: '2026-06-04 11:20',
  },
  {
    id: 3,
    title: '为什么你总是「看了就忘」？',
    platform: 'B 站',
    category: '知识',
    heat: 88,
    growth: 156,
    desc: '科普向内容深度拆解记忆原理，引发大量收藏。',
    keywords: ['学习方法', '记忆', '知识科普'],
    publishTime: '2026-06-04 14:15',
  },
  {
    id: 4,
    title: '5 分钟搞定的周末早午餐，懒人必看',
    platform: '抖音',
    category: '美食',
    heat: 85,
    growth: 134,
    desc: '短视频美食教程的典型范式：低门槛 + 高视觉冲击。',
    keywords: ['美食', '懒人食谱', '周末'],
    publishTime: '2026-06-04 16:40',
  },
  {
    id: 5,
    title: '为什么建议你 30 岁前学会投资自己？',
    platform: '知乎',
    category: '财经',
    heat: 80,
    growth: 98,
    desc: '理财类长尾流量稳定，建议结合 AI 工具做实操演示。',
    keywords: ['理财', '自我提升', '投资'],
    publishTime: '2026-06-04 18:00',
  },
];

const HEAT_COLOR = (h: number) =>
  h >= 90 ? '#EF4444' : h >= 80 ? '#F97316' : h >= 70 ? '#F59E0B' : '#3B82F6';

export default function HotspotPage() {
  const [platform, setPlatform] = useState('all');
  const [sortBy, setSortBy] = useState<'heat' | 'growth' | 'time'>('heat');

  const sorted = [...MOCK_HOTSPOTS].sort((a, b) => {
    if (sortBy === 'heat') return b.heat - a.heat;
    if (sortBy === 'growth') return b.growth - a.growth;
    return b.publishTime.localeCompare(a.publishTime);
  });

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-ink flex items-center gap-2">
            <FireOutlined style={{ color: '#F97316' }} /> 热点雷达
            <Tag color="orange" className="!text-xs">NEW</Tag>
          </h1>
          <p className="text-sm text-ink-muted mt-1">实时追踪 6 大平台热榜，AI 帮你找爆款选题</p>
        </div>
        <div className="flex items-center gap-2">
          <Segmented
            value={sortBy}
            onChange={(v) => setSortBy(v as typeof sortBy)}
            options={[
              { label: '🔥 热度', value: 'heat' },
              { label: '📈 增速', value: 'growth' },
              { label: '🕒 最新', value: 'time' },
            ]}
          />
          <Button type="primary" icon={<ThunderboltOutlined />}>
            AI 选题
          </Button>
        </div>
      </div>

      <Card className="soft-card" styles={{ body: { padding: 12 } }}>
        <Tabs
          activeKey={platform}
          onChange={setPlatform}
          items={PLATFORMS.map((p) => ({ key: p.key, label: p.label }))}
        />
      </Card>

      <Row gutter={[16, 16]}>
        {sorted.map((h, i) => (
          <Col xs={24} md={12} lg={8} key={h.id}>
            <Card
              hoverable
              className="soft-card"
              styles={{ body: { padding: 18 } }}
            >
              <div className="flex items-start gap-3">
                <div
                  className="w-8 h-8 rounded-md flex items-center justify-center text-white font-bold text-sm flex-shrink-0"
                  style={{ background: HEAT_COLOR(h.heat) }}
                >
                  {i + 1}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <Tag color="blue" className="!text-[10px] !leading-[18px] !mr-0">
                      {h.category}
                    </Tag>
                    <span className="text-xs text-ink-muted">{h.platform}</span>
                    <Tooltip title={`${h.growth}% 较昨日`}>
                      <span className="text-xs text-success inline-flex items-center gap-0.5 ml-auto">
                        <RiseOutlined /> {h.growth}%
                      </span>
                    </Tooltip>
                  </div>
                  <h3 className="text-sm font-semibold text-ink line-clamp-2 h-10 mb-1.5">
                    {h.title}
                  </h3>
                  <p className="text-xs text-ink-muted line-clamp-2 h-8 mb-2">{h.desc}</p>
                  <div className="flex flex-wrap gap-1 mb-2">
                    {h.keywords.map((k) => (
                      <Tag key={k} className="!text-[10px] !leading-[18px] !mb-0">
                        #{k}
                      </Tag>
                    ))}
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] text-ink-subtle">
                      <ClockCircleOutlined /> {h.publishTime}
                    </span>
                    <Button type="link" size="small" className="!p-0 !h-auto !text-xs">
                      一键创作 →
                    </Button>
                  </div>
                </div>
              </div>
              <Progress
                percent={h.heat}
                strokeColor={HEAT_COLOR(h.heat)}
                trailColor="#F1F3F6"
                showInfo={false}
                size="small"
                className="!mt-2"
              />
            </Card>
          </Col>
        ))}
      </Row>
    </div>
  );
}
