'use client';

import React from 'react';
import { cn } from '@/lib/utils';

interface LogoProps {
  size?: 'sm' | 'md' | 'lg';
  showText?: boolean;
  className?: string;
}

const SIZE_MAP: Record<NonNullable<LogoProps['size']>, { box: string; text: string; sub: string }> =
  {
    sm: { box: 'w-7 h-7 text-sm', text: 'text-sm', sub: 'text-[10px]' },
    md: { box: 'w-8 h-8 text-sm', text: 'text-sm', sub: 'text-[10px]' },
    lg: { box: 'w-11 h-11 text-xl', text: 'text-lg', sub: 'text-xs' },
  };

export function Logo({ size = 'md', showText = true, className }: LogoProps) {
  const s = SIZE_MAP[size];
  return (
    <div className={cn('flex items-center gap-2.5', className)}>
      <div
        className={cn(
          s.box,
          'rounded-lg gradient-bg flex items-center justify-center text-white font-bold flex-shrink-0',
        )}
      >
        灵
      </div>
      {showText && (
        <div className="leading-none">
          <div className={cn(s.text, 'font-bold text-ink')}>灵播</div>
          <div className={cn(s.sub, 'text-ink-muted mt-0.5')}>LingBo AI</div>
        </div>
      )}
    </div>
  );
}

export default Logo;
