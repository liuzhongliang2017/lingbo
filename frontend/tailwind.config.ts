import type { Config } from 'tailwindcss';

const config: Config = {
  content: [
    './src/app/**/*.{js,ts,jsx,tsx,mdx}',
    './src/components/**/*.{js,ts,jsx,tsx,mdx}',
    './src/pages/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  // 避免与 antd 冲突：关闭 preflight，必要时再开
  corePlugins: {
    preflight: false,
  },
  theme: {
    extend: {
      colors: {
        // 设计规范主色
        primary: {
          DEFAULT: '#1E40AF',
          light: '#3B82F6',
          dark: '#1E3A8A',
          50: '#EFF6FF',
          100: '#DBEAFE',
          500: '#3B82F6',
          600: '#1E40AF',
          700: '#1E3A8A',
        },
        accent: {
          DEFAULT: '#F97316',
          light: '#FB923C',
          dark: '#EA580C',
        },
        ink: {
          DEFAULT: '#111827',
          muted: '#6B7280',
          subtle: '#9CA3AF',
        },
        surface: {
          DEFAULT: '#F9FAFB',
          card: '#FFFFFF',
          border: '#E5E7EB',
        },
        success: '#10B981',
        warning: '#F59E0B',
        danger: '#EF4444',
        // 平台色
        bilibili: '#00AEEC',
        douyin: '#000000',
        xiaohongshu: '#FF2442',
        weibo: '#E6162D',
        zhihu: '#0084FF',
        kuaishou: '#FF6600',
      },
      fontFamily: {
        sans: [
          'PingFang SC',
          'system-ui',
          '-apple-system',
          'BlinkMacSystemFont',
          'Microsoft YaHei',
          'sans-serif',
        ],
      },
      borderRadius: {
        DEFAULT: '6px',
        card: '8px',
        lg: '12px',
      },
      boxShadow: {
        card: '0 1px 2px 0 rgba(0,0,0,0.04), 0 1px 3px 0 rgba(0,0,0,0.06)',
        hover: '0 4px 12px rgba(15,23,42,0.08)',
        publish: '0 8px 20px rgba(249,115,22,0.35)',
      },
    },
  },
  plugins: [],
};

export default config;
