'use client';

import React from 'react';
import { DatePicker, Radio, Switch, Tooltip } from 'antd';
import { ClockCircleOutlined, ThunderboltOutlined } from '@ant-design/icons';
import dayjs, { type Dayjs } from 'dayjs';
import type { ScheduleType } from '@/types/publish';

interface SchedulePickerProps {
  value: {
    type: ScheduleType;
    scheduledAt?: string;
  };
  onChange: (v: { type: ScheduleType; scheduledAt?: string }) => void;
}

const QUICK_PRESETS: Array<{ label: string; offsetMin: number; tip?: string }> = [
  { label: '1 小时后', offsetMin: 60 },
  { label: '明早 9:00', offsetMin: -1, tip: '黄金时段' },
  { label: '明晚 20:00', offsetMin: -1, tip: '流量高峰' },
  { label: '后天 12:00', offsetMin: -1 },
];

function nextMorning9(): Dayjs {
  let d = dayjs().hour(9).minute(0).second(0);
  if (d.isBefore(dayjs())) d = d.add(1, 'day');
  return d;
}
function nextEvening20(): Dayjs {
  let d = dayjs().hour(20).minute(0).second(0);
  if (d.isBefore(dayjs())) d = d.add(1, 'day');
  return d;
}
function dayAfter12(): Dayjs {
  return dayjs().add(2, 'day').hour(12).minute(0).second(0);
}

export function SchedulePicker({ value, onChange }: SchedulePickerProps) {
  const applyPreset = (preset: (typeof QUICK_PRESETS)[number]) => {
    if (preset.offsetMin > 0) {
      onChange({ type: 'scheduled', scheduledAt: dayjs().add(preset.offsetMin, 'minute').toISOString() });
    } else if (preset.label === '明早 9:00') {
      onChange({ type: 'scheduled', scheduledAt: nextMorning9().toISOString() });
    } else if (preset.label === '明晚 20:00') {
      onChange({ type: 'scheduled', scheduledAt: nextEvening20().toISOString() });
    } else if (preset.label === '后天 12:00') {
      onChange({ type: 'scheduled', scheduledAt: dayAfter12().toISOString() });
    }
  };

  return (
    <div>
      <Radio.Group
        value={value.type}
        onChange={(e) => onChange({ type: e.target.value, scheduledAt: value.scheduledAt })}
        className="!flex !flex-col !gap-2"
      >
        <Radio value="now">
          <span className="inline-flex items-center gap-1.5">
            <ThunderboltOutlined style={{ color: '#F97316' }} />
            立即发布
          </span>
          <span className="text-xs text-ink-muted ml-2">视频上传完成后立刻发布</span>
        </Radio>
        <Radio value="scheduled">
          <span className="inline-flex items-center gap-1.5">
            <ClockCircleOutlined style={{ color: '#1E40AF' }} />
            定时发布
          </span>
        </Radio>
      </Radio.Group>

      {value.type === 'scheduled' && (
        <div className="mt-3 ml-[22px] space-y-2">
          <DatePicker
            showTime={{ format: 'HH:mm', minuteStep: 5 }}
            format="YYYY-MM-DD HH:mm"
            value={value.scheduledAt ? dayjs(value.scheduledAt) : null}
            onChange={(d) =>
              onChange({
                type: 'scheduled',
                scheduledAt: d ? d.toISOString() : undefined,
              })
            }
            disabledDate={(d) => d && d.isBefore(dayjs().startOf('day'))}
            placeholder="选择发布时间"
            className="!w-full"
            size="large"
          />
          <div className="flex flex-wrap gap-1.5">
            {QUICK_PRESETS.map((p) => (
              <Tooltip key={p.label} title={p.tip}>
                <button
                  type="button"
                  onClick={() => applyPreset(p)}
                  className="text-xs px-2 py-1 rounded border border-surface-border text-ink-muted hover:text-primary hover:border-primary transition-colors"
                >
                  {p.label}
                </button>
              </Tooltip>
            ))}
          </div>
          <div className="flex items-center gap-2 pt-1">
            <Switch size="small" />
            <span className="text-xs text-ink-muted">智能时段（自动选最近高峰）</span>
          </div>
        </div>
      )}
    </div>
  );
}

export default SchedulePicker;
