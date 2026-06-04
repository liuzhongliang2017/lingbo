'use client';

import React from 'react';
import { Avatar, Dropdown, Input, Badge } from 'antd';
import {
  BellOutlined,
  SearchOutlined,
  QuestionCircleOutlined,
  LogoutOutlined,
  UserOutlined,
  SettingOutlined,
} from '@ant-design/icons';
import { useAuthStore } from '@/stores/authStore';
import { useRouter } from 'next/navigation';

export function Header() {
  const router = useRouter();
  const { user, logout } = useAuthStore();

  const userMenu = {
    items: [
      {
        key: 'profile',
        icon: <UserOutlined />,
        label: '个人资料',
        onClick: () => router.push('/settings'),
      },
      {
        key: 'settings',
        icon: <SettingOutlined />,
        label: '账号设置',
        onClick: () => router.push('/settings'),
      },
      { type: 'divider' as const },
      {
        key: 'logout',
        icon: <LogoutOutlined />,
        label: '退出登录',
        danger: true,
        onClick: () => logout(),
      },
    ],
  };

  return (
    <header className="h-[60px] bg-white border-b border-surface-border sticky top-0 z-20 px-6 flex items-center gap-4">
      <div className="flex-1 max-w-md">
        <Input
          prefix={<SearchOutlined className="text-ink-subtle" />}
          placeholder="搜索热点、脚本、账号…"
          allowClear
          className="rounded-md"
        />
      </div>

      <div className="ml-auto flex items-center gap-2">
        <button
          type="button"
          className="w-9 h-9 rounded-md hover:bg-gray-100 flex items-center justify-center text-ink-muted transition-colors"
          aria-label="帮助"
        >
          <QuestionCircleOutlined style={{ fontSize: 18 }} />
        </button>

        <button
          type="button"
          className="w-9 h-9 rounded-md hover:bg-gray-100 flex items-center justify-center text-ink-muted relative transition-colors"
          aria-label="通知"
        >
          <Badge count={3} size="small" offset={[2, -2]}>
            <BellOutlined style={{ fontSize: 18 }} />
          </Badge>
        </button>

        <div className="w-px h-5 bg-gray-200 mx-1" />

        <Dropdown menu={userMenu} trigger={['click']} placement="bottomRight">
          <div className="flex items-center gap-2 cursor-pointer px-2 py-1 rounded-md hover:bg-gray-50 transition-colors">
            <Avatar
              size={32}
              src={user?.avatarUrl}
              style={{ background: '#1E40AF' }}
            >
              {user?.nickname?.[0] || user?.username?.[0] || 'U'}
            </Avatar>
            <div className="hidden sm:block leading-tight">
              <div className="text-sm font-medium text-ink">
                {user?.nickname || user?.username || '未登录'}
              </div>
              <div className="text-[11px] text-ink-muted">
                {user?.email || '点击登录'}
              </div>
            </div>
          </div>
        </Dropdown>
      </div>
    </header>
  );
}

export default Header;
