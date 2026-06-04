'use client';

import React, { useState } from 'react';
import { Card, Button, Tag, Empty, Row, Col, Progress, Space, message, Segmented, Input } from 'antd';
import {
  PlayCircleOutlined,
  ThunderboltOutlined,
  DownloadOutlined,
  EditOutlined,
  ClockCircleOutlined,
} from '@ant-design/icons';

const SCENES = [
  { key: 'opening', label: '开场' },
  { key: 'body', label: '主体' },
  { key: 'ending', label: '结尾' },
];

const STYLES = [
  { value: 'realistic', label: '🎥 写实' },
  { value: 'cartoon', label: '🎨 卡通' },
  { value: 'anime', label: '✨ 二次元' },
  { value: 'cyber', label: '🌃 赛博' },
  { value: 'warm', label: '🌅 温暖' },
];

const MOCK_VIDEOS = [
  { id: 1, title: 'AI 工具能让小白做出爆款视频吗？', duration: 60, status: 'completed', cover: '#4F5FE8' },
  { id: 2, title: '我用了 30 天 AI 写脚本，结果粉丝涨了 10 倍', duration: 90, status: 'completed', cover: '#F97316' },
];

export default function VideoPage() {
  const [prompt, setPrompt] = useState('');
  const [style, setStyle] = useState('realistic');
  const [generating, setGenerating] = useState(false);
  const [progress, setProgress] = useState(0);
  const [videos, setVideos] = useState(MOCK_VIDEOS);

  const handleGenerate = async () => {
    if (!prompt.trim()) {
      message.warning('请先输入画面描述');
      return;
    }
    setGenerating(true);
    setProgress(0);
    // 模拟进度
    const t = setInterval(() => {
      setProgress((p) => {
        if (p >= 100) {
          clearInterval(t);
          return 100;
        }
        return p + 5;
      });
    }, 200);

    await new Promise((r) => setTimeout(r, 4200));
    clearInterval(t);
    setProgress(100);
    setVideos((vs) => [
      {
        id: Date.now(),
        title: prompt.slice(0, 30),
        duration: 60,
        status: 'completed',
        cover: '#1E40AF',
      },
      ...vs,
    ]);
    setGenerating(false);
    message.success('视频生成完成');
    setPrompt('');
  };

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-bold text-ink flex items-center gap-2">
          <PlayCircleOutlined style={{ color: '#1E40AF' }} /> AI 视频生成
          <Tag color="blue" className="!text-xs">BETA</Tag>
        </h1>
        <p className="text-sm text-ink-muted mt-1">文字 / 图片一键生成可发布的短视频</p>
      </div>

      <Row gutter={[16, 16]}>
        <Col xs={24} lg={10}>
          <Card title="配置画面" className="soft-card" styles={{ body: { padding: 18 } }}>
            <div className="space-y-4">
              <div>
                <label className="text-sm font-medium text-ink block mb-1.5">
                  画面描述 <span className="text-danger">*</span>
                </label>
                <Input.TextArea
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  placeholder="例如：年轻白领在咖啡馆里对着电脑工作，阳光洒在键盘上…"
                  autoSize={{ minRows: 4, maxRows: 8 }}
                  maxLength={500}
                  showCount
                />
              </div>

              <div>
                <label className="text-sm font-medium text-ink block mb-1.5">视觉风格</label>
                <Segmented
                  block
                  value={style}
                  onChange={(v) => setStyle(v as string)}
                  options={STYLES}
                />
              </div>

              <div>
                <label className="text-sm font-medium text-ink block mb-1.5">场景分段</label>
                <div className="space-y-2">
                  {SCENES.map((s) => (
                    <div
                      key={s.key}
                      className="border border-surface-border rounded-md p-2 text-sm flex items-center gap-2"
                    >
                      <span className="text-ink-muted">{s.label}</span>
                      <span className="text-ink-subtle text-xs ml-auto">
                        {s.key === 'opening' ? '0:00 - 0:05' : s.key === 'body' ? '0:05 - 0:55' : '0:55 - 1:00'}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {generating && (
                <div>
                  <div className="text-xs text-ink-muted mb-1">生成中… {progress}%</div>
                  <Progress percent={progress} showInfo={false} strokeColor="#1E40AF" />
                </div>
              )}

              <Button
                type="primary"
                size="large"
                block
                icon={<ThunderboltOutlined />}
                loading={generating}
                onClick={handleGenerate}
                className="publish-cta"
                disabled={generating}
              >
                {generating ? '正在生成…' : '开始生成'}
              </Button>

              <div className="text-xs text-ink-muted text-center">
                本次生成将消耗 <b>50</b> 积分
              </div>
            </div>
          </Card>
        </Col>

        <Col xs={24} lg={14}>
          <Card title="我的作品" className="soft-card" styles={{ body: { padding: 18 } }}>
            {videos.length === 0 ? (
              <Empty description="还没有作品" />
            ) : (
              <Row gutter={[12, 12]}>
                {videos.map((v) => (
                  <Col xs={24} sm={12} key={v.id}>
                    <div className="border border-surface-border rounded-lg overflow-hidden hover:shadow-hover transition-shadow">
                      <div
                        className="aspect-video relative"
                        style={{ background: `linear-gradient(135deg, ${v.cover}, ${v.cover}99)` }}
                      >
                        <div className="absolute inset-0 flex items-center justify-center text-white opacity-80">
                          <PlayCircleOutlined style={{ fontSize: 48 }} />
                        </div>
                        <div className="absolute bottom-2 right-2 bg-black/60 text-white text-[10px] px-1.5 py-0.5 rounded">
                          {v.duration}s
                        </div>
                      </div>
                      <div className="p-3">
                        <div className="text-sm text-ink line-clamp-2 h-10">{v.title}</div>
                        <div className="flex items-center gap-2 mt-2">
                          <Tag color="success" className="!text-[10px] !leading-[18px]">已完成</Tag>
                          <span className="text-[10px] text-ink-subtle">
                            <ClockCircleOutlined /> 刚刚
                          </span>
                        </div>
                        <Space className="!mt-2 !w-full" size={4}>
                          <Button size="small" icon={<EditOutlined />}>
                            编辑
                          </Button>
                          <Button size="small" icon={<DownloadOutlined />}>
                            下载
                          </Button>
                          <Button size="small" type="primary" className="!ml-auto">
                            去发布
                          </Button>
                        </Space>
                      </div>
                    </div>
                  </Col>
                ))}
              </Row>
            )}
          </Card>
        </Col>
      </Row>
    </div>
  );
}
