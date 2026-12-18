import axios, { AxiosError, type InternalAxiosRequestConfig } from 'axios';

export interface ApiError {
  message: string;
  status?: number;
  isNetworkError: boolean;
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1';

export const TOKEN_STORAGE_KEY = 'esa_auth_token';

type UnauthorizedListener = () => void;
const unauthorizedListeners = new Set<UnauthorizedListener>();

export function onUnauthorizedResponse(listener: UnauthorizedListener): () => void {
  unauthorizedListeners.add(listener);
  return () => {
    unauthorizedListeners.delete(listener);
  };
}

export function getStoredAccessToken(): string | null {
  return (
    window.localStorage.getItem(TOKEN_STORAGE_KEY) ||
    window.sessionStorage.getItem(TOKEN_STORAGE_KEY)
  );
}

export function setStoredAccessToken(token: string, rememberMe: boolean): void {
  clearStoredAccessToken();
  if (rememberMe) {
    window.localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    window.sessionStorage.setItem(TOKEN_STORAGE_KEY, token);
  }
}

export function clearStoredAccessToken(): void {
  window.localStorage.removeItem(TOKEN_STORAGE_KEY);
  window.sessionStorage.removeItem(TOKEN_STORAGE_KEY);
}

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = getStoredAccessToken();
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    if (axios.isAxiosError(error)) {
      const status = error.response?.status;
      const requestUrl = error.config?.url ?? '';
      const isLoginRequest = requestUrl.includes('/auth/login');
      const isLogoutRequest = requestUrl.includes('/auth/logout');

      if (status === 401 && !isLoginRequest && !isLogoutRequest && getStoredAccessToken()) {
        clearStoredAccessToken();
        unauthorizedListeners.forEach((listener) => listener());
      }
    }
    return Promise.reject(error);
  }
);

export function normalizeApiError(error: unknown): ApiError {
  if (axios.isAxiosError(error)) {
    const axiosErr = error as AxiosError<{ detail?: string; message?: string }>;
    const status = axiosErr.response?.status;
    const serverMessage =
      axiosErr.response?.data?.detail || axiosErr.response?.data?.message;

    if (!axiosErr.response) {
      return {
        message:
          'Unable to reach the authentication service. Please verify the backend server is running and try again.',
        isNetworkError: true,
      };
    }

    if (status === 401) {
      return {
        message: serverMessage || 'Invalid email or password. Please check your credentials.',
        status,
        isNetworkError: false,
      };
    }

    if (status === 403) {
      return {
        message: serverMessage || 'You do not have permission to perform this action.',
        status,
        isNetworkError: false,
      };
    }

    return {
      message:
        serverMessage ||
        'The service could not process your request right now. Please try again.',
      status,
      isNetworkError: false,
    };
  }

  return {
    message: 'An unexpected error occurred. Please try again.',
    isNetworkError: false,
  };
}
