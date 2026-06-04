'use client';

import React from 'react';
import { Card, Row, Col, Button, Tag, Progress, Space, Divider, List } from 'antd';
import { CheckCircleFilled, CrownOutlined, ThunderboltOutlined } from '@ant-design/icons';
import { formatNumber } from '@/lib/utils';

const PLANS = [
  {
    name: '免费版',
    price: 0,
    period: '永久',
    color: '#6B7280',
    features: [
      '每月 100 积分',
      '1 个 B 站账号',
      '基础热点雷达',
      'AI 脚本生成（5 次/月）',
      '社区支持',
    ],
    current: false,
  },
  {
    name: '专业版',
    price: 99,
    period: '月',
    color: '#1E40AF',
    features: [
      '每月 5,000 积分',
      '3 个平台账号',
      '高级热点雷达（含增速预测）',
      'AI 脚本生成（不限次）',
      'AI 视频生成（10 次/月）',
      '智能排期',
      '邮件支持',
    ],
    current: true,
    popular: true,
  },
  {
    name: '团队版',
    price: 299,
    period: '月',
    color: '#F97316',
    features: [
      '每月 20,000 积分',
      '10 个平台账号',
      '5 个子账号',
      'AI 视频生成（50 次/月）',
      '数据看板高级分析',
      'API 接入',
      '7x12 专属客服',
    ],
    current: false,
  },
];

const RECENT_INVOICES = [
  { id: 'INV-2026-005', date: '2026-05-04', amount: 99, status: 'paid', plan: '专业版' },
  { id: 'INV-2026-004', date: '2026-04-04', amount: 99, status: 'paid', plan: '专业版' },
  { id: 'INV-2026-003', date: '2026-03-04', amount: 99, status: 'paid', plan: '专业版' },
];

export default function BillingPage() {
  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-bold text-ink">订阅计费</h1>
        <p className="text-sm text-ink-muted mt-1">选择适合你的套餐，按需升级</p>
      </div>

      {/* 当前用量 */}
      <Card className="soft-card" styles={{ body: { padding: 20 } }}>
        <div className="flex items-start justify-between">
          <div>
            <div className="text-sm text-ink-muted">当前套餐</div>
            <div className="text-2xl font-bold text-ink mt-1 flex items-center gap-2">
              <CrownOutlined style={{ color: '#F97316' }} />
              专业版
              <Tag color="orange">使用中</Tag>
            </div>
            <div className="text-xs text-ink-muted mt-1">下次扣费：2026-07-04</div>
          </div>
          <Space>
            <Button>取消订阅</Button>
            <Button type="primary" icon={<ThunderboltOutlined />}>
              续费 / 升级
            </Button>
          </Space>
        </div>
        <Divider />
        <Row gutter={16}>
          <Col xs={24} md={12}>
            <div className="text-sm text-ink-muted mb-1">本月积分用量</div>
            <div className="flex items-baseline gap-2">
              <span className="text-2xl font-bold text-ink">{formatNumber(2520)}</span>
              <span className="text-sm text-ink-muted">/ 5,000</span>
            </div>
            <Progress
              percent={50.4}
              strokeColor="#1E40AF"
              trailColor="#F1F3F6"
              showInfo={false}
              className="!mt-2"
            />
          </Col>
          <Col xs={24} md={12}>
            <div className="text-sm text-ink-muted mb-1">本月已发布</div>
            <div className="flex items-baseline gap-2">
              <span className="text-2xl font-bold text-ink">86</span>
              <span className="text-sm text-ink-muted">/ 200 条</span>
            </div>
            <Progress
              percent={43}
              strokeColor="#F97316"
              trailColor="#F1F3F6"
              showInfo={false}
              className="!mt-2"
            />
          </Col>
        </Row>
      </Card>

      {/* 套餐对比 */}
      <Row gutter={[16, 16]}>
        {PLANS.map((p) => (
          <Col xs={24} md={8} key={p.name}>
            <Card
              className="soft-card"
              style={{
                border: p.popular ? `2px solid ${p.color}` : undefined,
                position: 'relative',
              }}
              styles={{ body: { padding: 24 } }}
            >
              {p.popular && (
                <div
                  className="absolute -top-3 left-1/2 -translate-x-1/2 px-3 py-0.5 text-xs text-white rounded-full font-medium"
                  style={{ background: p.color }}
                >
                  🔥 最受欢迎
                </div>
              )}
              <div className="text-center mb-4">
                <div className="text-sm text-ink-muted">{p.name}</div>
                <div className="mt-2 flex items-baseline justify-center gap-1">
                  <span className="text-3xl font-bold" style={{ color: p.color }}>
                    ¥{p.price}
                  </span>
                  <span className="text-sm text-ink-muted">/ {p.period}</span>
                </div>
              </div>
              <ul className="space-y-2 mb-5 min-h-[180px]">
                {p.features.map((f) => (
                  <li key={f} className="flex items-start gap-2 text-sm text-ink">
                    <CheckCircleFilled style={{ color: p.color, marginTop: 4 }} />
                    <span>{f}</span>
                  </li>
                ))}
              </ul>
              <Button
                block
                size="large"
                type={p.current ? 'default' : 'primary'}
                disabled={p.current}
              >
                {p.current ? '当前套餐' : '升级到此套餐'}
              </Button>
            </Card>
          </Col>
        ))}
      </Row>

      {/* 账单 */}
      <Card title="账单历史" className="soft-card">
        <List
          dataSource={RECENT_INVOICES}
          renderItem={(item) => (
            <List.Item
              actions={[
                <Button key="down" type="link">
                  下载 PDF
                </Button>,
              ]}
            >
              <List.Item.Meta
                title={
                  <Space>
                    <span className="font-mono text-sm">{item.id}</span>
                    <Tag color="success" className="!text-[10px]">已支付</Tag>
                  </Space>
                }
                description={
                  <span className="text-xs text-ink-muted">
                    {item.date} · {item.plan} · ¥{item.amount}
                  </span>
                }
              />
            </List.Item>
          )}
        />
      </Card>
    </div>
  );
}
