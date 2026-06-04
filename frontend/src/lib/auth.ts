/**
 * 认证相关：登录 / 登出 / Token 管理
 */

import { get, post } from './api';
import { TOKEN_KEY } from './api';
import type { AuthTokens, LoginRequest, RegisterRequest, User } from '@/types/user';

const AUTH_BASE = '/auth';

export function getToken(): string | null {
  if (typeof window === 'undefined') return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string): void {
  if (typeof window === 'undefined') return;
  window.localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken(): void {
  if (typeof window === 'undefined') return;
  window.localStorage.removeItem(TOKEN_KEY);
}

export async function login(payload: LoginRequest): Promise<AuthTokens> {
  const tokens = await post<AuthTokens>(`${AUTH_BASE}/login`, payload);
  if (tokens?.accessToken) {
    setToken(tokens.accessToken);
  }
  return tokens;
}

export async function register(payload: RegisterRequest): Promise<AuthTokens> {
  const tokens = await post<AuthTokens>(`${AUTH_BASE}/register`, payload);
  if (tokens?.accessToken) {
    setToken(tokens.accessToken);
  }
  return tokens;
}

export async function fetchCurrentUser(): Promise<User> {
  return get<User>(`${AUTH_BASE}/me`);
}

export function logout(): void {
  clearToken();
  if (typeof window !== 'undefined') {
    window.location.href = '/login';
  }
}

/**
 * 简单的密码强度校验：长度 ≥ 8，包含字母和数字
 */
export function validatePassword(pwd: string): string | null {
  if (!pwd) return '请输入密码';
  if (pwd.length < 8) return '密码长度至少 8 位';
  if (!/[A-Za-z]/.test(pwd)) return '密码需包含字母';
  if (!/\d/.test(pwd)) return '密码需包含数字';
  return null;
}

export function validateEmail(email: string): string | null {
  if (!email) return '请输入邮箱';
  const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  if (!re.test(email)) return '邮箱格式不正确';
  return null;
}
