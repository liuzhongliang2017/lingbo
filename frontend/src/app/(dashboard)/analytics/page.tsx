'use client';

import React from 'react';
import { Card, Row, Col, Tabs, Tag, Segmented, Empty } from 'antd';
import {
  EyeOutlined,
  LikeOutlined,
  CommentOutlined,
  ShareAltOutlined,
  RiseOutlined,
} from '@ant-design/icons';
import {
  LineChart,
  Line,
  AreaChart,
  Area,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  Tooltip as RTooltip,
  ResponsiveContainer,
  Legend,
  CartesianGrid,
} from 'recharts';
import { formatNumber } from '@/lib/utils';

const VIEWS_DATA = [
  { date: '周一', views: 12400, likes: 820, comments: 124 },
  { date: '周二', views: 18200, likes: 1240, comments: 168 },
  { date: '周三', views: 15800, likes: 1080, comments: 145 },
  { date: '周四', views: 22400, likes: 1620, comments: 203 },
  { date: '周五', views: 28600, likes: 2100, comments: 287 },
  { date: '周六', views: 35200, likes: 2680, comments: 342 },
  { date: '周日', views: 42800, likes: 3240, comments: 421 },
];

const PLATFORM_DATA = [
  { name: 'B 站', value: 48200, color: '#00AEEC' },
  { name: '抖音', value: 32400, color: '#000000' },
  { name: '小红书', value: 18900, color: '#FF2442' },
  { name: '微博', value: 12300, color: '#E6162D' },
  { name: '知乎', value: 8900, color: '#0084FF' },
];

const ENGAGEMENT_DATA = [
  { name: '点赞', value: 13820, color: '#F97316' },
  { name: '评论', value: 1860, color: '#3B82F6' },
  { name: '收藏', value: 6420, color: '#10B981' },
  { name: '转发', value: 2340, color: '#8B5CF6' },
];

export default function AnalyticsPage() {
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-ink">数据看板</h1>
          <p className="text-sm text-ink-muted mt-1">全平台数据复盘，找到你的爆款公式</p>
        </div>
        <Segmented
          defaultValue="7d"
          options={[
            { label: '今日', value: '1d' },
            { label: '近 7 天', value: '7d' },
            { label: '近 30 天', value: '30d' },
            { label: '本年', value: '1y' },
          ]}
        />
      </div>

      {/* 核心指标 */}
      <Row gutter={[16, 16]}>
        {[
          { label: '总播放量', value: 482600, icon: <EyeOutlined />, color: '#1E40AF', trend: '+12.4%' },
          { label: '总点赞', value: 13820, icon: <LikeOutlined />, color: '#F97316', trend: '+8.6%' },
          { label: '总评论', value: 1860, icon: <CommentOutlined />, color: '#10B981', trend: '+15.2%' },
          { label: '总转发', value: 2340, icon: <ShareAltOutlined />, color: '#8B5CF6', trend: '+5.8%' },
        ].map((s) => (
          <Col xs={12} md={6} key={s.label}>
            <Card className="soft-card">
              <div className="flex items-center justify-between">
                <div>
                  <div className="text-sm text-ink-muted">{s.label}</div>
                  <div className="text-2xl font-bold text-ink mt-1">
                    {formatNumber(s.value)}
                  </div>
                  <div className="text-xs text-success mt-1">
                    <RiseOutlined /> {s.trend}
                  </div>
                </div>
                <div
                  className="w-10 h-10 rounded-lg flex items-center justify-center text-lg"
                  style={{ background: `${s.color}15`, color: s.color }}
                >
                  {s.icon}
                </div>
              </div>
            </Card>
          </Col>
        ))}
      </Row>

      {/* 趋势图 */}
      <Row gutter={[16, 16]}>
        <Col xs={24} lg={16}>
          <Card title="播放量趋势" className="soft-card">
            <ResponsiveContainer width="100%" height={300}>
              <AreaChart data={VIEWS_DATA}>
                <defs>
                  <linearGradient id="colorViews" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#1E40AF" stopOpacity={0.4} />
                    <stop offset="95%" stopColor="#1E40AF" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                <XAxis dataKey="date" stroke="#6B7280" fontSize={12} />
                <YAxis stroke="#6B7280" fontSize={12} />
                <RTooltip
                  contentStyle={{
                    background: '#fff',
                    border: '1px solid #E5E7EB',
                    borderRadius: 8,
                    fontSize: 12,
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="views"
                  stroke="#1E40AF"
                  strokeWidth={2}
                  fill="url(#colorViews)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </Card>
        </Col>
        <Col xs={24} lg={8}>
          <Card title="平台分布" className="soft-card">
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={PLATFORM_DATA}
                  cx="50%"
                  cy="50%"
                  innerRadius={50}
                  outerRadius={80}
                  paddingAngle={2}
                  dataKey="value"
                >
                  {PLATFORM_DATA.map((entry, i) => (
                    <Cell key={i} fill={entry.color} />
                  ))}
                </Pie>
                <RTooltip
                  contentStyle={{ borderRadius: 8, fontSize: 12 }}
                  formatter={(v: number) => formatNumber(v)}
                />
                <Legend verticalAlign="bottom" height={36} iconType="circle" wrapperStyle={{ fontSize: 12 }} />
              </PieChart>
            </ResponsiveContainer>
          </Card>
        </Col>
      </Row>

      {/* 互动分布 + 视频排行 */}
      <Row gutter={[16, 16]}>
        <Col xs={24} lg={12}>
          <Card title="互动构成" className="soft-card">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={ENGAGEMENT_DATA} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                <XAxis type="number" stroke="#6B7280" fontSize={12} />
                <YAxis dataKey="name" type="category" stroke="#6B7280" fontSize={12} width={60} />
                <RTooltip
                  contentStyle={{ borderRadius: 8, fontSize: 12 }}
                  formatter={(v: number) => formatNumber(v)}
                />
                <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                  {ENGAGEMENT_DATA.map((e, i) => (
                    <Cell key={i} fill={e.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card title="每日数据明细" className="soft-card">
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={VIEWS_DATA}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                <XAxis dataKey="date" stroke="#6B7280" fontSize={12} />
                <YAxis stroke="#6B7280" fontSize={12} />
                <RTooltip contentStyle={{ borderRadius: 8, fontSize: 12 }} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Line type="monotone" dataKey="views" stroke="#1E40AF" strokeWidth={2} name="播放" />
                <Line type="monotone" dataKey="likes" stroke="#F97316" strokeWidth={2} name="点赞" />
                <Line type="monotone" dataKey="comments" stroke="#10B981" strokeWidth={2} name="评论" />
              </LineChart>
            </ResponsiveContainer>
          </Card>
        </Col>
      </Row>

      <Card title="Top 10 作品" className="soft-card">
        <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="还没有数据" />
      </Card>
    </div>
  );
}
