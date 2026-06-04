/**
 * Ant Design 主题配置
 */

import type { ThemeConfig } from 'antd';

export const themeConfig: ThemeConfig = {
  token: {
    // 主色
    colorPrimary: '#1E40AF',
    colorInfo: '#3B82F6',
    colorSuccess: '#10B981',
    colorWarning: '#F59E0B',
    colorError: '#EF4444',

    // 文字
    colorText: '#111827',
    colorTextSecondary: '#6B7280',
    colorTextTertiary: '#9CA3AF',

    // 背景
    colorBgBase: '#FFFFFF',
    colorBgLayout: '#F9FAFB',
    colorBgContainer: '#FFFFFF',

    // 边框
    colorBorder: '#E5E7EB',
    colorBorderSecondary: '#F1F3F6',

    // 圆角
    borderRadius: 6,
    borderRadiusLG: 8,
    borderRadiusSM: 4,

    // 字体
    fontFamily:
      'PingFang SC, system-ui, -apple-system, BlinkMacSystemFont, "Microsoft YaHei", sans-serif',
    fontSize: 14,

    // 控件
    controlHeight: 36,
    controlHeightLG: 44,
  },
  components: {
    Button: {
      primaryShadow: '0 2px 0 rgba(30,64,175,0.06)',
      fontWeight: 500,
    },
    Card: {
      borderRadiusLG: 8,
      paddingLG: 20,
    },
    Menu: {
      itemBorderRadius: 6,
      itemHeight: 40,
    },
    Layout: {
      headerBg: '#FFFFFF',
      headerHeight: 60,
      siderBg: '#FFFFFF',
      bodyBg: '#F9FAFB',
    },
    Tag: {
      borderRadiusSM: 4,
    },
  },
};

/** 强调色 token（用于 CTA 等独立场景） */
export const accentToken = {
  colorPrimary: '#F97316',
};
