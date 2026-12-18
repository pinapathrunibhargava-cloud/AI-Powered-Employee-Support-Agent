import { act, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { AxiosAdapter, AxiosResponse } from 'axios';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AppRoutes } from '@/App';
import { AuthProvider } from '@/context/AuthContext';
import { apiClient, getStoredAccessToken, TOKEN_STORAGE_KEY } from '@/services/apiClient';
import type { AuthUser } from '@/types';

const EMPLOYEE_USER: AuthUser = {
  id: 'emp-1042',
  employeeCode: 'EMP-1042',
  name: 'Arun Kumar',
  email: 'arun.kumar@acme-enterprise.demo',
  role: 'employee',
  title: 'Software Engineer',
  department: 'Engineering',
};

const HR_USER: AuthUser = {
  id: 'hr-0208',
  employeeCode: 'HR-0208',
  name: 'Priya Sharma',
  email: 'priya.sharma@acme-enterprise.demo',
  role: 'hr',
  title: 'HR Executive',
  department: 'Human Resources',
};

const originalAdapter = apiClient.defaults.adapter;

function renderWithAuth(initialRoute = '/login') {
  return render(
    <AuthProvider>
      <MemoryRouter initialEntries={[initialRoute]}>
        <AppRoutes />
      </MemoryRouter>
    </AuthProvider>
  );
}

function mockAxiosAdapter(
  handler: (config: Parameters<AxiosAdapter>[0]) => Promise<AxiosResponse> | AxiosResponse
) {
  apiClient.defaults.adapter = async (config) => handler(config);
}

afterEach(() => {
  apiClient.defaults.adapter = originalAdapter;
  vi.restoreAllMocks();
});

