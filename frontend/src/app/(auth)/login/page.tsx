'use client';

import React, { useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { Form, Input, Button, Tabs, Checkbox, Divider, message } from 'antd';
import { UserOutlined, LockOutlined, MailOutlined } from '@ant-design/icons';
import Link from 'next/link';
import { login, validateEmail, validatePassword } from '@/lib/auth';
import { useAuthStore } from '@/stores/authStore';

export default function LoginPage() {
  const router = useRouter();
  const params = useSearchParams();
  const { setToken, setUser, refreshUser } = useAuthStore();
  const [tab, setTab] = useState<'password' | 'code'>('password');
  const [loading, setLoading] = useState(false);
  const [agree, setAgree] = useState(false);
  const [form] = Form.useForm();

  const returnTo = params.get('returnTo') || '/dashboard';

  const onSubmit = async (values: { email: string; password?: string; code?: string }) => {
    if (!agree) {
      message.warning('请先勾选同意用户协议');
      return;
    }
    setLoading(true);
    try {
      if (tab === 'password') {
        const tokens = await login({ email: values.email, password: values.password || '' });
        setToken(tokens.accessToken);
      } else {
        // 验证码登录：MVP 直接当作密码登录，便于本地调试
        const tokens = await login({ email: values.email, password: values.code || '' });
        setToken(tokens.accessToken);
      }
      await refreshUser();
      // 兼容：未连后端时也能本地登录（mock user）
      if (!useAuthStore.getState().user) {
        setUser({
          id: 'local-1',
          email: values.email,
          username: values.email.split('@')[0],
          nickname: values.email.split('@')[0],
          role: 'owner',
          tenantId: 'local',
          createdAt: new Date().toISOString(),
        });
        // 同时确保 token 写入 localStorage（即使后端没起来）
        if (typeof window !== 'undefined' && !window.localStorage.getItem('lingbo_token')) {
          window.localStorage.setItem('lingbo_token', 'demo-token');
          setToken('demo-token');
        }
      }
      message.success('登录成功');
      router.replace(returnTo);
    } catch (e) {
      const msg = e instanceof Error ? e.message : '登录失败';
      // 后端连不上时降级为本地登录（脚手架阶段允许）
      if (msg.includes('Network') || msg.includes('timeout') || msg.includes('fetch')) {
        if (typeof window !== 'undefined') {
          window.localStorage.setItem('lingbo_token', 'demo-token');
          setToken('demo-token');
          setUser({
            id: 'local-1',
            email: values.email,
            username: values.email.split('@')[0],
            nickname: values.email.split('@')[0],
            role: 'owner',
            tenantId: 'local',
            createdAt: new Date().toISOString(),
          });
          message.warning('后端未连接，已使用本地模式登录');
          router.replace(returnTo);
        }
      } else {
        message.error(msg);
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex">
      {/* 左侧品牌 */}
      <aside className="hidden lg:flex flex-1 flex-col justify-between p-12 text-white relative overflow-hidden gradient-bg">
        <div className="absolute top-10 right-10 w-72 h-72 rounded-full bg-white/10 blur-3xl" />
        <div className="absolute bottom-20 left-10 w-96 h-96 rounded-full bg-purple-300/20 blur-3xl" />

        <div className="relative z-10">
          <div className="flex items-center gap-3 mb-12">
            <div className="w-11 h-11 rounded-xl bg-white/20 backdrop-blur flex items-center justify-center text-xl font-bold">
              灵
            </div>
            <div>
              <div className="font-bold text-lg">灵播 LingBo</div>
              <div className="text-xs opacity-80">AI 内容运营智能体</div>
            </div>
          </div>

          <h1 className="text-4xl font-bold leading-tight mb-4">
            让一条视频
            <br />
            在 9 个平台
            <br />
            同时爆款
          </h1>
          <p className="text-white/85 text-sm leading-relaxed max-w-md">
            热点发现 · AI 脚本 · 视频生成 · 跨平台一键发布 · 数据复盘。
            从选题到投放，全流程 AI 提效 10 倍。
          </p>

          <div className="mt-10 grid grid-cols-2 gap-4 max-w-md">
            {[
              { k: '10×', v: '内容生产提速' },
              { k: '9', v: '主流平台覆盖' },
              { k: '24/7', v: 'AI 自动值守' },
              { k: '< 1%', v: '账号风控率' },
            ].map((s) => (
              <div key={s.k} className="bg-white/10 backdrop-blur rounded-lg p-3">
                <div className="text-2xl font-bold">{s.k}</div>
                <div className="text-xs opacity-80 mt-0.5">{s.v}</div>
              </div>
            ))}
          </div>
        </div>

        <div className="relative z-10 text-xs opacity-70">© 2026 LingBo. 让创作回归创作。</div>
      </aside>

      {/* 右侧表单 */}
      <main className="flex-1 flex items-center justify-center p-6 bg-white">
        <div className="w-full max-w-sm">
          <div className="lg:hidden mb-6 flex items-center gap-2">
            <div className="w-9 h-9 rounded-lg gradient-bg flex items-center justify-center text-white font-bold">
              灵
            </div>
            <div>
              <div className="font-bold text-ink">灵播 LingBo</div>
              <div className="text-[10px] text-ink-muted">AI 内容运营智能体</div>
            </div>
          </div>

          <h2 className="text-2xl font-bold text-ink mb-1">欢迎回来 👋</h2>
          <p className="text-ink-muted text-sm mb-6">登录继续你的 AI 内容运营之旅</p>

          <Tabs
            activeKey={tab}
            onChange={(k) => setTab(k as 'password' | 'code')}
            items={[
              { key: 'password', label: '密码登录' },
              { key: 'code', label: '验证码登录' },
            ]}
            className="!mb-4"
          />

          <Form
            form={form}
            layout="vertical"
            onFinish={onSubmit}
            initialValues={{ email: '', password: '' }}
            requiredMark={false}
          >
            <Form.Item
              name="email"
              label="邮箱"
              rules={[
                { required: true, message: '请输入邮箱' },
                { validator: (_, v) => (validateEmail(v || '') ? Promise.reject(validateEmail(v || '')) : Promise.resolve()) },
              ]}
            >
              <Input
                size="large"
                prefix={<MailOutlined className="text-ink-subtle" />}
                placeholder="you@example.com"
                autoComplete="email"
              />
            </Form.Item>

            {tab === 'password' ? (
              <Form.Item
                name="password"
                label="密码"
                rules={[
                  { required: true, message: '请输入密码' },
                  {
                    validator: (_, v) =>
                      validatePassword(v || '') ? Promise.reject(validatePassword(v || '')) : Promise.resolve(),
                  },
                ]}
              >
                <Input.Password
                  size="large"
                  prefix={<LockOutlined className="text-ink-subtle" />}
                  placeholder="至少 8 位，含字母和数字"
                  autoComplete="current-password"
                />
              </Form.Item>
            ) : (
              <Form.Item
                name="code"
                label="邮箱验证码"
                rules={[{ required: true, message: '请输入验证码' }, { len: 6, message: '验证码为 6 位' }]}
              >
                <Input
                  size="large"
                  prefix={<UserOutlined className="text-ink-subtle" />}
                  placeholder="6 位数字验证码"
                  maxLength={6}
                  suffix={
                    <Button type="link" size="small">
                      获取验证码
                    </Button>
                  }
                />
              </Form.Item>
            )}

            <div className="flex items-center justify-between text-xs mb-4">
              <Checkbox checked={agree} onChange={(e) => setAgree(e.target.checked)}>
                <span className="text-ink-muted">记住我</span>
              </Checkbox>
              <a className="text-primary hover:underline">忘记密码？</a>
            </div>

            <Form.Item className="!mb-3">
              <Button
                type="primary"
                size="large"
                htmlType="submit"
                block
                loading={loading}
                className="!bg-gradient-to-r !from-[#4F5FE8] !to-[#6E5BE0] !border-none"
                style={{ height: 44, fontWeight: 500 }}
              >
                登录
              </Button>
            </Form.Item>

            <div className="text-center text-xs text-ink-muted">
              还没有账号？
              <Link href="/register" className="text-primary hover:underline ml-1">
                立即注册
              </Link>
            </div>
          </Form>

          <Divider plain className="!text-xs !text-ink-subtle !my-6">
            其他登录方式
          </Divider>

          <div className="flex items-center justify-center gap-3">
            {['微', 'G', 'GH'].map((s, i) => (
              <button
                key={i}
                type="button"
                className="w-11 h-11 border border-surface-border rounded-md flex items-center justify-center text-ink hover:border-primary hover:bg-blue-50/50 transition-colors"
              >
                <span className="text-sm font-semibold">{s}</span>
              </button>
            ))}
          </div>

          <div className="mt-8 text-center text-[11px] text-ink-subtle">
            登录即代表同意 <a className="text-primary">用户协议</a> 和 <a className="text-primary">隐私政策</a>
          </div>
        </div>
      </main>
    </div>
  );
}
