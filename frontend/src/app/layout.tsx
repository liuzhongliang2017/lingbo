import React from 'react';
import type { Metadata } from 'next';
import { ConfigProvider, App as AntdApp } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import { AntdRegistry } from '@ant-design/nextjs-registry';
import { themeConfig } from '@/styles/theme';
import '@/styles/globals.css';

export const metadata: Metadata = {
  title: '灵播 LingBo — AI 内容运营智能体',
  description: '让一条视频在 9 个平台同时爆款。热点发现 · AI 脚本 · 视频生成 · 跨平台一键发布',
  icons: {
    icon: '/favicon.ico',
  },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body>
        <AntdRegistry>
          <ConfigProvider theme={themeConfig} locale={zhCN}>
            <AntdApp>{children}</AntdApp>
          </ConfigProvider>
        </AntdRegistry>
      </body>
    </html>
  );
}
