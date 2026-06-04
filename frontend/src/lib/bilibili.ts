/**
 * B 站相关 API 调用封装
 *
 * MVP 阶段 B 站是主战场：
 * - OAuth 授权
 * - 分区列表
 * - 视频投稿
 * - 数据回传（播放 / 点赞 / 评论）
 */

import { get, post } from './api';
import type { PlatformAccount } from '@/types/account';
import type {
  PublishContent,
  PublishMedia,
  PublishTask,
  PublishTaskCreateRequest,
  PublishTaskStatusUpdate,
} from '@/types/publish';

const BILI_BASE = '/bilibili';
const PUBLISH_BASE = '/publish';

// ---- OAuth ----

export function buildBilibiliOAuthUrl(redirectUri?: string): string {
  const clientId = process.env.NEXT_PUBLIC_BILIBILI_CLIENT_ID;
  const finalRedirect =
    redirectUri || process.env.NEXT_PUBLIC_BILIBILI_REDIRECT_URI || '';
  const state = Math.random().toString(36).slice(2);
  if (typeof window !== 'undefined') {
    window.sessionStorage.setItem('lingbo_oauth_state', state);
  }
  const params = new URLSearchParams({
    client_id: clientId || '',
    response_type: 'code',
    redirect_uri: finalRedirect,
    state,
  });
  return `https://passport.bilibili.com/oauth2/authorize?${params.toString()}`;
}

// ---- 账号 ----

export async function listBilibiliAccounts(): Promise<PlatformAccount[]> {
  return get<PlatformAccount[]>(`${BILI_BASE}/accounts`);
}

// ---- 分区 ----

export interface BiliPartition {
  tid: number;
  name: string;
  /** 父分区 */
  parent?: { tid: number; name: string };
}

export async function listBilibiliPartitions(): Promise<BiliPartition[]> {
  return get<BiliPartition[]>(`${BILI_BASE}/partitions`);
}

// ---- 发布任务 ----

export async function createPublishTask(
  payload: PublishTaskCreateRequest,
): Promise<PublishTask> {
  return post<PublishTask>(`${PUBLISH_BASE}/tasks`, payload);
}

export async function getPublishTask(taskId: string): Promise<PublishTask> {
  return get<PublishTask>(`${PUBLISH_BASE}/tasks/${taskId}`);
}

export async function retryPublishTask(taskId: string): Promise<PublishTask> {
  return post<PublishTask>(`${PUBLISH_BASE}/tasks/${taskId}/retry`);
}

export async function cancelPublishTask(taskId: string): Promise<PublishTask> {
  return post<PublishTask>(`${PUBLISH_BASE}/tasks/${taskId}/cancel`);
}

// ---- 上传 ----

export interface UploadInitResponse {
  uploadId: string;
  /** 分片上传时使用 */
  chunkSize?: number;
  /** 预签名 PUT URL（单段直传） */
  presignedUrl?: string;
  /** 最终媒体地址 */
  mediaUrl: string;
}

export async function initMediaUpload(
  filename: string,
  size: number,
  mimeType: string,
): Promise<UploadInitResponse> {
  return post<UploadInitResponse>(`${PUBLISH_BASE}/media/upload-init`, {
    filename,
    size,
    mimeType,
  });
}

/**
 * 把浏览器 File 直接 PUT 到预签名 URL。
 * MVP 简化：只支持单段直传，不做分片。
 */
export async function uploadFileDirect(
  presignedUrl: string,
  file: File,
  onProgress?: (pct: number) => void,
): Promise<void> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open('PUT', presignedUrl, true);
    xhr.setRequestHeader('Content-Type', file.type || 'application/octet-stream');
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable && onProgress) {
        onProgress(Math.round((e.loaded / e.total) * 100));
      }
    };
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve();
      } else {
        reject(new Error(`Upload failed: ${xhr.status}`));
      }
    };
    xhr.onerror = () => reject(new Error('Network error during upload'));
    xhr.send(file);
  });
}

// ---- 工具 ----

/**
 * 从 PublishContent 拼出 B 站视频简介（带 # 的话题）
 */
export function renderBilibiliDescription(content: PublishContent): string {
  const parts: string[] = [];
  if (content.body) parts.push(content.body);
  if (content.hashtags.length > 0) {
    parts.push(content.hashtags.map((t) => `#${t}#`).join(' '));
  }
  if (content.mentions && content.mentions.length > 0) {
    parts.push(content.mentions.map((m) => `@${m}`).join(' '));
  }
  return parts.join('\n\n');
}

/**
 * 推断 B 站分区（非常简化的兜底，P1 可由后端做更准确的推断）
 */
export function guessBiliTidFromTitle(title: string): number {
  // 默认生活区
  let tid = 160;
  const lower = title.toLowerCase();
  if (/(游戏|gaming|攻略)/.test(lower)) tid = 17;
  else if (/(科技|数码|测评|tech)/.test(lower)) tid = 188;
  else if (/(美食|吃货|食谱|food)/.test(lower)) tid = 76;
  else if (/(知识|科普|history|历史)/.test(lower)) tid = 201;
  else if (/(运动|健身|体育|sport)/.test(lower)) tid = 235;
  else if (/(动画|动漫|anime)/.test(lower)) tid = 24;
  return tid;
}

export type { PublishContent, PublishMedia, PublishTask, PublishTaskStatusUpdate };
