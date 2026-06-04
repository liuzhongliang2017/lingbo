'use client';

import React from 'react';
import { Modal, Button, Tag, Divider, Alert } from 'antd';
import {
  RocketOutlined,
  ClockCircleOutlined,
  CheckCircleOutlined,
  ExclamationCircleOutlined,
} from '@ant-design/icons';
import dayjs from 'dayjs';
import type { Platform, PlatformAccount } from '@/types/account';
import type { PublishContent, ScheduleType, PublishMedia } from '@/types/publish';
import { PLATFORM_META } from '@/types/account';

interface PublishConfirmModalProps {
  open: boolean;
  onCancel: () => void;
  onConfirm: () => void;
  loading?: boolean;
  media: PublishMedia | null;
  content: PublishContent;
  selectedAccounts: PlatformAccount[];
  scheduleType: ScheduleType;
  scheduledAt?: string;
}

export function PublishConfirmModal({
  open,
  onCancel,
  onConfirm,
  loading = false,
  media,
  content,
  selectedAccounts,
  scheduleType,
  scheduledAt,
}: PublishConfirmModalProps) {
  const isValid = !!media?.url && content.title.trim().length > 0 && selectedAccounts.length > 0;

  const groupedAccounts = selectedAccounts.reduce<Record<Platform, PlatformAccount[]>>(
    (acc, a) => {
      (acc[a.platform] = acc[a.platform] || []).push(a);
      return acc;
    },
    {} as Record<Platform, PlatformAccount[]>,
  );

  return (
    <Modal
      title={
        <div className="flex items-center gap-2">
          <RocketOutlined style={{ color: '#F97316' }} />
          <span>确认发布</span>
        </div>
      }
      open={open}
      onCancel={onCancel}
      width={560}
      footer={null}
      destroyOnClose
    >
      {!isValid && (
        <Alert
          type="warning"
          showIcon
          icon={<ExclamationCircleOutlined />}
          message="发布信息不完整"
          description={
            <ul className="!pl-4 !mt-1 text-xs">
              {!media?.url && <li>请先上传视频</li>}
              {content.title.trim().length === 0 && <li>请填写标题</li>}
              {selectedAccounts.length === 0 && <li>请选择至少一个发布账号</li>}
            </ul>
          }
          className="!mb-3"
        />
      )}

      <div className="space-y-4 text-sm">
        {/* 视频 */}
        <div>
          <div className="text-ink-muted text-xs mb-1">视频</div>
          <div className="p-2 bg-surface rounded-md flex items-center gap-2">
            <span className="w-8 h-8 rounded gradient-bg flex items-center justify-center text-white text-xs">
              视
            </span>
            <div className="flex-1 min-w-0">
              <div className="truncate text-ink">{media?.filename || '未上传'}</div>
              <div className="text-xs text-ink-muted">
                {media ? `${(media.size / 1024 / 1024).toFixed(1)} MB` : '-'}
              </div>
            </div>
            {media?.url && <CheckCircleOutlined style={{ color: '#10B981' }} />}
          </div>
        </div>

        {/* 标题 / 文案 */}
        <div>
          <div className="text-ink-muted text-xs mb-1">标题</div>
          <div className="p-2 bg-surface rounded-md text-ink">
            {content.title || <span className="text-ink-subtle">未填写</span>}
          </div>
          {content.body && (
            <>
              <div className="text-ink-muted text-xs mb-1 mt-2">文案</div>
              <div className="p-2 bg-surface rounded-md text-ink whitespace-pre-wrap text-xs max-h-32 overflow-y-auto">
                {content.body}
              </div>
            </>
          )}
          {content.hashtags.length > 0 && (
            <div className="mt-2 flex flex-wrap gap-1">
              {content.hashtags.map((t) => (
                <Tag key={t} color="blue" className="!text-xs">
                  #{t}
                </Tag>
              ))}
            </div>
          )}
        </div>

        <Divider className="!my-3" />

        {/* 平台账号 */}
        <div>
          <div className="text-ink-muted text-xs mb-1.5">
            目标账号 <span className="text-ink">({selectedAccounts.length})</span>
          </div>
          {Object.keys(groupedAccounts).length === 0 ? (
            <div className="text-ink-subtle text-xs">未选择</div>
          ) : (
            <div className="space-y-2">
              {Object.entries(groupedAccounts).map(([p, accs]) => {
                const meta = PLATFORM_META[p as Platform];
                return (
                  <div key={p} className="flex items-center gap-2 text-xs">
                    <span
                      className="w-5 h-5 rounded text-white text-[10px] font-bold inline-flex items-center justify-center"
                      style={{ background: meta.color }}
                    >
                      {meta.short}
                    </span>
                    <span className="text-ink-muted">{meta.name}</span>
                    <span className="text-ink">{accs.map((a) => a.nickname).join('、')}</span>
                    <Tag className="!text-[10px] !leading-[18px] !ml-auto">
                      {meta.track === 'official_api'
                        ? '官方 API'
                        : meta.track === 'browser_agent'
                          ? '浏览器'
                          : '云手机'}
                    </Tag>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        <Divider className="!my-3" />

        {/* 时间 */}
        <div className="flex items-center gap-2">
          <ClockCircleOutlined style={{ color: '#1E40AF' }} />
          {scheduleType === 'now' ? (
            <span className="text-ink">立即发布（提交后 1–3 分钟内）</span>
          ) : (
            <span className="text-ink">
              定时发布 · {scheduledAt ? dayjs(scheduledAt).format('YYYY-MM-DD HH:mm') : '未设置'}
            </span>
          )}
        </div>

        {/* 合规提示 */}
        <Alert
          type="info"
          showIcon
          message="合规提示"
          description={
            <span className="text-xs text-ink-muted">
              发布前请确认内容符合各平台社区规范。
              涉及医疗、金融、教育等专业领域的内容需要平台额外资质。
            </span>
          }
        />
      </div>

      <div className="mt-5 flex items-center justify-end gap-2">
        <Button onClick={onCancel} disabled={loading}>
          再检查一下
        </Button>
        <Button
          type="primary"
          className="publish-cta"
          size="large"
          onClick={onConfirm}
          loading={loading}
          disabled={!isValid}
          icon={<RocketOutlined />}
        >
          {scheduleType === 'now' ? '确认发布' : '确认排期'}
        </Button>
      </div>
    </Modal>
  );
}

export default PublishConfirmModal;
