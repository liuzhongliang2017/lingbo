'use client';

import React from 'react';
import { Spin, Empty, Skeleton } from 'antd';

interface LoadingStateProps {
  loading?: boolean;
  empty?: boolean;
  emptyText?: string;
  tip?: string;
  children?: React.ReactNode;
  /** 是否用骨架屏代替旋转 */
  skeleton?: boolean;
  rows?: number;
  height?: number | string;
}

export function LoadingState({
  loading = false,
  empty = false,
  emptyText = '暂无数据',
  tip = '加载中…',
  children,
  skeleton = false,
  rows = 4,
  height,
}: LoadingStateProps) {
  if (loading) {
    if (skeleton) {
      return (
        <div className="p-2">
          <Skeleton active paragraph={{ rows }} />
        </div>
      );
    }
    return (
      <div
        className="flex items-center justify-center"
        style={{ minHeight: typeof height === 'number' ? `${height}px` : height || 200 }}
      >
        <Spin tip={tip} />
      </div>
    );
  }

  if (empty) {
    return (
      <div
        className="flex items-center justify-center"
        style={{ minHeight: typeof height === 'number' ? `${height}px` : height || 200 }}
      >
        <Empty description={emptyText} />
      </div>
    );
  }

  return <>{children}</>;
}

export default LoadingState;
