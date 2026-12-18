import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { AxiosAdapter, AxiosResponse } from 'axios';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AppRoutes } from '@/App';
import { AuthProvider } from '@/context/AuthContext';
import { apiClient, TOKEN_STORAGE_KEY } from '@/services/apiClient';
import type { AuthUser, EmployeeRecord } from '@/types';

const HR_USER: AuthUser = {
  id: 'hr-0208',
  employeeCode: 'HR-0208',
  name: 'Priya Sharma',
  email: 'priya.sharma@acme-enterprise.demo',
  role: 'hr',
  title: 'HR Executive',
  department: 'Human Resources',
};

const EMPLOYEE_USER: AuthUser = {
  id: 'emp-1042',
  employeeCode: 'EMP-1042',
  name: 'Arun Kumar',
  email: 'arun.kumar@acme-enterprise.demo',
  role: 'employee',
  title: 'Software Engineer',
  department: 'Engineering',
};

const LIVE_EMPLOYEES: EmployeeRecord[] = [
  {
    id: 'emp-1042',
    employeeCode: 'EMP-1042',
    name: 'Arun Kumar',
    email: 'arun.kumar@acme-enterprise.demo',
    department: 'Engineering',
    title: 'Software Engineer',
    location: 'Bengaluru, IN',
    joinedDate: '2024-03-11',
    leaveBalance: {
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
    activeRequestsCount: 2,
  },
  {
    id: 'emp-1089',
    employeeCode: 'EMP-1089',
    name: 'Meera Nair',
    email: 'meera.nair@acme-enterprise.demo',
    department: 'Product Design',
    title: 'Senior UX Designer',
    location: 'Mumbai, IN',
    joinedDate: '2023-07-19',
    leaveBalance: {
      annualTotal: 8,
      annualUsed: 1,
      annualRemaining: 7,
      sickTotal: 5,
      sickUsed: 0,
      sickRemaining: 5,
      casualTotal: 3,
      casualUsed: 1,
      casualRemaining: 2,
      totalEntitlement: 16,
    },
    activeRequestsCount: 2,
  },
];

const originalAdapter = apiClient.defaults.adapter;

function mockAxiosAdapter(
  handler: (config: Parameters<AxiosAdapter>[0]) => Promise<AxiosResponse> | AxiosResponse
) {
  apiClient.defaults.adapter = async (config) => handler(config);
}

function renderApp(route = '/hr', token: string | null = 'jwt-hr-dir-token') {
  if (token) {
    window.sessionStorage.setItem(TOKEN_STORAGE_KEY, token);
  }
  return render(
    <AuthProvider>
      <MemoryRouter initialEntries={[route]}>
        <AppRoutes />
      </MemoryRouter>
    </AuthProvider>
  );
}

afterEach(() => {
  apiClient.defaults.adapter = originalAdapter;
  window.sessionStorage.clear();
  window.localStorage.clear();
  vi.restoreAllMocks();
});

describe('DEF-UI-001 HR Employee Directory Integration', () => {
  it('displays loading indicator, fetches /hr/employees on authenticated HR session, and renders records', async () => {
    const user = userEvent.setup();
    let employeesRequested = false;
    let resolveEmployees!: (records: EmployeeRecord[]) => void;
    const pendingEmployees = new Promise<EmployeeRecord[]>((resolve) => {
      resolveEmployees = resolve;
    });

    mockAxiosAdapter(async (config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: HR_USER };
      }
      if (config.url === '/hr/leave-requests' || config.url === '/hr/tickets') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/hr/knowledge-base/documents') {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: { items: [], total: 0, page: 1, pageSize: 50, totalPages: 1 },
        };
      }
      if (config.url === '/hr/employees') {
        employeesRequested = true;
        expect(config.headers?.Authorization).toBe('Bearer jwt-hr-dir-token');
        const records = await pendingEmployees;
        return { status: 200, statusText: 'OK', headers: {}, config, data: records };
      }
      throw new Error(`Unexpected request: ${config.url}`);
    });

    renderApp('/hr');
    await screen.findByRole('heading', { name: /hr operations overview/i });

    const nav = screen.getByRole('navigation', { name: /workspace navigation/i });
    await user.click(within(nav).getByRole('button', { name: /employee info/i }));

    expect(employeesRequested).toBe(true);
    expect(screen.getByText(/loading employee directory/i)).toBeInTheDocument();

    resolveEmployees(LIVE_EMPLOYEES);

    expect(await screen.findByText('Arun Kumar')).toBeInTheDocument();
    expect(screen.getByText('Meera Nair')).toBeInTheDocument();
    expect(screen.getByText(/EMP-1042/)).toBeInTheDocument();
    expect(screen.getByText(/EMP-1089/)).toBeInTheDocument();
  });

  it('shows empty state when API returns an empty array and recovers from API error on Retry', async () => {
    const user = userEvent.setup();
    let failFirst = true;

    mockAxiosAdapter(async (config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: HR_USER };
      }
      if (config.url === '/hr/leave-requests' || config.url === '/hr/tickets') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/hr/knowledge-base/documents') {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: { items: [], total: 0, page: 1, pageSize: 50, totalPages: 1 },
        };
      }
      if (config.url === '/hr/employees') {
        if (failFirst) {
          return Promise.reject({
            isAxiosError: true,
            config,
            response: { status: 500, data: { detail: 'Directory query failed.' } },
          });
        }
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      throw new Error(`Unexpected request: ${config.url}`);
    });

    renderApp('/hr');
    await screen.findByRole('heading', { name: /hr operations overview/i });

    const nav = screen.getByRole('navigation', { name: /workspace navigation/i });
    await user.click(within(nav).getByRole('button', { name: /employee info/i }));

    expect(await screen.findByText(/unable to load employee directory/i)).toBeInTheDocument();
    expect(screen.getByText(/directory query failed\./i)).toBeInTheDocument();

    failFirst = false;
    await user.click(screen.getByRole('button', { name: /^retry$/i }));

    expect(await screen.findByText(/no employees found/i)).toBeInTheDocument();
  });

  it('preserves isolated demo-preview employee data without calling /hr/employees and blocks employee access to /hr', async () => {
    const user = userEvent.setup();
    let apiCalls = 0;

    mockAxiosAdapter((config) => {
      apiCalls += 1;
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: EMPLOYEE_USER };
      }
      throw new Error(`Unexpected request in demo preview: ${config.url}`);
    });

    // 1. Demo preview uses DEMO_EMPLOYEES without API calls
    renderApp('/login', null);
    await user.click(await screen.findByRole('button', { name: /hr dashboard/i }));
    await screen.findByRole('heading', { name: /hr operations overview/i });

    const nav = screen.getByRole('navigation', { name: /workspace navigation/i });
    await user.click(within(nav).getByRole('button', { name: /employee info/i }));
    expect(await screen.findByText(/employee information directory/i)).toBeInTheDocument();
    expect(apiCalls).toBe(0);
  });

  it('blocks authenticated employee users from accessing /hr and the HR employee directory', async () => {
    let hrDirectoryCalled = false;
    mockAxiosAdapter((config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: EMPLOYEE_USER };
      }
      if (config.url === '/hr/employees') {
        hrDirectoryCalled = true;
      }
      throw new Error(`Unexpected request: ${config.url}`);
    });

    renderApp('/hr', 'jwt-emp-blocked-token');
    expect(await screen.findByRole('heading', { name: /access restricted/i })).toBeInTheDocument();
    expect(hrDirectoryCalled).toBe(false);
  });
});
