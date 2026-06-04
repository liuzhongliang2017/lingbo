'use client';

import React, { useEffect, useMemo, useState } from 'react';
import { Card, Button, Tag, message, Space, Divider, Alert, Result } from 'antd';
import {
  RocketOutlined,
  HistoryOutlined,
  SettingOutlined,
  EyeOutlined,
  ThunderboltOutlined,
} from '@ant-design/icons';
import { VideoUploader } from '@/components/publish/VideoUploader';
import { PlatformSelector } from '@/components/publish/PlatformSelector';
import { ContentEditor } from '@/components/publish/ContentEditor';
import { SchedulePicker } from '@/components/publish/SchedulePicker';
import { PublishConfirmModal } from '@/components/publish/PublishConfirmModal';
import { PublishStatusBadge } from '@/components/publish/PublishStatusBadge';
import { useAccountStore } from '@/stores/accountStore';
import { useAuthStore } from '@/stores/authStore';
import { createPublishTask } from '@/lib/bilibili';
import type { PlatformAccount } from '@/types/account';
import type { PublishContent, PublishMedia, PublishStatus, PublishTask } from '@/types/publish';

const DEFAULT_CONTENT: PublishContent = {
  title: '',
  body: '',
  hashtags: [],
};

interface LocalPublishRecord {
  id: string;
  media: PublishMedia;
  content: PublishContent;
  accountIds: string[];
  status: PublishStatus;
  createdAt: string;
  errorMessage?: string;
  publishedUrl?: string;
}

