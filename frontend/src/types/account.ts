/**
 * 平台账号相关类型
 */

export type Platform =
  | 'bilibili'
  | 'douyin'
  | 'xiaohongshu'
  | 'weibo'
  | 'zhihu'
  | 'kuaishou';

export type AccountStatus = 'active' | 'expired' | 'banned' | 'pending_oauth';

export type PublishTrack = 'official_api' | 'browser_agent' | 'cloud_phone';

export interface PlatformAccount {
  id: string;
  platform: Platform;
  nickname: string;
  avatarUrl?: string;
  /** 平台内部的 uid / openid 等 */
  externalId: string;
  /** 是否为当前租户的"主账号" */
  isPrimary: boolean;
  status: AccountStatus;
  /** 粉丝数 */
  followers: number;
  /** 计划发布的轨道（由后端根据平台自动选择） */
  preferredTrack?: PublishTrack;
  /** 平台特定的扩展属性（B 站分区、微博超话等） */
  extras?: Record<string, unknown>;
  /** OAuth token 过期时间（ISO） */
  tokenExpiresAt?: string;
  createdAt: string;
  updatedAt: string;
}

export interface PlatformMeta {
  key: Platform;
  name: string;
  /** 用于 logo 字母显示（单字符） */
  short: string;
  /** 主题色 */
  color: string;
  /** MVP 是否启用 */
  enabled: boolean;
  /** 适合的内容类型提示 */
  hint?: string;
  track: PublishTrack;
}

export const PLATFORM_META: Record<Platform, PlatformMeta> = {
  bilibili: {
    key: 'bilibili',
    name: 'B 站',
    short: 'B',
    color: '#00AEEC',
    enabled: true,
    hint: '年轻化、有梗、有观点',
    track: 'official_api',
  },
  douyin: {
    key: 'douyin',
    name: '抖音',
    short: '抖',
    color: '#000000',
    enabled: false,
    hint: '前 3 秒抓眼球',
    track: 'browser_agent',
  },
  xiaohongshu: {
    key: 'xiaohongshu',
    name: '小红书',
    short: '红',
    color: '#FF2442',
    enabled: false,
    hint: '图文 + 标题党',
    track: 'cloud_phone',
  },
  weibo: {
    key: 'weibo',
    name: '微博',
    short: '微',
    color: '#E6162D',
    enabled: false,
    hint: '话题 + 互动',
    track: 'official_api',
  },
  zhihu: {
    key: 'zhihu',
    name: '知乎',
    short: '知',
    color: '#0084FF',
    enabled: false,
    hint: '深度 + 干货',
    track: 'official_api',
  },
  kuaishou: {
    key: 'kuaishou',
    name: '快手',
    short: '快',
    color: '#FF6600',
    enabled: false,
    hint: '下沉 + 真实',
    track: 'browser_agent',
  },
};
