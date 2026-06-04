'use client';

import React from 'react';
import { usePathname } from 'next/navigation';
import { Breadcrumb as AntdBreadcrumb } from 'antd';
import { HomeOutlined } from '@ant-design/icons';

const LABEL_MAP: Record<string, string> = {
  dashboard: '工作台',
  hotspot: '热点雷达',
  script: 'AI 脚本',
  video: '视频生成',
  publish: '智能发布',
  accounts: '账号管理',
  analytics: '数据看板',
  settings: '设置',
  billing: '订阅计费',
  assets: '素材库',
  calendar: '内容日历',
};

export function Breadcrumb() {
  const pathname = usePathname();
  const segments = pathname?.split('/').filter(Boolean) || [];

  const items = [
    {
      title: (
        <a href="/dashboard">
          <HomeOutlined /> 首页
        </a>
      ),
    },
    ...segments.map((seg, idx) => {
      const href = '/' + segments.slice(0, idx + 1).join('/');
      const isLast = idx === segments.length - 1;
      return {
        title: isLast ? (
          <span className="text-ink">{LABEL_MAP[seg] || seg}</span>
        ) : (
          <a href={href}>{LABEL_MAP[seg] || seg}</a>
        ),
      };
    }),
  ];

  if (segments.length === 0) return null;

  return (
    <div className="px-6 py-3 bg-white border-b border-surface-border">
      <AntdBreadcrumb items={items} />
    </div>
  );
}

export default Breadcrumb;
