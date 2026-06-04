'use client';

import React, { useState } from 'react';
import { Input, Select, Tag, Tooltip } from 'antd';
import { ThunderboltOutlined, StarOutlined } from '@ant-design/icons';
import type { PublishContent } from '@/types/publish';

const { TextArea } = Input;

interface ContentEditorProps {
  value: PublishContent;
  onChange: (v: PublishContent) => void;
  /** 标题最大长度 */
  titleMaxLength?: number;
  /** 正文最大长度 */
  bodyMaxLength?: number;
}

const TITLE_PRESETS = [
  { label: '🔥 爆款', title: '90% 的人都不知道！{topic}背后的真相', desc: '制造悬念+对比+数据' },
  { label: '📚 干货', title: '一文读懂{topic}，建议收藏', desc: '列表式+总结+收藏引导' },
  { label: '💡 观点', title: '{topic}这件事，我想说几句', desc: '观点型+互动' },
  { label: '❓ 提问', title: '{topic}到底是好是坏？', desc: '争议性+评论引导' },
];

const HASHTAG_SUGGESTIONS = [
  '知识分享',
  '干货分享',
  'AI 工具',
  'B站好内容',
  '宝藏up主',
  '成长',
  '生活方式',
  '好物种草',
  '测评',
  '教程',
];

export function ContentEditor({
  value,
  onChange,
  titleMaxLength = 80,
  bodyMaxLength = 2000,
}: ContentEditorProps) {
  const [tagInput, setTagInput] = useState('');

  const setTitle = (title: string) => onChange({ ...value, title });
  const setBody = (body: string) => onChange({ ...value, body });

  const addHashtag = (tag: string) => {
    const t = tag.trim().replace(/^#+/, '');
    if (!t) return;
    if (value.hashtags.includes(t)) return;
    if (value.hashtags.length >= 10) return;
    onChange({ ...value, hashtags: [...value.hashtags, t] });
    setTagInput('');
  };

  const removeHashtag = (tag: string) => {
    onChange({ ...value, hashtags: value.hashtags.filter((t) => t !== tag) });
  };

  const applyPreset = (title: string) => {
    onChange({ ...value, title });
  };

  return (
    <div className="space-y-4">
      {/* 标题 */}
      <div>
        <div className="flex items-center justify-between mb-1.5">
          <label className="text-sm font-medium text-ink">
            标题 <span className="text-danger">*</span>
          </label>
          <span className="text-xs text-ink-muted">
            {value.title.length} / {titleMaxLength}
          </span>
        </div>
        <Input
          size="large"
          value={value.title}
          onChange={(e) => setTitle(e.target.value.slice(0, titleMaxLength))}
          placeholder="一个好的标题，决定了 80% 的点击率"
          maxLength={titleMaxLength}
        />
        {/* 标题预设 */}
        <div className="mt-2 flex flex-wrap gap-1.5">
          {TITLE_PRESETS.map((p) => (
            <Tooltip key={p.label} title={p.desc}>
              <Tag
                className="!cursor-pointer hover:!bg-blue-50"
                onClick={() => applyPreset(p.title)}
              >
                {p.label} {p.title}
              </Tag>
            </Tooltip>
          ))}
        </div>
      </div>

      {/* 正文 / 文案 */}
      <div>
        <div className="flex items-center justify-between mb-1.5">
          <label className="text-sm font-medium text-ink">文案</label>
          <div className="flex items-center gap-2">
            <button
              type="button"
              className="text-xs text-primary hover:text-primary-light inline-flex items-center gap-1"
            >
              <StarOutlined /> AI 润色
            </button>
            <button
              type="button"
              className="text-xs text-accent hover:text-accent-light inline-flex items-center gap-1"
            >
              <ThunderboltOutlined /> AI 生成
            </button>
            <span className="text-xs text-ink-muted">
              {(value.body?.length || 0)} / {bodyMaxLength}
            </span>
          </div>
        </div>
        <TextArea
          value={value.body || ''}
          onChange={(e) => setBody(e.target.value.slice(0, bodyMaxLength))}
          placeholder="讲讲你的故事、抛出问题、引导互动…"
          autoSize={{ minRows: 4, maxRows: 8 }}
          maxLength={bodyMaxLength}
        />
      </div>

      {/* 话题 */}
      <div>
        <label className="text-sm font-medium text-ink block mb-1.5">
          话题标签 <span className="text-xs text-ink-muted">（最多 10 个）</span>
        </label>
        <div className="flex flex-wrap items-center gap-1.5 p-2 border border-surface-border rounded-md min-h-[40px]">
          {value.hashtags.map((tag) => (
            <Tag
              key={tag}
              closable
              onClose={() => removeHashtag(tag)}
              color="blue"
              className="!mb-0"
            >
              #{tag}
            </Tag>
          ))}
          <input
            type="text"
            value={tagInput}
            onChange={(e) => setTagInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' || e.key === ',') {
                e.preventDefault();
                addHashtag(tagInput);
              } else if (e.key === 'Backspace' && !tagInput && value.hashtags.length > 0) {
                removeHashtag(value.hashtags[value.hashtags.length - 1]);
              }
            }}
            placeholder={value.hashtags.length === 0 ? '输入话题，按回车确认' : ''}
            className="flex-1 min-w-[120px] outline-none text-sm bg-transparent"
            disabled={value.hashtags.length >= 10}
          />
        </div>
        <div className="mt-2 flex flex-wrap gap-1">
          <span className="text-xs text-ink-muted mr-1">推荐：</span>
          {HASHTAG_SUGGESTIONS.filter((s) => !value.hashtags.includes(s))
            .slice(0, 8)
            .map((s) => (
              <Tag
                key={s}
                className="!cursor-pointer hover:!bg-blue-50 !text-xs"
                onClick={() => addHashtag(s)}
              >
                + {s}
              </Tag>
            ))}
        </div>
      </div>
    </div>
  );
}

export default ContentEditor;
