// @/lib/api/client.ts
import axios, { AxiosError, AxiosInstance, AxiosRequestConfig, AxiosResponse, InternalAxiosRequestConfig } from 'axios';
import type {
  ApiResponse,
  ApiError,
  ApiErrorResponse,
  ApiValidationError,
  RequestConfig,
  UploadFile,
  DownloadOptions,
  PaginationParams,
  PaginatedResponse,
} from '@/types/api';
import { env, getApiBaseUrl } from '@/config/env';
import { generateRequestId } from '@/utils/helpers';

const DEFAULT_TIMEOUT = env.NEXT_PUBLIC_API_TIMEOUT;
const DEFAULT_RETRIES = 3;
const RETRY_DELAY_BASE = 1000;
const RETRY_STATUS_CODES = [408, 429, 500, 502, 503, 504];

class ApiClient {
  private client: AxiosInstance;
  private requestId: string;
  private authToken: string | null = null;
  private refreshPromise: Promise<string> | null = null;

  constructor() {
    this.requestId = generateRequestId();

    this.client = axios.create({
      baseURL: getApiBaseUrl(),
      timeout: DEFAULT_TIMEOUT,
      headers: {
        'Content-Type': 'application/json',
        Accept: 'application/json',
        'X-Request-ID': this.requestId,
      },
      withCredentials: true,
    });

    this.setupInterceptors();
  }

  private setupInterceptors(): void {
    this.client.interceptors.request.use(
      this.handleRequest.bind(this),
      this.handleRequestError.bind(this)
    );

    this.client.interceptors.response.use(
      this.handleResponse.bind(this),
      this.handleResponseError.bind(this)
    );
  }

  private handleRequest(config: InternalAxiosRequestConfig): InternalAxiosRequestConfig {
    const requestId = generateRequestId();
    config.headers.set('X-Request-ID', requestId);

    if (this.authToken && !config.headers.get('Authorization')) {
      config.headers.set('Authorization', `Bearer ${this.authToken}`);
    }

    if (env.NEXT_PUBLIC_ENABLE_DEBUG_MODE) {
      console.debug(`[API Request] ${config.method?.toUpperCase()} ${config.url}`, {
        requestId,
        params: config.params,
        data: config.data,
      });
    }

    return config;
  }

  private handleRequestError(error: AxiosError): Promise<AxiosError> {
    if (env.NEXT_PUBLIC_ENABLE_DEBUG_MODE) {
      console.error('[API Request Error]', error);
    }
    return Promise.reject(error);
  }

  private handleResponse(response: AxiosResponse): AxiosResponse {
    const requestId = response.headers['x-request-id'] || 'unknown';

    if (env.NEXT_PUBLIC_ENABLE_DEBUG_MODE) {
      console.debug(`[API Response] ${response.config.method?.toUpperCase()} ${response.config.url}`, {
        requestId,
        status: response.status,
        data: response.data,
      });
    }

    return response;
  }

  private async handleResponseError(error: AxiosError): Promise<AxiosResponse> {
    const requestId = error.config?.headers?.['X-Request-ID'] as string || 'unknown';

    if (env.NEXT_PUBLIC_ENABLE_DEBUG_MODE) {
      console.error(`[API Error] ${error.config?.method?.toUpperCase()} ${error.config?.url}`, {
        requestId,
        status: error.response?.status,
        data: error.response?.data,
        message: error.message,
      });
    }

    if (error.response?.status === 401 && !error.config?.headers?.['X-Skip-Auth-Refresh']) {
      await this.handleUnauthorized(error);
      // Retry the original request after handling unauthorized
      return this.client.request(error.config!);
    }

    if (this.shouldRetry(error)) {
      return this.retryRequest(error);
    }

    const normalizedError = this.normalizeError(error);
    return Promise.reject(normalizedError);
  }

  private async handleUnauthorized(error: AxiosError): Promise<void> {
    if (this.refreshPromise) {
      try {
        await this.refreshPromise;
        return;
      } catch {
        this.clearAuthToken();
        this.redirectToLogin();
        throw this.normalizeError(error);
      }
    }

    this.refreshPromise = this.refreshToken();

    try {
      const newToken = await this.refreshPromise;
      this.setAuthToken(newToken);
    } catch {
      this.clearAuthToken();
      this.redirectToLogin();
      throw this.normalizeError(error);
    } finally {
      this.refreshPromise = null;
    }
  }

  private shouldRetry(error: AxiosError): boolean {
    const config = error.config as AxiosRequestConfig & { _retryCount?: number };
    const retryCount = config._retryCount || 0;

    if (retryCount >= DEFAULT_RETRIES) return false;
    if (!error.response) return true;
    return RETRY_STATUS_CODES.includes(error.response.status);
  }

  private async retryRequest(error: AxiosError): Promise<AxiosResponse> {
    const config = error.config as AxiosRequestConfig & { _retryCount?: number };
    config._retryCount = (config._retryCount || 0) + 1;

    const delay = RETRY_DELAY_BASE * Math.pow(2, config._retryCount - 1);
    await new Promise(resolve => setTimeout(resolve, delay));

    if (env.NEXT_PUBLIC_ENABLE_DEBUG_MODE) {
      console.debug(`[API Retry] Attempt ${config._retryCount} for ${config.method?.toUpperCase()} ${config.url}`);
    }

    return this.client.request(config);
  }

