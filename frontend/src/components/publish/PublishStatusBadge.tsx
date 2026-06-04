'use client';

import React from 'react';
import { Tag } from 'antd';
import {
  CheckCircleOutlined,
  ClockCircleOutlined,
  CloseCircleOutlined,
  LoadingOutlined,
  PauseCircleOutlined,
  EditOutlined,
  CloudUploadOutlined,
} from '@ant-design/icons';
import type { PublishStatus } from '@/types/publish';

const STATUS_MAP: Record<
  PublishStatus,
  { label: string; color: string; icon: React.ReactNode; bg: string }
> = {
  draft: {
    label: '草稿',
    color: '#6B7280',
    icon: <EditOutlined />,
    bg: '#F1F3F6',
  },
  queued: {
    label: '排队中',
    color: '#3B82F6',
    icon: <ClockCircleOutlined />,
    bg: '#EEF1FF',
  },
  uploading: {
    label: '上传中',
    color: '#1E40AF',
    icon: <CloudUploadOutlined />,
    bg: '#DBEAFE',
  },
  processing: {
    label: '处理中',
    color: '#1E40AF',
    icon: <LoadingOutlined />,
    bg: '#DBEAFE',
  },
  awaiting_human: {
    label: '待人工确认',
    color: '#F59E0B',
    icon: <PauseCircleOutlined />,
    bg: '#FFF5E0',
  },
  published: {
    label: '已发布',
    color: '#10B981',
    icon: <CheckCircleOutlined />,
    bg: '#E6F7EF',
  },
  failed: {
    label: '失败',
    color: '#EF4444',
    icon: <CloseCircleOutlined />,
    bg: '#FCE8E8',
  },
  cancelled: {
    label: '已取消',
    color: '#6B7280',
    icon: <CloseCircleOutlined />,
    bg: '#F1F3F6',
  },
};

interface PublishStatusBadgeProps {
  status: PublishStatus;
  size?: 'sm' | 'md';
}

export function PublishStatusBadge({ status, size = 'md' }: PublishStatusBadgeProps) {
  const cfg = STATUS_MAP[status];
  return (
    <span
      className="inline-flex items-center gap-1 font-medium rounded"
      style={{
        background: cfg.bg,
        color: cfg.color,
        padding: size === 'sm' ? '1px 7px' : '2px 10px',
        fontSize: size === 'sm' ? 11 : 12,
      }}
    >
      <span style={{ fontSize: size === 'sm' ? 10 : 12 }}>{cfg.icon}</span>
      {cfg.label}
    </span>
  );
}

export default PublishStatusBadge;
