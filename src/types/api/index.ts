// @/types/api/index.ts
export interface ApiResponse<T = unknown> {
  data: T;
  meta?: ResponseMeta;
  links?: PaginationLinks;
}

export interface ResponseMeta {
  requestId: string;
  timestamp: string;
  version: string;
  duration?: number;
}

export interface PaginationLinks {
  first?: string;
  last?: string;
  prev?: string;
  next?: string;
}

export interface PaginationParams {
  page?: number;
  limit?: number;
  sort?: string;
  order?: 'asc' | 'desc';
  search?: string;
}

export interface PaginatedResponse<T> extends ApiResponse<T[]> {
  meta: ResponseMeta & {
    pagination: {
      page: number;
      limit: number;
      total: number;
      totalPages: number;
      hasNext: boolean;
      hasPrev: boolean;
    };
  };
  links: PaginationLinks;
}

export interface ApiErrorResponse {
  error: ApiError;
}

export interface ApiError {
  code: string;
  message: string;
  details?: Record<string, unknown> | ValidationErrorDetail[];
  statusCode: number;
  requestId: string;
  timestamp: string;
  path?: string;
  method?: string;
}

export interface ApiValidationError extends ApiError {
  code: 'VALIDATION_ERROR';
  details: ValidationErrorDetail[];
}

export interface ValidationErrorDetail {
  field: string;
  message: string;
  code: string;
  value?: unknown;
}

export interface RequestConfig {
  timeout?: number;
  retries?: number;
  skipAuth?: boolean;
  skipErrorHandling?: boolean;
  signal?: AbortSignal;
  onUploadProgress?: (progress: number) => void;
  onDownloadProgress?: (progress: number) => void;
  headers?: Record<string, string>;
}

export type HttpMethod = 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE' | 'HEAD' | 'OPTIONS';

export interface RequestOptions {
  method: HttpMethod;
  url: string;
  data?: unknown;
  params?: Record<string, unknown>;
  headers?: Record<string, string>;
  config?: RequestConfig;
}

export interface UploadFile {
  file: File;
  fieldName?: string;
  onProgress?: (progress: number) => void;
}

export interface DownloadOptions {
  filename?: string;
  onProgress?: (progress: number) => void;
}

export type ApiClientMethod = (
  url: string,
  data?: unknown,
  config?: RequestConfig
) => Promise<ApiResponse<unknown>>;