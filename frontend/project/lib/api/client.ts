/**
 * Centralized API Client
 * 
 * Features:
 * - Axios instance with base configuration
 * - HttpOnly cookie-based authentication (FastAPI manages session)
 * - Request ID tracking
 * - Error normalization
 * - Timeout handling
 * - File upload support
 * - Streaming preparation
 */

import axios, {
  AxiosInstance,
  AxiosRequestConfig,
  AxiosResponse,
  AxiosError,
  InternalAxiosRequestConfig,
} from 'axios';
import { ApiError, TokenResponse } from './types';

// ============================================================================
// Configuration
// ============================================================================

const DEFAULT_TIMEOUT = 30000; // 30 seconds
const API_BASE_URL = typeof window !== 'undefined'
  ? '/api'
  : (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000');

// ============================================================================
// Axios Instance Creation
// ============================================================================

const createApiClient = (): AxiosInstance => {
  const client = axios.create({
    baseURL: API_BASE_URL,
    timeout: DEFAULT_TIMEOUT,
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/json',
    },
    withCredentials: true, // HttpOnly cookies
  });

  // -------------------------------------------------------------------------
  // Request Interceptor - Inject request ID
  // -------------------------------------------------------------------------
  client.interceptors.request.use(
    async (config: InternalAxiosRequestConfig) => {
      // Generate request ID for tracing
      const requestId = crypto.randomUUID();
      config.headers['X-Request-ID'] = requestId;

      return config;
    },
    (error: AxiosError) => Promise.reject(error)
  );

  // -------------------------------------------------------------------------
  // Response Interceptor - Handle 401, normalize errors
  // -------------------------------------------------------------------------
  client.interceptors.response.use(
    (response: AxiosResponse) => response,
    async (error: AxiosError) => {
      // Handle 401 - session expired, clear cookies and redirect to login
      if (error.response?.status === 401) {
        if (typeof window !== 'undefined') {
          document.cookie = 'access_token=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT; SameSite=Lax';
          document.cookie = 'refresh_token=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT; SameSite=Lax';
          window.location.href = '/login';
        }
        return Promise.reject(error);
      }

      // Normalize error response
      const normalizedError = normalizeError(error);
      return Promise.reject(normalizedError);
    }
  );

  return client;
};

// ============================================================================
// Error Normalization
// ============================================================================

const normalizeError = (error: AxiosError): ApiError => {
  if (error.response) {
    const { status, data } = error.response;
    const errorData = data as { success?: boolean; error?: { code: string; message: string; details?: Record<string, unknown> } };

    if (errorData?.error) {
      return {
        code: errorData.error.code,
        message: errorData.error.message,
        status,
        details: errorData.error.details,
      };
    }

    // Fallback for non-envelope errors
    return {
      code: 'api_error',
      message: error.message || 'An unexpected error occurred',
      status,
    };
  }

  if (error.request) {
    // Network error / timeout
    return {
      code: error.code === 'ECONNABORTED' ? 'timeout' : 'network_error',
      message: error.code === 'ECONNABORTED'
        ? 'Request timed out. Please try again.'
        : 'Network error. Please check your connection.',
      status: 0,
    };
  }

  return {
    code: 'unknown_error',
    message: error.message || 'An unknown error occurred',
    status: 0,
  };
};

// ============================================================================
// Export Singleton Instance
// ============================================================================

export const apiClient = createApiClient();

// ============================================================================
// Helper Functions for Common Operations
// ============================================================================

/**
 * Wrapper for GET requests with automatic pagination handling
 */
export const apiGet = async <T>(
  url: string,
  params?: Record<string, unknown>,
  config?: AxiosRequestConfig
): Promise<T> => {
  const response = await apiClient.get<T>(url, { params, ...config });
  return response.data;
};

/**
 * Wrapper for POST requests
 */
export const apiPost = async <T, D = unknown>(
  url: string,
  data?: D,
  config?: AxiosRequestConfig
): Promise<T> => {
  const response = await apiClient.post<T>(url, data, config);
  return response.data;
};

/**
 * Wrapper for PATCH requests
 */
export const apiPatch = async <T, D = unknown>(
  url: string,
  data?: D,
  config?: AxiosRequestConfig
): Promise<T> => {
  const response = await apiClient.patch<T>(url, data, config);
  return response.data;
};

/**
 * Wrapper for DELETE requests
 */
export const apiDelete = async <T>(
  url: string,
  config?: AxiosRequestConfig
): Promise<T> => {
  const response = await apiClient.delete<T>(url, config);
  return response.data;
};

/**
 * Upload file with progress tracking
 */
export const apiUpload = async <T>(
  url: string,
  file: File,
  onProgress?: (progress: number) => void,
  additionalData?: Record<string, string>
): Promise<T> => {
  const formData = new FormData();
  formData.append('file', file);

  if (additionalData) {
    Object.entries(additionalData).forEach(([key, value]) => {
      formData.append(key, value);
    });
  }

  const response = await apiClient.post<T>(url, formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    onUploadProgress: (progressEvent) => {
      if (onProgress && progressEvent.total) {
        const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total);
        onProgress(progress);
      }
    },
  });

  return response.data;
};

/**
 * Download file
 */
export const apiDownload = async (
  url: string,
  filename?: string
): Promise<void> => {
  const response = await apiClient.get(url, {
    responseType: 'blob',
  });

  const blob = new Blob([response.data]);
  const downloadUrl = window.URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = downloadUrl;
  link.download = filename || 'download';
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  window.URL.revokeObjectURL(downloadUrl);
};

// ============================================================================
// Auth-specific helpers (now using FastAPI endpoints)
// ============================================================================

export const authApi = {
  login: async (email: string, password: string): Promise<TokenResponse> => {
    const response = await apiClient.post<{ success: boolean; data: TokenResponse }>(
      '/auth/login',
      { email, password }
    );
    return response.data.data;
  },

  register: async (email: string, password: string, fullName: string): Promise<TokenResponse> => {
    const response = await apiClient.post<{ success: boolean; data: TokenResponse }>(
      '/auth/register',
      { email, password, full_name: fullName }
    );
    return response.data.data;
  },

  logout: async (): Promise<void> => {
    try {
      await apiClient.post('/auth/logout');
    } finally {
      // Cookies cleared by FastAPI
    }
  },

  refresh: async (): Promise<TokenResponse> => {
    const response = await apiClient.post<{ success: boolean; data: TokenResponse }>('/auth/refresh');
    return response.data.data;
  },

  isAuthenticated: async (): Promise<boolean> => {
    try {
      await apiClient.get('/auth/me');
      return true;
    } catch {
      return false;
    }
  },

  forgotPassword: async (email: string): Promise<void> => {
    await apiClient.post('/auth/forgot-password', { email });
  },

  resetPassword: async (newPassword: string): Promise<void> => {
    await apiClient.post('/auth/reset-password', { new_password: newPassword });
  },
};

export default apiClient;