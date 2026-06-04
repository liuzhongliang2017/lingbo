/**
 * Axios 实例 + 拦截器
 *
 * - 自动注入 Authorization: Bearer <token>
 * - 401 自动跳登录
 * - 业务码非 0 视为业务错误
 */

import axios, { AxiosError, type AxiosInstance, type InternalAxiosRequestConfig } from 'axios';
import { message } from 'antd';
import type { ApiError, ApiResponse } from '@/types/api';

export const API_BASE: string =
  process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8000/api/v1';

export const TOKEN_KEY = 'lingbo_token';

export const api: AxiosInstance = axios.create({
  baseURL: API_BASE,
  timeout: 30_000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// 避免多个 401 触发多次跳转
let isRedirecting = false;

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  if (typeof window !== 'undefined') {
    const token = window.localStorage.getItem(TOKEN_KEY);
    if (token) {
      config.headers.set('Authorization', `Bearer ${token}`);
    }
  }
  if (process.env.NEXT_PUBLIC_DEBUG === 'true') {
    // eslint-disable-next-line no-console
    console.log('[API]', config.method?.toUpperCase(), config.url, config.data);
  }
  return config;
});

api.interceptors.response.use(
  (response) => {
    const data = response.data as ApiResponse;
    // 业务码：0 表示成功
    if (data && typeof data === 'object' && 'code' in data && data.code !== 0) {
      const err: ApiError = {
        code: data.code,
        message: data.message || '请求失败',
      };
      message.error(err.message);
      return Promise.reject(err);
    }
    return response;
  },
  (error: AxiosError<ApiResponse>) => {
    const status = error.response?.status;
    const data = error.response?.data;

    if (status === 401) {
      if (typeof window !== 'undefined' && !isRedirecting) {
        isRedirecting = true;
        window.localStorage.removeItem(TOKEN_KEY);
        const returnTo = encodeURIComponent(window.location.pathname);
        window.location.href = `/login?returnTo=${returnTo}`;
        setTimeout(() => {
          isRedirecting = false;
        }, 1000);
      }
    } else if (status === 403) {
      message.error('没有权限执行该操作');
    } else if (status && status >= 500) {
      message.error('服务异常，请稍后再试');
    } else {
      const msg = data?.message || error.message || '网络异常';
      message.error(msg);
    }

    const apiErr: ApiError = {
      code: data?.code ?? status ?? 'NETWORK_ERROR',
      message: data?.message || error.message || '网络异常',
      status,
    };
    return Promise.reject(apiErr);
  },
);

/**
 * 包装器：直接返回 data 字段，简化调用方
 */
export async function get<T>(url: string, params?: Record<string, unknown>): Promise<T> {
  const res = await api.get<ApiResponse<T>>(url, { params });
  return res.data.data;
}

export async function post<T>(url: string, body?: unknown): Promise<T> {
  const res = await api.post<ApiResponse<T>>(url, body);
  return res.data.data;
}

export async function put<T>(url: string, body?: unknown): Promise<T> {
  const res = await api.put<ApiResponse<T>>(url, body);
  return res.data.data;
}

export async function del<T>(url: string, params?: Record<string, unknown>): Promise<T> {
  const res = await api.delete<ApiResponse<T>>(url, { params });
  return res.data.data;
}
