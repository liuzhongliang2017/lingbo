'use client';

import React from 'react';
import { Card, Row, Col, Tag, Avatar, Progress, Statistic, Button, Space } from 'antd';
import {
  RiseOutlined,
  ThunderboltOutlined,
  EyeOutlined,
  PlayCircleOutlined,
  CommentOutlined,
  LikeOutlined,
  FireOutlined,
  ArrowRightOutlined,
  RocketOutlined,
} from '@ant-design/icons';
import { useAuthStore } from '@/stores/authStore';

const STATS = [
  { label: '今日发布', value: 12, suffix: '条', trend: '+3', color: '#1E40AF', icon: <RocketOutlined /> },
  { label: '总播放量', value: 482600, suffix: '', trend: '+12.4%', color: '#3B82F6', icon: <PlayCircleOutlined /> },
  { label: '新增粉丝', value: 1832, suffix: '', trend: '+284', color: '#10B981', icon: <RiseOutlined /> },
  { label: '互动总数', value: 28945, suffix: '', trend: '+8.6%', color: '#F97316', icon: <ThunderboltOutlined /> },
];

const HOTSPOTS = [
  { tag: '科技', title: 'GPT-5 正式发布，能力比 GPT-4 强 10 倍？', heat: 98, platform: '全网' },
  { tag: '生活', title: '年轻人开始「反向消费」，存钱才是真潮流', heat: 92, platform: '小红书' },
  { tag: '知识', title: '为什么你总是「看了就忘」？', heat: 88, platform: 'B 站' },
  { tag: '美食', title: '5 分钟搞定的周末早午餐，懒人必看', heat: 85, platform: '抖音' },
];

const RECENT_VIDEOS = [
  {
    title: 'AI 工具能让小白做出爆款视频吗？实测 3 个月后…',
    cover: '#4F5FE8',
    views: 124800,
    likes: 8420,
    comments: 312,
    time: '2 小时前',
  },
  {
    title: '我用了 30 天 AI 写脚本，结果粉丝涨了 10 倍',
    cover: '#F97316',
    views: 89432,
    likes: 5621,
    comments: 245,
    time: '昨天 21:30',
  },
  {
    title: 'B 站爆款标题模板，套上就能用',
    cover: '#10B981',
    views: 56213,
    likes: 3241,
    comments: 198,
    time: '2 天前',
  },
];

