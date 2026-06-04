/**
 * 发布任务相关类型
 */

import type { Platform, PublishTrack } from './account';

export type PublishStatus =
  | 'draft' // 草稿
  | 'queued' // 已入队
  | 'uploading' // 正在上传
  | 'processing' // 平台处理中
  | 'awaiting_human' // 等待人工确认
  | 'published' // 已发布
  | 'failed' // 失败
  | 'cancelled'; // 已取消

export type ScheduleType = 'now' | 'scheduled';

export interface PublishMedia {
  /** OSS / CDN 上的视频地址 */
  url: string;
  /** 缩略图 */
  coverUrl?: string;
  /** 时长（秒） */
  duration: number;
  /** 文件大小（字节） */
  size: number;
  /** MIME */
  mimeType: string;
  /** 原始文件名 */
  filename: string;
}

export interface PublishContent {
  /** 标题 */
  title: string;
  /** 正文 / 文案 */
  body?: string;
  /** 话题标签（不含 #） */
  hashtags: string[];
  /** @ 提及 */
  mentions?: string[];
  /** 平台特定的扩展（B 站分区、抖音 POI 等） */
  extras?: Record<string, unknown>;
}

export interface PublishTarget {
  accountId: string;
  platform: Platform;
  track: PublishTrack;
}

export interface PublishTask {
  id: string;
  tenantId: string;
  createdBy: string;
  status: PublishStatus;
  media: PublishMedia;
  content: PublishContent;
  targets: PublishTarget[];
  scheduleType: ScheduleType;
  /** ISO 时间戳 */
  scheduledAt?: string;
  /** 平台回执的发布 URL */
  publishedUrls?: Partial<Record<Platform, string>>;
  /** 错误信息（status=failed 时） */
  errorMessage?: string;
  /** 重试次数 */
  retryCount: number;
  createdAt: string;
  updatedAt: string;
}

export interface PublishTaskCreateRequest {
  media: PublishMedia;
  content: PublishContent;
  targets: PublishTarget[];
  scheduleType: ScheduleType;
  scheduledAt?: string;
}

export interface PublishTaskStatusUpdate {
  taskId: string;
  status: PublishStatus;
  platform?: Platform;
  publishedUrl?: string;
  errorMessage?: string;
  progress?: number; // 0-100
}
