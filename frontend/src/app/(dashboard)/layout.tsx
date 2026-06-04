'use client';

import React, { useEffect } from 'react';
import { useRouter, usePathname } from 'next/navigation';
import { Sidebar } from '@/components/layout/Sidebar';
import { Header } from '@/components/layout/Header';
import { Breadcrumb } from '@/components/layout/Breadcrumb';
import { useAuthStore } from '@/stores/authStore';

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const { isAuthenticated, isLoading, refreshUser, token } = useAuthStore();

  useEffect(() => {
    // 简单守卫：未登录跳到 /login
    if (typeof window === 'undefined') return;
    const t = window.localStorage.getItem('lingbo_token');
    if (!t && !token) {
      const returnTo = encodeURIComponent(pathname || '/dashboard');
      router.replace(`/login?returnTo=${returnTo}`);
      return;
    }
    if (!isAuthenticated && t) {
      void refreshUser();
    }
    // MVP: 暂时不强制要求后端可用，前端有 token 即认为已登录
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pathname]);

  // 简易骨架
  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center text-ink-muted">
        正在加载工作台…
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-surface">
      <Sidebar />
      <div className="ml-[220px] flex flex-col min-h-screen">
        <Header />
        <Breadcrumb />
        <main className="flex-1 p-6">{children}</main>
      </div>
    </div>
  );
}
