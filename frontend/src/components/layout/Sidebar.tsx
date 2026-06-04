'use client';

import React from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Progress } from 'antd';
import { Logo } from '@/components/common/Logo';
import { cn, formatNumber } from '@/lib/utils';

export interface NavItem {
  key: string;
  label: string;
  icon: string; // emoji 或字符
  href: string;
  badge?: string;
  badgeColor?: 'blue' | 'orange' | 'green' | 'red' | 'gray';
}

export interface NavGroup {
  title?: string;
  items: NavItem[];
}

const NAV_GROUPS: NavGroup[] = [
  {
    title: '主工作台',
    items: [
      { key: 'dashboard', label: '工作台', icon: '📊', href: '/dashboard' },
      { key: 'hotspot', label: '热点雷达', icon: '🔥', href: '/hotspot', badge: 'NEW', badgeColor: 'orange' },
      { key: 'script', label: 'AI 脚本', icon: '✍️', href: '/script' },
      { key: 'video', label: '视频生成', icon: '🎬', href: '/video' },
      {
        key: 'publish',
        label: '智能发布',
        icon: '🚀',
        href: '/publish',
        badge: 'HOT',
        badgeColor: 'blue',
      },
    ],
  },
  {
    title: '数据与资产',
    items: [
      { key: 'analytics', label: '数据看板', icon: '📈', href: '/analytics' },
      { key: 'accounts', label: '账号管理', icon: '👥', href: '/accounts' },
      { key: 'assets', label: '素材库', icon: '📁', href: '/assets' },
      { key: 'calendar', label: '内容日历', icon: '📅', href: '/calendar' },
    ],
  },
  {
    title: '团队',
    items: [
      { key: 'settings', label: '设置', icon: '⚙️', href: '/settings' },
      { key: 'billing', label: '订阅计费', icon: '💎', href: '/billing' },
    ],
  },
];

const BADGE_COLOR: Record<NonNullable<NavItem['badgeColor']>, string> = {
  blue: 'bg-blue-100 text-blue-600',
  orange: 'bg-orange-100 text-orange-600',
  green: 'bg-green-100 text-green-600',
  red: 'bg-red-100 text-red-600',
  gray: 'bg-gray-100 text-gray-600',
};

export function Sidebar() {
  const pathname = usePathname();

  const isActive = (href: string) => pathname === href || pathname?.startsWith(`${href}/`);

  return (
    <aside className="w-[220px] bg-white border-r border-surface-border h-screen fixed left-0 top-0 flex flex-col z-30">
      {/* Logo */}
      <div className="h-[60px] px-5 flex items-center border-b border-gray-100">
        <Logo size="md" />
      </div>

      {/* 导航 */}
      <nav className="flex-1 py-4 overflow-y-auto">
        {NAV_GROUPS.map((group, gi) => (
          <div key={gi} className={gi > 0 ? 'mt-5' : ''}>
            {group.title && (
              <div className="text-[11px] text-ink-subtle font-medium px-5 mb-2 uppercase tracking-wider">
                {group.title}
              </div>
            )}
            {group.items.map((item) => {
              const active = isActive(item.href);
              return (
                <Link
                  key={item.key}
                  href={item.href}
                  className={cn(
                    'flex items-center gap-2.5 px-4 py-2.5 mx-3 my-0.5 rounded-md text-sm transition-colors',
                    active
                      ? 'bg-gradient-to-r from-blue-50 to-purple-50 text-primary font-medium'
                      : 'text-ink-muted hover:bg-gray-50 hover:text-ink',
                  )}
                >
                  <span className="w-[18px] text-center">{item.icon}</span>
                  <span className="flex-1 truncate">{item.label}</span>
                  {item.badge && (
                    <span
                      className={cn(
                        'text-[10px] px-1.5 py-0.5 rounded font-medium',
                        BADGE_COLOR[item.badgeColor || 'gray'],
                      )}
                    >
                      {item.badge}
                    </span>
                  )}
                </Link>
              );
            })}
          </div>
        ))}
      </nav>

      {/* 积分卡 */}
      <SidebarQuotaCard used={2520} total={5000} />
    </aside>
  );
}

function SidebarQuotaCard({ used, total }: { used: number; total: number }) {
  const pct = Math.min(100, Math.round((used / total) * 100));
  return (
    <div className="m-3 p-4 rounded-xl gradient-bg text-white">
      <div className="text-xs opacity-85 mb-1">剩余积分</div>
      <div className="flex items-baseline gap-1">
        <div className="text-2xl font-bold">{formatNumber(total - used)}</div>
        <span className="text-[10px] opacity-80">/ {formatNumber(total)}</span>
      </div>
      <Progress
        percent={pct}
        showInfo={false}
        strokeColor="rgba(255,255,255,0.9)"
        trailColor="rgba(255,255,255,0.2)"
        size="small"
        className="!mt-2 !mb-3"
      />
      <button
        type="button"
        className="w-full text-xs bg-white/20 hover:bg-white/30 backdrop-blur py-1.5 rounded-md transition-colors"
      >
        立即充值 →
      </button>
    </div>
  );
}

export default Sidebar;