export default function DashboardPage() {
  const { user } = useAuthStore();

  return (
    <div className="space-y-4">
      {/* 欢迎条 */}
      <div className="bg-gradient-to-r from-[#4F5FE8] to-[#6E5BE0] text-white rounded-xl p-5 flex items-center justify-between shadow-card">
        <div>
          <div className="text-sm opacity-90">
            👋 你好，{user?.nickname || user?.username || '创作者'}
          </div>
          <h2 className="text-xl font-bold mt-1">今天有 3 条热点正在发酵</h2>
          <p className="text-sm opacity-85 mt-1">距离下一个流量高峰还有 2 小时 15 分钟</p>
        </div>
        <Space>
          <Button type="primary" size="large" icon={<FireOutlined />} className="!bg-white !text-primary !border-none">
            查看热点
          </Button>
          <Button size="large" icon={<RocketOutlined />} className="!bg-white/15 !text-white !border-white/30 hover:!bg-white/25">
            立即发布
          </Button>
        </Space>
      </div>

      {/* 核心指标 */}
      <Row gutter={[16, 16]}>
        {STATS.map((s) => (
          <Col xs={24} sm={12} lg={6} key={s.label}>
            <Card className="soft-card" styles={{ body: { padding: 18 } }}>
              <div className="flex items-start justify-between">
                <div>
                  <div className="text-sm text-ink-muted">{s.label}</div>
                  <div className="text-2xl font-bold text-ink mt-1">
                    {s.value.toLocaleString()}
                    <span className="text-sm font-normal text-ink-muted ml-1">{s.suffix}</span>
                  </div>
                  <div className="text-xs text-success mt-1">{s.trend} 较昨日</div>
                </div>
                <div
                  className="w-10 h-10 rounded-lg flex items-center justify-center"
                  style={{ background: `${s.color}15`, color: s.color, fontSize: 18 }}
                >
                  {s.icon}
                </div>
              </div>
            </Card>
          </Col>
        ))}
      </Row>

      <Row gutter={[16, 16]}>
        {/* 实时热点 */}
        <Col xs={24} lg={14}>
          <Card
            title={
              <span className="text-base font-semibold">
                <FireOutlined style={{ color: '#F97316' }} className="mr-1.5" />
                实时热点
              </span>
            }
            extra={<a className="text-primary text-sm hover:underline">查看全部 →</a>}
            className="soft-card"
          >
            <div className="space-y-2">
              {HOTSPOTS.map((h, i) => (
                <div
                  key={i}
                  className="flex items-center gap-3 p-2 hover:bg-surface rounded-md cursor-pointer transition-colors"
                >
                  <div
                    className={`w-6 h-6 rounded-md flex items-center justify-center text-xs font-bold ${
                      i < 3 ? 'bg-accent text-white' : 'bg-gray-100 text-ink-muted'
                    }`}
                  >
                    {i + 1}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="text-sm text-ink truncate">{h.title}</div>
                    <div className="flex items-center gap-2 mt-1 text-xs text-ink-muted">
                      <Tag color="blue" className="!text-[10px] !leading-[18px] !mr-0">
                        {h.tag}
                      </Tag>
                      <span>{h.platform}</span>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="text-sm font-semibold text-accent">{h.heat}</div>
                    <div className="text-[10px] text-ink-subtle">热度</div>
                  </div>
                </div>
              ))}
            </div>
          </Card>
        </Col>

        {/* 配额 */}
        <Col xs={24} lg={10}>
          <Card title="本月配额使用" className="soft-card" styles={{ body: { padding: 18 } }}>
            <div className="space-y-4">
              {[
                { label: 'AI 脚本', used: 142, total: 500, color: '#1E40AF' },
                { label: 'AI 视频', used: 28, total: 100, color: '#F97316' },
                { label: '跨平台发布', used: 86, total: 200, color: '#3B82F6' },
                { label: '数据抓取', used: 1240, total: 5000, color: '#10B981' },
              ].map((q) => {
                const pct = Math.round((q.used / q.total) * 100);
                return (
                  <div key={q.label}>
                    <div className="flex items-center justify-between text-sm mb-1">
                      <span className="text-ink">{q.label}</span>
                      <span className="text-ink-muted">
                        {q.used} / {q.total}
                      </span>
                    </div>
                    <Progress
                      percent={pct}
                      strokeColor={q.color}
                      trailColor="#F1F3F6"
                      showInfo={false}
                      size="small"
                    />
                  </div>
                );
              })}
              <Button block size="large">
                升级套餐 享更多额度 <ArrowRightOutlined />
              </Button>
            </div>
          </Card>
        </Col>
      </Row>

      {/* 最近作品 */}
      <Card
        title="最近发布作品"
        extra={<a className="text-primary text-sm hover:underline">查看全部 →</a>}
        className="soft-card"
      >
        <Row gutter={[16, 16]}>
          {RECENT_VIDEOS.map((v, i) => (
            <Col xs={24} sm={12} lg={8} key={i}>
              <div className="border border-surface-border rounded-lg overflow-hidden hover:shadow-hover transition-shadow cursor-pointer">
                <div
                  className="aspect-video relative"
                  style={{ background: `linear-gradient(135deg, ${v.cover}, ${v.cover}99)` }}
                >
                  <div className="absolute inset-0 flex items-center justify-center text-white opacity-70">
                    <PlayCircleOutlined style={{ fontSize: 40 }} />
                  </div>
                </div>
                <div className="p-3">
                  <div className="text-sm text-ink line-clamp-2 h-10">{v.title}</div>
                  <div className="flex items-center gap-3 mt-2 text-xs text-ink-muted">
                    <span>
                      <EyeOutlined /> {v.views.toLocaleString()}
                    </span>
                    <span>
                      <LikeOutlined /> {v.likes.toLocaleString()}
                    </span>
                    <span>
                      <CommentOutlined /> {v.comments}
                    </span>
                    <span className="ml-auto">{v.time}</span>
                  </div>
                </div>
              </div>
            </Col>
          ))}
        </Row>
      </Card>
    </div>
  );
}
