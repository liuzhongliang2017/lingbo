'use client';

import React from 'react';
import { Card, Tag, Button, Avatar, Row, Col, Space, Statistic, Empty, Tooltip, message } from 'antd';
import {
  PlusOutlined,
  CheckCircleFilled,
  ExclamationCircleFilled,
  ClockCircleOutlined,
  ReloadOutlined,
} from '@ant-design/icons';
import { PLATFORM_META, type Platform, type PlatformAccount } from '@/types/account';
import { formatCompact, formatNumber } from '@/lib/utils';
import { useAccountStore } from '@/stores/accountStore';
import { useEffect } from 'react';
import { buildBilibiliOAuthUrl } from '@/lib/bilibili';

const STATUS_META = {
  active: { label: '正常', color: 'success', icon: <CheckCircleFilled /> },
  expired: { label: 'Token 过期', color: 'warning', icon: <ClockCircleOutlined /> },
  banned: { label: '已封禁', color: 'error', icon: <ExclamationCircleFilled /> },
  pending_oauth: { label: '待授权', color: 'default', icon: <ClockCircleOutlined /> },
};

export default function AccountsPage() {
  const { accounts, loading, fetchAccounts } = useAccountStore();

  useEffect(() => {
    void fetchAccounts();
  }, [fetchAccounts]);

  const grouped = accounts.reduce<Record<Platform, PlatformAccount[]>>(
    (acc, a) => {
      (acc[a.platform] = acc[a.platform] || []).push(a);
      return acc;
    },
    {} as Record<Platform, PlatformAccount[]>,
  );

  const stats = {
    total: accounts.length,
    active: accounts.filter((a) => a.status === 'active').length,
    followers: accounts.reduce((s, a) => s + (a.followers || 0), 0),
  };

  const handleBindBilibili = () => {
    const url = buildBilibiliOAuthUrl();
    if (url.includes('client_id=')) {
      message.info('正在跳转到 B 站授权…');
      window.open(url, '_blank');
    } else {
      message.warning('请先在 .env.local 配置 B 站 Client ID');
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-ink">账号管理</h1>
          <p className="text-sm text-ink-muted mt-1">绑定你运营的平台账号，统一管理粉丝和发布</p>
        </div>
        <Space>
          <Button icon={<ReloadOutlined />} onClick={() => fetchAccounts(true)}>刷新</Button>
          <Button type="primary" icon={<PlusOutlined />} onClick={handleBindBilibili}>
            绑定 B 站
          </Button>
        </Space>
      </div>

      <Row gutter={[16, 16]}>
        <Col xs={24} sm={8}>
          <Card className="soft-card"><Statistic title="已绑定账号" value={stats.total} suffix="个" /></Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card className="soft-card"><Statistic title="活跃账号" value={stats.active} suffix="个" valueStyle={{ color: '#10B981' }} /></Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card className="soft-card"><Statistic title="累计粉丝" value={formatNumber(stats.followers)} /></Card>
        </Col>
      </Row>

      {/* 按平台分组 */}
      {loading ? (
        <Card className="soft-card"><div className="py-8 text-center text-ink-muted">加载中…</div></Card>
      ) : Object.keys(grouped).length === 0 ? (
        <Card className="soft-card">
          <Empty
            description={
              <div className="text-ink-muted">
                <div>还没有绑定任何平台账号</div>
                <div className="text-xs mt-1">MVP 阶段仅支持 B 站，其他平台 P2 阶段接入</div>
              </div>
            }
          >
            <Button type="primary" icon={<PlusOutlined />} onClick={handleBindBilibili}>
              立即绑定 B 站
            </Button>
          </Empty>
        </Card>
      ) : (
        Object.entries(grouped).map(([p, accs]) => {
          const meta = PLATFORM_META[p as Platform];
          return (
            <Card
              key={p}
              title={
                <div className="flex items-center gap-2">
                  <span
                    className="w-6 h-6 rounded text-white text-xs font-bold inline-flex items-center justify-center"
                    style={{ background: meta.color }}
                  >
                    {meta.short}
                  </span>
                  <span className="font-semibold">{meta.name}</span>
                  <Tag color="blue" className="!text-[10px] !leading-[18px]">
                    {accs.length} 个账号
                  </Tag>
                </div>
              }
              className="soft-card"
            >
              <Row gutter={[12, 12]}>
                {accs.map((a) => {
                  const st = STATUS_META[a.status];
                  return (
                    <Col xs={24} md={12} lg={8} key={a.id}>
                      <div className="border border-surface-border rounded-lg p-3 flex items-center gap-3 hover:shadow-hover transition-shadow">
                        <Avatar
                          size={48}
                          src={a.avatarUrl}
                          style={{ background: meta.color, fontSize: 18, fontWeight: 600 }}
                        >
                          {a.nickname?.[0] || meta.short}
                        </Avatar>
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center gap-1.5">
                            <span className="text-sm font-medium text-ink truncate">{a.nickname}</span>
                            {a.isPrimary && <Tag color="gold" className="!text-[10px] !leading-[18px] !mr-0">主</Tag>}
                          </div>
                          <div className="text-xs text-ink-muted mt-0.5">
                            {formatCompact(a.followers)} 粉丝
                          </div>
                          <div className="flex items-center gap-1 mt-1.5">
                            <span style={{ color: st.color === 'success' ? '#10B981' : st.color === 'warning' ? '#F59E0B' : '#EF4444', fontSize: 12 }}>
                              {st.icon}
                            </span>
                            <span className="text-[11px] text-ink-muted">{st.label}</span>
                          </div>
                        </div>
                        <Space direction="vertical" size={4}>
                          {a.status === 'expired' && (
                            <Button size="small" type="link" className="!p-0 !h-auto">重新授权</Button>
                          )}
                          {a.status === 'active' && (
                            <Tooltip title="查看数据">
                              <Button size="small" type="link" className="!p-0 !h-auto">详情</Button>
                            </Tooltip>
                          )}
                        </Space>
                      </div>
                    </Col>
                  );
                })}
                <Col xs={24} md={12} lg={8}>
                  <button
                    type="button"
                    className="w-full h-full min-h-[100px] border-2 border-dashed border-surface-border rounded-lg flex flex-col items-center justify-center gap-1 text-ink-muted hover:border-primary hover:text-primary transition-colors"
                  >
                    <PlusOutlined style={{ fontSize: 24 }} />
                    <span className="text-xs">绑定新{meta.name}账号</span>
                  </button>
                </Col>
              </Row>
            </Card>
          );
        })
      )}
    </div>
  );
}