  private normalizeError(error: AxiosError): ApiError {
    const response = error.response;
    const requestId = response?.headers?.['x-request-id'] || generateRequestId();

    if (!response) {
      return {
        code: 'NETWORK_ERROR',
        message: error.message || 'Network error occurred',
        statusCode: 0,
        requestId,
        timestamp: new Date().toISOString(),
        path: error.config?.url,
        method: error.config?.method?.toUpperCase(),
      };
    }

    const data = response.data as ApiErrorResponse | undefined;

    if (data?.error) {
      return {
        ...data.error,
        requestId,
        timestamp: data.error.timestamp || new Date().toISOString(),
        path: response.config?.url,
        method: response.config?.method?.toUpperCase(),
      };
    }

    const statusMessages: Record<number, string> = {
      400: 'Bad Request',
      401: 'Unauthorized',
      403: 'Forbidden',
      404: 'Not Found',
      422: 'Validation Error',
      429: 'Too Many Requests',
      500: 'Internal Server Error',
      502: 'Bad Gateway',
      503: 'Service Unavailable',
      504: 'Gateway Timeout',
    };

    return {
      code: data?.error?.code || `HTTP_${response.status}`,
      message: data?.error?.message || statusMessages[response.status] || 'An error occurred',
      details: data?.error?.details,
      statusCode: response.status,
      requestId,
      timestamp: new Date().toISOString(),
      path: response.config?.url,
      method: response.config?.method?.toUpperCase(),
    };
  }

  private async refreshToken(): Promise<string> {
    const response = await axios.post<{ access_token: string }>(
      `${getApiBaseUrl()}/auth/refresh`,
      {},
      { withCredentials: true }
    );
    return response.data.access_token;
  }

  private redirectToLogin(): void {
    if (typeof window !== 'undefined') {
      const currentPath = window.location.pathname + window.location.search;
      window.location.href = `/auth/login?redirect=${encodeURIComponent(currentPath)}`;
    }
  }

  public setAuthToken(token: string | null): void {
    this.authToken = token;
  }

  public getAuthToken(): string | null {
    return this.authToken;
  }

  public clearAuthToken(): void {
    this.authToken = null;
  }

  public async get<T = unknown>(url: string, params?: PaginationParams, config?: RequestConfig): Promise<ApiResponse<T>> {
    const response = await this.client.get<ApiResponse<T>>(url, { params, ...config });
    return response.data;
  }

  public async getPaginated<T = unknown>(url: string, params?: PaginationParams, config?: RequestConfig): Promise<PaginatedResponse<T>> {
    const response = await this.client.get<PaginatedResponse<T>>(url, { params, ...config });
    return response.data;
  }

  public async post<T = unknown>(url: string, data?: unknown, config?: RequestConfig): Promise<ApiResponse<T>> {
    const response = await this.client.post<ApiResponse<T>>(url, data, config);
    return response.data;
  }

  public async put<T = unknown>(url: string, data?: unknown, config?: RequestConfig): Promise<ApiResponse<T>> {
    const response = await this.client.put<ApiResponse<T>>(url, data, config);
    return response.data;
  }

  public async patch<T = unknown>(url: string, data?: unknown, config?: RequestConfig): Promise<ApiResponse<T>> {
    const response = await this.client.patch<ApiResponse<T>>(url, data, config);
    return response.data;
  }

  public async delete<T = unknown>(url: string, config?: RequestConfig): Promise<ApiResponse<T>> {
    const response = await this.client.delete<ApiResponse<T>>(url, config);
    return response.data;
  }

  public async upload<T = unknown>(
    url: string,
    files: UploadFile[],
    additionalData?: Record<string, unknown>,
    config?: RequestConfig
  ): Promise<ApiResponse<T>> {
    const formData = new FormData();

    files.forEach(({ file, fieldName = 'file', onProgress }) => {
      formData.append(fieldName, file);
      if (onProgress && config?.onUploadProgress) {
        config.onUploadProgress = onProgress;
      }
    });

    if (additionalData) {
      Object.entries(additionalData).forEach(([key, value]) => {
        formData.append(key, typeof value === 'string' ? value : JSON.stringify(value));
      });
    }

    const response = await this.client.post<ApiResponse<T>>(url, formData, {
      ...config,
      headers: {
        ...config?.headers,
        'Content-Type': 'multipart/form-data',
      },
    });

    return response.data;
  }

  public async download(url: string, options: DownloadOptions = {}, config?: RequestConfig): Promise<Blob> {
    const response = await this.client.get(url, {
      ...config,
      responseType: 'blob',
      onDownloadProgress: options.onProgress
        ? (progressEvent: { loaded: number; total?: number }) => {
            const progress = progressEvent.total
              ? (progressEvent.loaded / progressEvent.total) * 100
              : 0;
            options.onProgress?.(progress);
          }
        : undefined,
    });

    const blob = response.data as Blob;
    const filename = options.filename || this.extractFilename(response.headers) || 'download';

    if (typeof window !== 'undefined') {
      const downloadUrl = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = downloadUrl;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(downloadUrl);
    }

    return blob;
  }

  private extractFilename(headers: Record<string, string>): string | null {
    const contentDisposition = headers['content-disposition'];
    if (!contentDisposition) return null;

    const filenameMatch = contentDisposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/);
    if (filenameMatch && filenameMatch[1]) {
      return filenameMatch[1].replace(/['"]/g, '');
    }
    return null;
  }

  public getClient(): AxiosInstance {
    return this.client;
  }
}

export const apiClient = new ApiClient();
export default apiClient;