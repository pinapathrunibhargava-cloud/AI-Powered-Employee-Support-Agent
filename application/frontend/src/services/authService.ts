import { apiClient, clearStoredAccessToken, setStoredAccessToken } from './apiClient';
import type { AuthUser, LoginCredentials, LoginResponse } from '@/types';

/**
 * Production Authentication Service (Backend API Contract)
 * ---------------------------------------------------------
 * All real authentication is delegated to the FastAPI backend.
 * After verifying credentials via POST /api/v1/auth/login, the JWT is stored
 * and the authoritative user profile/role is verified via GET /api/v1/auth/me.
 */
export const authService = {
  async login(credentials: LoginCredentials): Promise<LoginResponse> {
    const response = await apiClient.post<LoginResponse>('/auth/login', {
      email: credentials.email.trim(),
      password: credentials.password,
    });
    setStoredAccessToken(response.data.accessToken, credentials.rememberMe);

    try {
      const verifiedUser = await this.getCurrentUser();
      return {
        ...response.data,
        user: verifiedUser,
      };
    } catch (error) {
      clearStoredAccessToken();
      throw error;
    }
  },

  async getCurrentUser(): Promise<AuthUser> {
    const response = await apiClient.get<AuthUser>('/auth/me');
    return response.data;
  },

  async logout(): Promise<void> {
    try {
      await apiClient.post('/auth/logout');
    } catch {
      // Clear client session even if the token has already expired or backend is offline.
    } finally {
      clearStoredAccessToken();
    }
  },
};
