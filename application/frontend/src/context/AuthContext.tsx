import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import {
  clearStoredAccessToken,
  getStoredAccessToken,
  onUnauthorizedResponse,
  TOKEN_STORAGE_KEY,
} from '@/services/apiClient';
import { authService } from '@/services/authService';
import { DEMO_EMPLOYEE_USER, DEMO_HR_USER } from '@/demo/demoUsers';
import { AuthContext, type AuthContextValue } from '@/context/authContextInstance';
import type { AuthSession, AuthUser, LoginCredentials, UserRole } from '@/types';

const DEMO_SESSION_KEY = 'esa_demo_preview_role';

function getDemoUserByRole(role: UserRole): AuthUser {
  return role === 'hr' ? DEMO_HR_USER : DEMO_EMPLOYEE_USER;
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<AuthSession | null>(null);
  const [isInitializing, setIsInitializing] = useState<boolean>(true);
  const [sessionExpiredNotice, setSessionExpiredNotice] = useState<string | null>(null);

  useEffect(() => {
    const unsubscribe = onUnauthorizedResponse(() => {
      setSession((prev) => {
        if (prev && !prev.isDemoPreview) {
          setSessionExpiredNotice(
            'Your session has expired or is no longer valid. Please sign in again.'
          );
          return null;
        }
        return prev;
      });
    });
    return unsubscribe;
  }, []);

  useEffect(() => {
    let active = true;

    async function hydrateSession() {
      const token = getStoredAccessToken();
      if (token) {
        try {
          const user = await authService.getCurrentUser();
          if (active) {
            setSession({
              user,
              accessToken: token,
              isDemoPreview: false,
              rememberMe: Boolean(window.localStorage.getItem(TOKEN_STORAGE_KEY)),
            });
          }
        } catch {
          clearStoredAccessToken();
          if (active) {
            setSession(null);
            setSessionExpiredNotice(
              'Your previous session expired or could not be verified. Please sign in again.'
            );
          }
        } finally {
          if (active) setIsInitializing(false);
        }
        return;
      }

      const demoRole = window.sessionStorage.getItem(DEMO_SESSION_KEY) as UserRole | null;
      if (demoRole === 'employee' || demoRole === 'hr') {
        if (active) {
          setSession({
            user: getDemoUserByRole(demoRole),
            accessToken: 'demo-preview-session',
            isDemoPreview: true,
            rememberMe: false,
          });
        }
      }

      if (active) setIsInitializing(false);
    }

    void hydrateSession();
    return () => {
      active = false;
    };
  }, []);

  const clearSessionExpiredNotice = useCallback(() => {
    setSessionExpiredNotice(null);
  }, []);

  const login = useCallback(async (credentials: LoginCredentials): Promise<AuthUser> => {
    window.sessionStorage.removeItem(DEMO_SESSION_KEY);
    setSessionExpiredNotice(null);
    const result = await authService.login(credentials);
    setSession({
      user: result.user,
      accessToken: result.accessToken,
      isDemoPreview: false,
      rememberMe: credentials.rememberMe,
    });
    return result.user;
  }, []);

  const enterDemoPreview = useCallback((role: UserRole): AuthUser => {
    clearStoredAccessToken();
    setSessionExpiredNotice(null);
    window.sessionStorage.setItem(DEMO_SESSION_KEY, role);
    const demoUser = getDemoUserByRole(role);
    setSession({
      user: demoUser,
      accessToken: 'demo-preview-session',
      isDemoPreview: true,
      rememberMe: false,
    });
    return demoUser;
  }, []);

  const logout = useCallback(async (): Promise<void> => {
    const wasDemo = session?.isDemoPreview ?? false;
    window.sessionStorage.removeItem(DEMO_SESSION_KEY);
    setSessionExpiredNotice(null);
    if (!wasDemo && getStoredAccessToken()) {
      await authService.logout();
    } else {
      clearStoredAccessToken();
    }
    setSession(null);
  }, [session?.isDemoPreview]);

  const value = useMemo<AuthContextValue>(
    () => ({
      session,
      user: session?.user ?? null,
      isAuthenticated: Boolean(session?.user),
      isDemoPreview: session?.isDemoPreview ?? false,
      isInitializing,
      sessionExpiredNotice,
      clearSessionExpiredNotice,
      login,
      enterDemoPreview,
      logout,
    }),
    [
      session,
      isInitializing,
      sessionExpiredNotice,
      clearSessionExpiredNotice,
      login,
      enterDemoPreview,
      logout,
    ]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