export default function PublishPage() {
  const { user } = useAuthStore();
  const { accounts, loading: accountsLoading, fetchAccounts } = useAccountStore();

  const [media, setMedia] = useState<PublishMedia | null>(null);
  const [content, setContent] = useState<PublishContent>(DEFAULT_CONTENT);
  const [selectedAccountIds, setSelectedAccountIds] = useState<string[]>([]);
  const [schedule, setSchedule] = useState<{ type: 'now' | 'scheduled'; scheduledAt?: string }>({
    type: 'now',
  });

  const [confirmOpen, setConfirmOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [lastRecord, setLastRecord] = useState<LocalPublishRecord | null>(null);

  useEffect(() => {
    void fetchAccounts();
  }, [fetchAccounts]);

  const selectedAccounts: PlatformAccount[] = useMemo(
    () => accounts.filter((a) => selectedAccountIds.includes(a.id)),
    [accounts, selectedAccountIds],
  );

  const canSubmit =
    !!media?.url && content.title.trim().length > 0 && selectedAccountIds.length > 0;

  const handleSubmit = async () => {
    if (!canSubmit) {
      message.warning('请上传视频、填写标题，并至少选择一个发布账号');
      return;
    }
    setConfirmOpen(true);
  };

  const handleConfirm = async () => {
    if (!media) return;
    setSubmitting(true);

    // MVP 简化：构造本地记录展示流程
    const targets = selectedAccounts.map((a) => ({
      accountId: a.id,
      platform: a.platform,
      track: a.preferredTrack || 'official_api',
    }));

    try {
      // 尝试调用后端（脚手架阶段允许失败）
      const task: PublishTask = await createPublishTask({
        media,
        content,
        targets,
        scheduleType: schedule.type,
        scheduledAt: schedule.scheduledAt,
      });
      setLastRecord({
        id: task.id,
        media,
        content,
        accountIds: selectedAccountIds,
        status: task.status,
        createdAt: task.createdAt,
      });
      message.success('已提交到发布队列');
    } catch {
      // 后端未启动时：本地模拟
      const id = `local-${Date.now()}`;
      setLastRecord({
        id,
        media,
        content,
        accountIds: selectedAccountIds,
        status: schedule.type === 'now' ? 'queued' : 'queued',
        createdAt: new Date().toISOString(),
      });
      message.warning('后端未连接，已记录到本地任务列表');
    } finally {
      setSubmitting(false);
      setConfirmOpen(false);
      // 模拟进度推进
      setTimeout(() => simulateProgress(idOrLast()), 1200);
    }
  };

  // 取最近一次 id 的辅助
  const idOrLast = () => lastRecord?.id || `local-${Date.now()}`;

  const simulateProgress = (id: string) => {
    const flow: PublishStatus[] = ['queued', 'uploading', 'processing', 'published'];
    let i = 0;
    const tick = () => {
      i += 1;
      if (i >= flow.length) {
        setLastRecord((prev) =>
          prev && prev.id === id
            ? { ...prev, status: 'published', publishedUrl: 'https://www.bilibili.com/video/demo' }
            : prev,
        );
        message.success('发布完成 🎉');
        return;
      }
      setLastRecord((prev) => (prev && prev.id === id ? { ...prev, status: flow[i] } : prev));
      setTimeout(tick, 1500);
    };
    setTimeout(tick, 800);
  };

  return (
    <div className="pb-32">
      {/* 顶部操作栏 */}
      <div className="flex items-center justify-between mb-4">
        <div>
          <h1 className="text-xl font-bold text-ink flex items-center gap-2">
            智能发布助手
            <Tag color="orange" className="!text-xs">
              ⭐ MVP 核心
            </Tag>
          </h1>
          <p className="text-sm text-ink-muted mt-1">
            一份视频，一次配置，<span className="text-primary font-medium">9 平台同步发布</span>。
            MVP 已支持 <b>B 站</b>，其他平台 P2 阶段接入。
          </p>
        </div>
        <Space>
          <Button icon={<HistoryOutlined />}>发布历史</Button>
          <Button icon={<SettingOutlined />}>发布规则</Button>
        </Space>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* 左：视频预览 */}
        <div className="lg:col-span-5">
          <Card
            title={
              <span className="text-base font-semibold">
                <EyeOutlined className="mr-1.5" /> 视频预览
              </span>
            }
            className="soft-card"
            styles={{ body: { padding: 16 } }}
          >
            <VideoUploader value={media} onChange={setMedia} />
            {media && (
              <Alert
                type="info"
                showIcon
                className="!mt-3"
                message="已识别到视频元信息"
                description={
                  <span className="text-xs text-ink-muted">
                    系统将自动优化封面、压缩到 1080P 以适配各平台。
                  </span>
                }
              />
            )}
          </Card>

          <Card
            title="最近发布"
            className="soft-card mt-4"
            styles={{ body: { padding: 16 } }}
          >
            {lastRecord ? (
              <div className="space-y-2">
                <div className="flex items-center gap-2">
                  <PublishStatusBadge status={lastRecord.status} />
                  <span className="text-sm text-ink truncate flex-1">
                    {lastRecord.content.title}
                  </span>
                </div>
                {lastRecord.errorMessage && (
                  <div className="text-xs text-danger">{lastRecord.errorMessage}</div>
                )}
                {lastRecord.publishedUrl && (
                  <a
                    href={lastRecord.publishedUrl}
                    target="_blank"
                    rel="noreferrer"
                    className="text-xs text-primary hover:underline"
                  >
                    查看已发布视频 →
                  </a>
                )}
                {lastRecord.status === 'failed' && (
                  <Button
                    size="small"
                    type="primary"
                    danger
                    onClick={() => simulateProgress(lastRecord.id)}
                  >
                    重新发布
                  </Button>
                )}
              </div>
            ) : (
              <Result
                icon={<ThunderboltOutlined style={{ color: '#9CA3AF' }} />}
                title="还没有发布记录"
                subTitle="完成右侧表单后，点击底部「确认发布」即可创建任务"
                style={{ padding: '20px 0' }}
              />
            )}
          </Card>
        </div>

        {/* 右：表单 */}
        <div className="lg:col-span-7 space-y-4">
          <Card title="1. 选择发布账号" className="soft-card" styles={{ body: { padding: 16 } }}>
            <PlatformSelector
              accounts={accounts}
              selectedIds={selectedAccountIds}
              onChange={setSelectedAccountIds}
              loading={accountsLoading}
            />
          </Card>

          <Card title="2. 编辑发布内容" className="soft-card" styles={{ body: { padding: 16 } }}>
            <ContentEditor value={content} onChange={setContent} />
          </Card>

          <Card title="3. 设置发布时间" className="soft-card" styles={{ body: { padding: 16 } }}>
            <SchedulePicker value={schedule} onChange={setSchedule} />
          </Card>
        </div>
      </div>

      {/* 底部固定操作栏 */}
      <div className="fixed left-[220px] right-0 bottom-0 bg-white border-t border-surface-border z-20 shadow-[0_-4px_12px_rgba(15,23,42,0.04)]">
        <div className="px-6 py-3 flex items-center justify-between">
          <div className="text-sm text-ink-muted">
            <span>已选 {selectedAccountIds.length} 个账号</span>
            <Divider type="vertical" />
            <span>
              {schedule.type === 'now' ? '立即发布' : '定时发布'}
            </span>
            {user && (
              <>
                <Divider type="vertical" />
                <span>发布人：{user.nickname || user.username}</span>
              </>
            )}
          </div>
          <Space>
            <Button size="large" onClick={() => {
              setMedia(null);
              setContent(DEFAULT_CONTENT);
              setSelectedAccountIds([]);
              setSchedule({ type: 'now' });
            }}>
              重置
            </Button>
            <Button
              type="primary"
              size="large"
              icon={<RocketOutlined />}
              onClick={handleSubmit}
              disabled={!canSubmit}
              className="publish-cta"
              style={{ minWidth: 160 }}
            >
              {schedule.type === 'now' ? '确认发布' : '确认排期'}
            </Button>
          </Space>
        </div>
      </div>

      <PublishConfirmModal
        open={confirmOpen}
        onCancel={() => setConfirmOpen(false)}
        onConfirm={handleConfirm}
        loading={submitting}
        media={media}
        content={content}
        selectedAccounts={selectedAccounts}
        scheduleType={schedule.type}
        scheduledAt={schedule.scheduledAt}
      />
    </div>
  );
}