describe('Phase 3A Authentication & Role Integration', () => {
  it('authenticates an employee via /auth/login + /auth/me, stores JWT, and navigates to /employee', async () => {
    const user = userEvent.setup();
    const calledUrls: string[] = [];

    mockAxiosAdapter((config) => {
      calledUrls.push(`${config.method?.toUpperCase()} ${config.url}`);
      if (config.url === '/auth/login') {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: {
            accessToken: 'jwt-emp-token',
            tokenType: 'bearer',
            user: EMPLOYEE_USER,
          },
        };
      }
      if (config.url === '/auth/me') {
        expect(config.headers?.Authorization).toBe('Bearer jwt-emp-token');
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: EMPLOYEE_USER,
        };
      }
      if (config.url === '/employee/leave-balance') {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: {
            annualTotal: 8,
            annualUsed: 2,
            annualRemaining: 6,
            sickTotal: 5,
            sickUsed: 1,
            sickRemaining: 4,
            casualTotal: 3,
            casualUsed: 0,
            casualRemaining: 3,
            totalEntitlement: 16,
          },
        };
      }
      if (config.url === '/employee/leave-requests') {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: [],
        };
      }
      if (config.url === '/employee/tickets' || config.url === '/assistant/conversations') {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: [],
        };
      }
      throw new Error(`Unexpected call: ${config.url}`);
    });

    renderWithAuth('/login');

    await user.type(
      screen.getByLabelText(/corporate email/i),
      'arun.kumar@acme-enterprise.demo'
    );
    await user.type(screen.getByLabelText(/^password$/i), 'Employee@2026');
    await user.click(screen.getByRole('button', { name: /sign in/i }));

    expect(
      await screen.findByRole('heading', { name: /ai employee support assistant/i })
    ).toBeInTheDocument();
    expect(calledUrls.slice(0, 2)).toEqual(['POST /auth/login', 'GET /auth/me']);
    expect(getStoredAccessToken()).toBe('jwt-emp-token');
    expect(window.sessionStorage.getItem(TOKEN_STORAGE_KEY)).toBe('jwt-emp-token');
  });

  it('authenticates an HR user, respects rememberMe storage, and navigates to /hr', async () => {
    const user = userEvent.setup();

    mockAxiosAdapter((config) => {
      if (config.url === '/auth/login') {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: {
            accessToken: 'jwt-hr-token',
            tokenType: 'bearer',
            user: HR_USER,
          },
        };
      }
      if (config.url === '/auth/me') {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: HR_USER,
        };
      }
      if (config.url === '/hr/leave-requests') {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: [],
        };
      }
      if (config.url === '/hr/tickets') {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: [],
        };
      }
      throw new Error(`Unexpected call: ${config.url}`);
    });

    renderWithAuth('/login');

    await user.type(
      screen.getByLabelText(/corporate email/i),
      'priya.sharma@acme-enterprise.demo'
    );
    await user.type(screen.getByLabelText(/^password$/i), 'HrAdmin@2026');
    await user.click(screen.getByRole('checkbox', { name: /remember me/i }));
    await user.click(screen.getByRole('button', { name: /sign in/i }));

    expect(
      await screen.findByRole('heading', { name: /hr operations overview/i })
    ).toBeInTheDocument();
    expect(window.localStorage.getItem(TOKEN_STORAGE_KEY)).toBe('jwt-hr-token');
  });

  it('displays error message for invalid credentials and does not store token', async () => {
    const user = userEvent.setup();

    mockAxiosAdapter((config) => {
      return Promise.reject({
        isAxiosError: true,
        config,
        response: {
          status: 401,
          data: { detail: 'Invalid email or password.' },
        },
      });
    });

    renderWithAuth('/login');

    await user.type(
      screen.getByLabelText(/corporate email/i),
      'arun.kumar@acme-enterprise.demo'
    );
    await user.type(screen.getByLabelText(/^password$/i), 'WrongPassword');
    await user.click(screen.getByRole('button', { name: /sign in/i }));

    expect(await screen.findByText(/invalid email or password\./i)).toBeInTheDocument();
    expect(getStoredAccessToken()).toBeNull();
  });

  it('handles backend connection failure gracefully without falling back to demo auth', async () => {
    const user = userEvent.setup();

    mockAxiosAdapter((config) => {
      return Promise.reject({
        isAxiosError: true,
        config,
        message: 'Network Error',
      });
    });

    renderWithAuth('/login');

    await user.type(
      screen.getByLabelText(/corporate email/i),
      'arun.kumar@acme-enterprise.demo'
    );
    await user.type(screen.getByLabelText(/^password$/i), 'Employee@2026');
    await user.click(screen.getByRole('button', { name: /sign in/i }));

    expect(
      await screen.findByText(/unable to reach the authentication service/i)
    ).toBeInTheDocument();
    expect(getStoredAccessToken()).toBeNull();
    expect(
      screen.getByRole('heading', { name: /sign in to your account/i })
    ).toBeInTheDocument();
  });

  it('redirects unauthenticated users away from protected routes and enforces role isolation', async () => {
    renderWithAuth('/hr');
    expect(
      await screen.findByRole('heading', { name: /sign in to your account/i })
    ).toBeInTheDocument();

    // Authenticated HR user cannot access /employee
    window.sessionStorage.setItem(TOKEN_STORAGE_KEY, 'jwt-hr-token');
    mockAxiosAdapter((config) => {
      if (config.url === '/auth/me') {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: HR_USER,
        };
      }
      if (config.url === '/hr/leave-requests') {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: [],
        };
      }
      if (config.url === '/hr/tickets') {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: [],
        };
      }
      throw new Error(`Unexpected call: ${config.url}`);
    });

    renderWithAuth('/employee');
    expect(
      await screen.findByRole('heading', { name: /access restricted/i })
    ).toBeInTheDocument();

    // Authenticated Employee cannot access /hr
    window.sessionStorage.setItem(TOKEN_STORAGE_KEY, 'jwt-emp-token');
    mockAxiosAdapter((config) => {
      if (config.url === '/auth/me') {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: EMPLOYEE_USER,
        };
      }
      throw new Error(`Unexpected call: ${config.url}`);
    });

    renderWithAuth('/hr');
    expect(
      await screen.findByRole('heading', { name: /access restricted/i })
    ).toBeInTheDocument();
  });

  it('redirects authenticated user from /login to their role dashboard and supports logout', async () => {
    const user = userEvent.setup();
    let logoutCalled = false;

    window.sessionStorage.setItem(TOKEN_STORAGE_KEY, 'jwt-emp-token');
    mockAxiosAdapter((config) => {
      if (config.url === '/auth/me') {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: EMPLOYEE_USER,
        };
      }
      if (config.url === '/auth/logout') {
        logoutCalled = true;
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: { message: 'Signed out successfully.' },
        };
      }
      if (config.url === '/employee/leave-balance') {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: {
            annualTotal: 8,
            annualUsed: 0,
            annualRemaining: 8,
            sickTotal: 5,
            sickUsed: 0,
            sickRemaining: 5,
            casualTotal: 3,
            casualUsed: 0,
            casualRemaining: 3,
            totalEntitlement: 16,
          },
        };
      }
      if (config.url === '/employee/leave-requests') {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: [],
        };
      }
      if (config.url === '/employee/tickets' || config.url === '/assistant/conversations') {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: [],
        };
      }
      throw new Error(`Unexpected call: ${config.url}`);
    });

    renderWithAuth('/login');
    expect(
      await screen.findByRole('heading', { name: /ai employee support assistant/i })
    ).toBeInTheDocument();

    await user.click(screen.getAllByRole('button', { name: /sign out/i })[0]);

    expect(
      await screen.findByRole('heading', { name: /sign in to your account/i })
    ).toBeInTheDocument();
    expect(logoutCalled).toBe(true);
    expect(getStoredAccessToken()).toBeNull();
  });

  it('clears expired token on startup /auth/me 401 and displays session-expired notice', async () => {
    window.localStorage.setItem(TOKEN_STORAGE_KEY, 'expired-jwt-token');
    mockAxiosAdapter((config) => {
      if (config.url === '/auth/me') {
        return Promise.reject({
          isAxiosError: true,
          config,
          response: {
            status: 401,
            data: { detail: 'Invalid or expired authentication token.' },
          },
        });
      }
      throw new Error(`Unexpected call: ${config.url}`);
    });

    renderWithAuth('/employee');

    expect(
      await screen.findByRole('heading', { name: /sign in to your account/i })
    ).toBeInTheDocument();
    await waitFor(() => {
      expect(getStoredAccessToken()).toBeNull();
    });
    expect(
      screen.getByText(/your previous session expired or could not be verified/i)
    ).toBeInTheDocument();
  });

  it('logs out and redirects to /login when an authenticated API call returns 401 mid-session', async () => {
    let expireNextRequest = false;
    window.sessionStorage.setItem(TOKEN_STORAGE_KEY, 'active-token-about-to-expire');
    mockAxiosAdapter((config) => {
      if (config.url === '/auth/me') {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: EMPLOYEE_USER,
        };
      }
      if (!expireNextRequest && config.url === '/employee/leave-balance') {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: {
            annualTotal: 8,
            annualUsed: 0,
            annualRemaining: 8,
            sickTotal: 5,
            sickUsed: 0,
            sickRemaining: 5,
            casualTotal: 3,
            casualUsed: 0,
            casualRemaining: 3,
            totalEntitlement: 16,
          },
        };
      }
      if (!expireNextRequest && config.url === '/employee/leave-requests') {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: [],
        };
      }
      if (!expireNextRequest && (config.url === '/employee/tickets' || config.url === '/assistant/conversations')) {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: [],
        };
      }
      return Promise.reject({
        isAxiosError: true,
        config,
        response: {
          status: 401,
          data: { detail: 'Invalid or expired authentication token.' },
        },
      });
    });

    renderWithAuth('/employee');
    expect(
      await screen.findByRole('heading', { name: /ai employee support assistant/i })
    ).toBeInTheDocument();

    expireNextRequest = true;
    // Simulate a protected API call returning 401 mid-session
    await act(async () => {
      await expect(apiClient.get('/employee/leave-balance')).rejects.toBeDefined();
    });

    expect(
      await screen.findByRole('heading', { name: /sign in to your account/i })
    ).toBeInTheDocument();
    expect(getStoredAccessToken()).toBeNull();
    expect(
      screen.getByText(/your session has expired or is no longer valid/i)
    ).toBeInTheDocument();
  });
});
