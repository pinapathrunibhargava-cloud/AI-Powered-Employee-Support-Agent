import { createContext } from 'react';
import type { AuthSession, AuthUser, LoginCredentials, UserRole } from '@/types';

export interface AuthContextValue {
  session: AuthSession | null;
  user: AuthUser | null;
  isAuthenticated: boolean;
  isDemoPreview: boolean;
  isInitializing: boolean;
  sessionExpiredNotice: string | null;
  clearSessionExpiredNotice: () => void;
  login: (credentials: LoginCredentials) => Promise<AuthUser>;
  enterDemoPreview: (role: UserRole) => AuthUser;
  logout: () => Promise<void>;
}

export const AuthContext = createContext<AuthContextValue | undefined>(undefined);
