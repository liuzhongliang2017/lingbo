/**
 * 通用 API 类型
 */

export interface ApiResponse<T = unknown> {
  code: number;
  message: string;
  data: T;
  /** 服务器时间戳（毫秒） */
  timestamp?: number;
}

export interface PaginationParams {
  page: number;
  pageSize: number;
}

export interface PaginatedResult<T> {
  items: T[];
  total: number;
  page: number;
  pageSize: number;
}

export interface ApiError {
  code: number | string;
  message: string;
  /** 业务字段级错误，例如表单校验 */
  fieldErrors?: Record<string, string>;
  status?: number;
}
