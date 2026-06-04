'use client';

import React, { useState } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { Form, Input, Button, message } from 'antd';
import { MailOutlined, LockOutlined, UserOutlined, GiftOutlined } from '@ant-design/icons';
import { register, validateEmail, validatePassword } from '@/lib/auth';
import { useAuthStore } from '@/stores/authStore';

export default function RegisterPage() {
  const router = useRouter();
  const { setToken, setUser } = useAuthStore();
  const [loading, setLoading] = useState(false);
  const [form] = Form.useForm();

  const onSubmit = async (values: {
    email: string;
    username: string;
    password: string;
    inviteCode?: string;
  }) => {
    setLoading(true);
    try {
      const tokens = await register(values);
      setToken(tokens.accessToken);
      setUser({
        id: 'new-user',
        email: values.email,
        username: values.username,
        nickname: values.username,
        role: 'owner',
        tenantId: 'local',
        createdAt: new Date().toISOString(),
      });
      message.success('注册成功！');
      router.replace('/dashboard');
    } catch (e) {
      const msg = e instanceof Error ? e.message : '注册失败';
      // 后端未启动时降级
      if (msg.includes('Network') || msg.includes('timeout')) {
        if (typeof window !== 'undefined') {
          window.localStorage.setItem('lingbo_token', 'demo-token');
          setToken('demo-token');
          setUser({
            id: 'new-user',
            email: values.email,
            username: values.username,
            nickname: values.username,
            role: 'owner',
            tenantId: 'local',
            createdAt: new Date().toISOString(),
          });
          message.warning('后端未连接，已使用本地模式注册');
          router.replace('/dashboard');
        }
      } else {
        message.error(msg);
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-surface p-6">
      <div className="w-full max-w-md">
        <div className="text-center mb-6">
          <div className="inline-flex items-center gap-2 mb-3">
            <div className="w-10 h-10 rounded-xl gradient-bg flex items-center justify-center text-white font-bold text-lg">
              灵
            </div>
            <div className="text-left leading-tight">
              <div className="font-bold text-ink">灵播 LingBo</div>
              <div className="text-[10px] text-ink-muted">AI 内容运营智能体</div>
            </div>
          </div>
          <h2 className="text-2xl font-bold text-ink mb-1">创建账号</h2>
          <p className="text-ink-muted text-sm">注册即送 1000 积分，开启 AI 之旅</p>
        </div>

        <div className="bg-white rounded-xl border border-surface-border shadow-card p-6">
          <Form
            form={form}
            layout="vertical"
            onFinish={onSubmit}
            initialValues={{ email: '', username: '', password: '', inviteCode: '' }}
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
              />
            </Form.Item>

            <Form.Item
              name="username"
              label="用户名"
              rules={[
                { required: true, message: '请输入用户名' },
                { min: 2, max: 20, message: '用户名 2-20 字符' },
                { pattern: /^[a-zA-Z0-9_]+$/, message: '仅支持字母数字下划线' },
              ]}
            >
              <Input
                size="large"
                prefix={<UserOutlined className="text-ink-subtle" />}
                placeholder="字母 / 数字 / 下划线"
              />
            </Form.Item>

            <Form.Item
              name="password"
              label="密码"
              rules={[
                { required: true, message: '请输入密码' },
                { validator: (_, v) => (validatePassword(v || '') ? Promise.reject(validatePassword(v || '')) : Promise.resolve()) },
              ]}
            >
              <Input.Password
                size="large"
                prefix={<LockOutlined className="text-ink-subtle" />}
                placeholder="至少 8 位，含字母和数字"
              />
            </Form.Item>

            <Form.Item name="inviteCode" label="邀请码（可选）">
              <Input
                size="large"
                prefix={<GiftOutlined className="text-ink-subtle" />}
                placeholder="有邀请码可额外获得 500 积分"
              />
            </Form.Item>

            <Form.Item className="!mb-2">
              <Button
                type="primary"
                size="large"
                htmlType="submit"
                block
                loading={loading}
                className="!bg-gradient-to-r !from-[#4F5FE8] !to-[#6E5BE0] !border-none"
                style={{ height: 44, fontWeight: 500 }}
              >
                创建账号
              </Button>
            </Form.Item>

            <div className="text-center text-xs text-ink-muted">
              已有账号？
              <Link href="/login" className="text-primary hover:underline ml-1">
                直接登录
              </Link>
            </div>
          </Form>
        </div>

        <div className="text-center text-[11px] text-ink-subtle mt-4">
          注册即代表同意 <a className="text-primary">用户协议</a> 和 <a className="text-primary">隐私政策</a>
        </div>
      </div>
    </div>
  );
}
