'use client';

import React from 'react';
import { Tag, Tooltip, Empty } from 'antd';
import { CheckOutlined, PlusOutlined } from '@ant-design/icons';
import { PLATFORM_META, type Platform, type PlatformAccount } from '@/types/account';
import { cn, formatCompact } from '@/lib/utils';

interface PlatformSelectorProps {
  accounts: PlatformAccount[];
  selectedIds: string[];
  onChange: (ids: string[]) => void;
  /** 是否允许 P2 平台（默认 false：MVP 阶段） */
  allowDisabledPlatform?: boolean;
  loading?: boolean;
}

export function PlatformSelector({
  accounts,
  selectedIds,
  onChange,
  allowDisabledPlatform = false,
  loading = false,
}: PlatformSelectorProps) {
  const toggle = (id: string) => {
    if (selectedIds.includes(id)) {
      onChange(selectedIds.filter((x) => x !== id));
    } else {
      onChange([...selectedIds, id]);
    }
  };

  if (loading) {
    return (
      <div className="text-ink-muted text-sm py-6 text-center">加载账号中…</div>
    );
  }

  if (accounts.length === 0) {
    return (
      <div className="py-4">
        <Empty
          image={Empty.PRESENTED_IMAGE_SIMPLE}
          description={
            <span className="text-ink-muted text-sm">
              暂未绑定平台账号，<a className="text-primary">前往绑定 →</a>
            </span>
          }
        />
      </div>
    );
  }

  // 按平台分组
  const grouped = accounts.reduce<Record<Platform, PlatformAccount[]>>(
    (acc, a) => {
      (acc[a.platform] = acc[a.platform] || []).push(a);
      return acc;
    },
    {} as Record<Platform, PlatformAccount[]>,
  );

  const platforms = Object.keys(grouped) as Platform[];

  return (
    <div className="space-y-4">
      {platforms.map((p) => {
        const meta = PLATFORM_META[p];
        const isEnabled = meta.enabled;
        if (!isEnabled && !allowDisabledPlatform) return null;

        return (
          <div key={p}>
            <div className="flex items-center gap-2 mb-2">
              <span
                className="w-5 h-5 rounded text-white text-[11px] font-bold inline-flex items-center justify-center"
                style={{ background: meta.color }}
              >
                {meta.short}
              </span>
              <span className="text-sm font-medium text-ink">{meta.name}</span>
              {isEnabled ? (
                <Tag color="blue" className="!text-[10px] !leading-[18px] !px-1.5 !py-0">
                  P1 已开放
                </Tag>
              ) : (
                <Tag className="!text-[10px] !leading-[18px] !px-1.5 !py-0">P2 即将上线</Tag>
              )}
              {meta.hint && (
                <span className="text-xs text-ink-muted ml-1">· {meta.hint}</span>
              )}
            </div>
            <div className="flex flex-wrap gap-2">
              {grouped[p].map((acc) => {
                const selected = selectedIds.includes(acc.id);
                return (
                  <Tooltip
                    key={acc.id}
                    title={
                      acc.status !== 'active'
                        ? `账号状态：${acc.status}`
                        : `${formatCompact(acc.followers)} 粉丝`
                    }
                  >
                    <button
                      type="button"
                      onClick={() => toggle(acc.id)}
                      disabled={acc.status !== 'active'}
                      className={cn(
                        'platform-pill',
                        selected && 'selected',
                        acc.status !== 'active' && 'opacity-50 cursor-not-allowed',
                      )}
                      style={
                        selected
                          ? {
                              borderColor: meta.color,
                              background: `${meta.color}10`,
                            }
                          : undefined
                      }
                    >
                      <span
                        className="w-[18px] h-[18px] rounded-[5px] inline-flex items-center justify-center text-white text-[10px] font-bold"
                        style={{ background: meta.color }}
                      >
                        {meta.short}
                      </span>
                      <span className="text-ink">{acc.nickname}</span>
                      {selected && <CheckOutlined style={{ color: meta.color, fontSize: 12 }} />}
                    </button>
                  </Tooltip>
                );
              })}
              {isEnabled && (
                <button
                  type="button"
                  className="platform-pill !border-dashed !text-ink-muted"
                >
                  <PlusOutlined /> 绑定新账号
                </button>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}

export default PlatformSelector;
