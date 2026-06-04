'use client';

import React, { useState } from 'react';
import { Upload, Button, Progress, message, Tooltip } from 'antd';
import { InboxOutlined, VideoCameraOutlined, DeleteOutlined } from '@ant-design/icons';
import type { UploadProps } from 'antd';
import { initMediaUpload, uploadFileDirect } from '@/lib/bilibili';
import { formatBytes, formatDuration } from '@/lib/utils';
import type { PublishMedia } from '@/types/publish';

const { Dragger } = Upload;

interface VideoUploaderProps {
  value?: PublishMedia | null;
  onChange?: (media: PublishMedia | null) => void;
  /** 最大文件大小（字节），默认 500MB */
  maxSize?: number;
  /** 允许的 mime */
  accept?: string;
}

/**
 * 探测视频时长：通过 <video> 元素读取 metadata
 */
function probeDuration(file: File): Promise<number> {
  return new Promise((resolve) => {
    const url = URL.createObjectURL(file);
    const video = document.createElement('video');
    video.preload = 'metadata';
    video.onloadedmetadata = () => {
      const d = video.duration;
      URL.revokeObjectURL(url);
      resolve(Number.isFinite(d) ? d : 0);
    };
    video.onerror = () => {
      URL.revokeObjectURL(url);
      resolve(0);
    };
    video.src = url;
  });
}

export function VideoUploader({
  value,
  onChange,
  maxSize = 500 * 1024 * 1024,
  accept = 'video/mp4,video/quicktime,video/x-matroska,video/webm',
}: VideoUploaderProps) {
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);

  const doUpload = async (file: File) => {
    if (file.size > maxSize) {
      message.error(`文件大小超过限制（最大 ${formatBytes(maxSize)}）`);
      return;
    }
    if (!file.type.startsWith('video/')) {
      message.error('请选择视频文件');
      return;
    }

    setUploading(true);
    setProgress(0);
    try {
      const duration = await probeDuration(file);
      const init = await initMediaUpload(file.name, file.size, file.type);
      if (init.presignedUrl) {
        await uploadFileDirect(init.presignedUrl, file, (p) => setProgress(p));
      }
      const media: PublishMedia = {
        url: init.mediaUrl,
        duration,
        size: file.size,
        mimeType: file.type,
        filename: file.name,
      };
      onChange?.(media);
      message.success('视频上传成功');
    } catch (e) {
      const msg = e instanceof Error ? e.message : '上传失败';
      message.error(`上传失败：${msg}`);
    } finally {
      setUploading(false);
      setProgress(0);
    }
  };

  const draggerProps: UploadProps = {
    multiple: false,
    showUploadList: false,
    accept,
    beforeUpload: (file) => {
      void doUpload(file);
      return false; // 阻止 antd 默认上传
    },
    disabled: uploading,
  };

  const handleRemove = () => {
    onChange?.(null);
  };

  if (value?.url) {
    return (
      <div className="bg-black aspect-[9/16] max-h-[520px] w-full rounded-xl relative overflow-hidden flex items-center justify-center">
        {/* MVP：用一个占位渐变表示视频首帧 */}
        <div
          className="absolute inset-0"
          style={{
            background: 'linear-gradient(135deg,#4F5FE8 0%,#6E5BE0 50%,#EC4899 100%)',
          }}
        />
        <div className="relative z-10 text-white text-center px-6">
          <VideoCameraOutlined style={{ fontSize: 48, opacity: 0.9 }} />
          <div className="mt-3 text-sm font-medium">{value.filename}</div>
          <div className="mt-1 text-xs opacity-80">
            {formatDuration(value.duration)} · {formatBytes(value.size)}
          </div>
        </div>
        <div className="absolute top-3 right-3 z-10 flex gap-2">
          <Tooltip title="移除">
            <Button
              type="primary"
              danger
              shape="circle"
              icon={<DeleteOutlined />}
              onClick={handleRemove}
            />
          </Tooltip>
        </div>
        <div className="absolute bottom-3 left-3 z-10">
          <span className="text-[10px] text-white/80 bg-black/40 backdrop-blur px-2 py-1 rounded">
            视频已就绪
          </span>
        </div>
      </div>
    );
  }

  return (
    <div className="aspect-[9/16] max-h-[520px] w-full">
      <Dragger
        {...draggerProps}
        className="!h-full !bg-surface !border-2 !border-dashed !border-surface-border hover:!border-primary"
      >
        <div className="flex flex-col items-center justify-center py-10">
          {uploading ? (
            <>
              <p className="ant-upload-drag-icon">
                <InboxOutlined style={{ color: '#1E40AF' }} />
              </p>
              <p className="ant-upload-text text-ink">上传中… {progress}%</p>
              <Progress percent={progress} className="!w-2/3 mt-2" />
            </>
          ) : (
            <>
              <p className="ant-upload-drag-icon">
                <InboxOutlined style={{ color: '#1E40AF', fontSize: 48 }} />
              </p>
              <p className="ant-upload-text text-base text-ink mt-2">
                点击或拖拽视频到此处上传
              </p>
              <p className="ant-upload-hint text-ink-muted text-xs mt-1">
                支持 MP4 / MOV / MKV / WebM，单个文件最大 {formatBytes(maxSize)}
              </p>
            </>
          )}
        </div>
      </Dragger>
    </div>
  );
}

export default VideoUploader;
