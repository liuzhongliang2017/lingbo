'use client';

import React from 'react';
import { Card, Form, Input, Button, Switch, Select, Tabs, Avatar, Space, message, Divider } from 'antd';
import { UserOutlined, LockOutlined, BellOutlined, TeamOutlined, SafetyOutlined } from '@ant-design/icons';
import { useAuthStore } from '@/stores/authStore';

export default function SettingsPage() {
  const { user } = useAuthStore();
  const [form] = Form.useForm();

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-bold text-ink">设置</h1>
        <p className="text-sm text-ink-muted mt-1">管理你的账号、团队、通知</p>
      </div>

      <Card className="soft-card">
        <Tabs
          defaultActiveKey="profile"
          items={[
            {
              key: 'profile',
              label: (
                <span>
                  <UserOutlined /> 个人资料
                </span>
              ),
              children: (
                <div className="max-w-2xl py-2">
                  <div className="flex items-center gap-4 mb-6">
                    <Avatar
                      size={72}
                      src={user?.avatarUrl}
                      style={{ background: '#1E40AF', fontSize: 28 }}
                    >
                      {user?.nickname?.[0] || 'U'}
                    </Avatar>
                    <div>
                      <div className="text-sm text-ink-muted">头像</div>
                      <Space className="!mt-2">
                        <Button>上传新头像</Button>
                        <Button type="text">移除</Button>
                      </Space>
                    </div>
                  </div>
                  <Form
                    form={form}
                    layout="vertical"
                    initialValues={{
                      nickname: user?.nickname || '',
                      email: user?.email || '',
                      bio: 'AI 内容创作者 / 探索高效创作流程',
                    }}
                    onFinish={() => message.success('保存成功')}
                  >
                    <Form.Item label="昵称" name="nickname" rules={[{ required: true }]}>
                      <Input size="large" />
                    </Form.Item>
                    <Form.Item label="邮箱" name="email">
                      <Input size="large" disabled />
                    </Form.Item>
                    <Form.Item label="个人简介" name="bio">
                      <Input.TextArea autoSize={{ minRows: 3, maxRows: 5 }} maxLength={200} showCount />
                    </Form.Item>
                    <Button type="primary" size="large" htmlType="submit">
                      保存修改
                    </Button>
                  </Form>
                </div>
              ),
            },
            {
              key: 'security',
              label: (
                <span>
                  <LockOutlined /> 安全
                </span>
              ),
              children: (
                <div className="max-w-2xl py-2 space-y-4">
                  <Card type="inner" title="修改密码">
                    <Form layout="vertical" onFinish={() => message.success('密码已更新')}>
                      <Form.Item label="当前密码" name="current" rules={[{ required: true }]}>
                        <Input.Password size="large" />
                      </Form.Item>
                      <Form.Item label="新密码" name="newPwd" rules={[{ required: true, min: 8 }]}>
                        <Input.Password size="large" />
                      </Form.Item>
                      <Form.Item label="确认新密码" name="confirm" dependencies={['newPwd']} rules={[{ required: true }]}>
                        <Input.Password size="large" />
                      </Form.Item>
                      <Button type="primary" htmlType="submit">更新密码</Button>
                    </Form>
                  </Card>
                  <Card type="inner" title="两步验证">
                    <div className="flex items-center justify-between">
                      <div>
                        <div className="text-sm text-ink">启用两步验证</div>
                        <div className="text-xs text-ink-muted mt-1">登录时除密码外，还需要手机验证码</div>
                      </div>
                      <Switch />
                    </div>
                  </Card>
                </div>
              ),
            },
            {
              key: 'notifications',
              label: (
                <span>
                  <BellOutlined /> 通知
                </span>
              ),
              children: (
                <div className="max-w-2xl py-2 space-y-3">
                  {[
                    { label: '发布完成通知', desc: '视频成功发布后邮件提醒' },
                    { label: '热点速报', desc: '订阅的话题有重大热点时提醒' },
                    { label: '评论互动', desc: '作品收到新评论时通知' },
                    { label: '周报', desc: '每周一发送上周数据报告' },
                  ].map((n) => (
                    <Card key={n.label} type="inner" className="!mb-2">
                      <div className="flex items-center justify-between">
                        <div>
                          <div className="text-sm text-ink">{n.label}</div>
                          <div className="text-xs text-ink-muted mt-0.5">{n.desc}</div>
                        </div>
                        <Switch defaultChecked={n.label !== '热点速报'} />
                      </div>
                    </Card>
                  ))}
                </div>
              ),
            },
            {
              key: 'team',
              label: (
                <span>
                  <TeamOutlined /> 团队
                </span>
              ),
              children: (
                <div className="max-w-2xl py-2 space-y-3">
                  <Card type="inner">
                    <div className="flex items-center justify-between">
                      <div>
                        <div className="text-sm font-medium text-ink">当前团队</div>
                        <div className="text-xs text-ink-muted mt-1">MVP 暂不开放多团队</div>
                      </div>
                      <Button>升级团队版</Button>
                    </div>
                  </Card>
                </div>
              ),
            },
            {
              key: 'compliance',
              label: (
                <span>
                  <SafetyOutlined /> 合规
                </span>
              ),
              children: (
                <div className="max-w-2xl py-2">
                  <Card type="inner">
                    <h3 className="font-semibold text-ink mb-2">内容合规设置</h3>
                    <p className="text-xs text-ink-muted mb-3">
                      灵播发布前会按平台规则进行内容预审。以下为可配置的辅助规则：
                    </p>
                    {[
                      { label: '医疗健康类内容预审', desc: '涉及医疗、药品、保健品的内容必须人工确认' },
                      { label: '财经金融类内容预审', desc: '涉及股票、基金、加密货币的内容必须人工确认' },
                      { label: '教育招生类内容预审', desc: '涉及 K12 培训、招生的内容必须人工确认' },
                      { label: '政治敏感词过滤', desc: '匹配到政治敏感词时自动拦截' },
                    ].map((c) => (
                      <div key={c.label} className="py-2 flex items-center justify-between border-b border-surface-border last:border-0">
                        <div>
                          <div className="text-sm text-ink">{c.label}</div>
                          <div className="text-xs text-ink-muted mt-0.5">{c.desc}</div>
                        </div>
                        <Switch defaultChecked />
                      </div>
                    ))}
                  </Card>
                </div>
              ),
            },
          ]}
        />
      </Card>
    </div>
  );
}
