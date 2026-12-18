import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { AxiosAdapter, AxiosResponse } from 'axios';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AppRoutes } from '@/App';
import { AuthProvider } from '@/context/AuthContext';
import { apiClient, TOKEN_STORAGE_KEY } from '@/services/apiClient';
import type { AuthUser, LeaveBalance, LeaveRequest } from '@/types';

const EMPLOYEE_USER: AuthUser = {
  id: 'emp-1114',
  employeeCode: 'EMP-1114',
  name: 'Rohan Verma',
  email: 'rohan.verma@acme-enterprise.demo',
  role: 'employee',
  title: 'Platform Engineer',
  department: 'Engineering',
};

const SEEDED_BALANCE: LeaveBalance = {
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
};

const INITIAL_REQUESTS: LeaveRequest[] = [
  {
    id: 'LR-2026-043',
    employeeId: 'emp-1114',
    employeeName: 'Rohan Verma',
    department: 'Engineering',
    leaveType: 'Casual Leave',
    startDate: '2026-12-21',
    endDate: '2026-12-21',
    days: 1,
    reason: 'Personal banking appointment',
    status: 'Pending',
    submittedAt: '2026-12-16T11:05:00Z',
    reviewedBy: 'Priya Sharma',
    decisionNote: 'Under review for year-end schedule.',
  },
];

const originalAdapter = apiClient.defaults.adapter;

function mockAxiosAdapter(
  handler: (config: Parameters<AxiosAdapter>[0]) => Promise<AxiosResponse> | AxiosResponse
) {
  apiClient.defaults.adapter = async (config) => handler(config);
}

function renderAuthenticatedEmployee(initialRoute = '/employee') {
  window.sessionStorage.setItem(TOKEN_STORAGE_KEY, 'jwt-rohan-token');
  return render(
    <AuthProvider>
      <MemoryRouter initialEntries={[initialRoute]}>
        <AppRoutes />
      </MemoryRouter>
    </AuthProvider>
  );
}

afterEach(() => {
  apiClient.defaults.adapter = originalAdapter;
  vi.restoreAllMocks();
});

function findBalanceSpan(pattern: RegExp) {
  return screen.findByText(
    (_content, element) =>
      element?.tagName === 'SPAN' &&
      element.className.includes('tabular-nums') &&
      pattern.test(element.textContent ?? '')
  );
}

function getBalanceSpan(pattern: RegExp) {
  return screen.getByText(
    (_content, element) =>
      element?.tagName === 'SPAN' &&
      element.className.includes('tabular-nums') &&
      pattern.test(element.textContent ?? '')
  );
}

describe('Phase 3B Employee Leave Management Integration', () => {
  it('retrieves and displays all three leave categories, total entitlement, and leave history', async () => {
    const user = userEvent.setup();

    mockAxiosAdapter((config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: EMPLOYEE_USER };
      }
      if (config.url === '/employee/leave-balance') {
        expect(config.headers?.Authorization).toBe('Bearer jwt-rohan-token');
        return { status: 200, statusText: 'OK', headers: {}, config, data: SEEDED_BALANCE };
      }
      if (config.url === '/employee/leave-requests') {
        expect(config.headers?.Authorization).toBe('Bearer jwt-rohan-token');
        return { status: 200, statusText: 'OK', headers: {}, config, data: INITIAL_REQUESTS };
      }
      if (config.url === '/employee/tickets' || config.url === '/assistant/conversations') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      throw new Error(`Unexpected request: ${config.url}`);
    });

    renderAuthenticatedEmployee('/employee');

    // Quick rail displays Total Remaining 16 / 16d and categories
    expect(await findBalanceSpan(/16\s*\/\s*16d/i)).toBeInTheDocument();
    expect(getBalanceSpan(/8\s*\/\s*8d/i)).toBeInTheDocument();
    expect(getBalanceSpan(/5\s*\/\s*5d/i)).toBeInTheDocument();
    expect(getBalanceSpan(/3\s*\/\s*3d/i)).toBeInTheDocument();

    // Navigate to Leave & Balances section
    const nav = screen.getByRole('navigation', { name: /workspace navigation/i });
    await user.click(within(nav).getByRole('button', { name: /leave & balances/i }));

    expect(
      await screen.findByRole('heading', { name: /leave balance & submitted requests/i })
    ).toBeInTheDocument();
    expect(screen.getByText('Total Entitlement')).toBeInTheDocument();
    expect(screen.getByText('Annual Leave', { selector: 'p' })).toBeInTheDocument();
    expect(screen.getByText('Sick Leave', { selector: 'p' })).toBeInTheDocument();
    expect(screen.getByText('Casual Leave', { selector: 'p' })).toBeInTheDocument();

    // History item fields
    expect(screen.getByText('LR-2026-043')).toBeInTheDocument();
    expect(screen.getByText(/personal banking appointment/i)).toBeInTheDocument();
    expect(screen.getByText(/under review for year-end schedule\./i)).toBeInTheDocument();
  });

  it('submits a leave request with JWT, omits employeeId, shows success, and refreshes balance + history', async () => {
    const user = userEvent.setup();
    let currentRequests = [...INITIAL_REQUESTS];
    let balanceFetchCount = 0;
    let requestsFetchCount = 0;
    let postedBody: Record<string, unknown> | null = null;

    mockAxiosAdapter((config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: EMPLOYEE_USER };
      }
      if (config.url === '/employee/leave-balance') {
        balanceFetchCount += 1;
        return { status: 200, statusText: 'OK', headers: {}, config, data: SEEDED_BALANCE };
      }
      if (config.url === '/employee/leave-requests' && config.method === 'get') {
        requestsFetchCount += 1;
        return { status: 200, statusText: 'OK', headers: {}, config, data: currentRequests };
      }
      if (config.url === '/employee/tickets' || config.url === '/assistant/conversations') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/employee/tickets' || config.url === '/assistant/conversations') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/employee/leave-requests' && config.method === 'post') {
        expect(config.headers?.Authorization).toBe('Bearer jwt-rohan-token');
        postedBody = JSON.parse(String(config.data)) as Record<string, unknown>;
        const created: LeaveRequest = {
          id: 'LR-2026-NEW99',
          employeeId: 'emp-1114',
          employeeName: 'Rohan Verma',
          department: 'Engineering',
          leaveType: 'Annual Leave',
          startDate: '2026-12-28',
          endDate: '2026-12-29',
          days: 2,
          reason: 'Family winter travel',
          status: 'Pending',
          submittedAt: '2026-12-17T09:00:00Z',
        };
        currentRequests = [created, ...currentRequests];
        return { status: 201, statusText: 'Created', headers: {}, config, data: created };
      }
      throw new Error(`Unexpected request: ${config.method} ${config.url}`);
    });

    renderAuthenticatedEmployee('/employee');
    await findBalanceSpan(/16\s*\/\s*16d/i);

    const nav = screen.getByRole('navigation', { name: /workspace navigation/i });
    await user.click(within(nav).getByRole('button', { name: /leave & balances/i }));

    await user.selectOptions(screen.getByLabelText(/leave type/i), 'Annual Leave');
    await user.type(screen.getByLabelText(/start date/i), '2026-12-28');
    await user.type(screen.getByLabelText(/end date/i), '2026-12-29');
    await user.type(screen.getByLabelText(/reason for leave/i), 'Family winter travel');
    await user.click(screen.getByRole('button', { name: /submit leave request/i }));

    expect(await screen.findByText(/leave request lr-2026-new99/i)).toBeInTheDocument();
    expect(screen.getByText('LR-2026-NEW99')).toBeInTheDocument();

    // Payload never supplies employeeId and refreshes both endpoints
    expect(postedBody).toEqual({
      leaveType: 'Annual Leave',
      startDate: '2026-12-28',
      endDate: '2026-12-29',
      reason: 'Family winter travel',
    });
    expect(balanceFetchCount).toBeGreaterThanOrEqual(2);
    expect(requestsFetchCount).toBeGreaterThanOrEqual(2);
    // Pending request does not artificially deduct remaining balance in UI
    expect(screen.getByText(/0 used of 8 days entitlement/i)).toBeInTheDocument();
  });

  it('validates invalid date ranges client-side and surfaces backend 422 validation errors', async () => {
    const user = userEvent.setup();
    let postAttempted = false;

    mockAxiosAdapter((config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: EMPLOYEE_USER };
      }
      if (config.url === '/employee/leave-balance') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: SEEDED_BALANCE };
      }
      if (config.url === '/employee/leave-requests' && config.method === 'get') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/employee/tickets' || config.url === '/assistant/conversations') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/employee/tickets' || config.url === '/assistant/conversations') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/employee/leave-requests' && config.method === 'post') {
        postAttempted = true;
        return Promise.reject({
          isAxiosError: true,
          config,
          response: {
            status: 422,
            data: {
              detail:
                'Requested 6 day(s) exceeds available Casual Leave balance (3 remaining).',
            },
          },
        });
      }
      throw new Error(`Unexpected request: ${config.url}`);
    });

    renderAuthenticatedEmployee('/employee');
    await screen.findByText(/no leave requests submitted yet/i);

    const nav = screen.getByRole('navigation', { name: /workspace navigation/i });
    await user.click(within(nav).getByRole('button', { name: /leave & balances/i }));

    // Empty state shown when history is []
    expect(screen.getByText(/no leave requests submitted/i)).toBeInTheDocument();

    // 1. Client-side invalid date range
    await user.type(screen.getByLabelText(/start date/i), '2026-12-26');
    await user.type(screen.getByLabelText(/end date/i), '2026-12-24');
    await user.type(screen.getByLabelText(/reason for leave/i), 'Invalid range test');
    await user.click(screen.getByRole('button', { name: /submit leave request/i }));

    expect(
      await screen.findByText(/end date cannot be earlier than start date\./i)
    ).toBeInTheDocument();
    expect(postAttempted).toBe(false);

    // 2. Valid date range triggering backend 422 error
    await user.selectOptions(screen.getByLabelText(/leave type/i), 'Casual Leave');
    await user.clear(screen.getByLabelText(/end date/i));
    await user.type(screen.getByLabelText(/end date/i), '2026-12-31');
    await user.click(screen.getByRole('button', { name: /submit leave request/i }));

    expect(
      await screen.findByText(/exceeds available casual leave balance/i)
    ).toBeInTheDocument();
    expect(postAttempted).toBe(true);
  });

  it('handles network failures during initial leave fetch and leave submission', async () => {
    const user = userEvent.setup();
    let failLoad = true;

    mockAxiosAdapter((config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: EMPLOYEE_USER };
      }
      if (config.url === '/employee/leave-balance' || (config.url === '/employee/leave-requests' && config.method === 'get')) {
        if (failLoad) {
          return Promise.reject({
            isAxiosError: true,
            config,
            message: 'Network Error',
          });
        }
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: config.url === '/employee/leave-balance' ? SEEDED_BALANCE : [],
        };
      }
      if (config.url === '/employee/tickets' || config.url === '/assistant/conversations') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/employee/leave-requests' && config.method === 'post') {
        return Promise.reject({
          isAxiosError: true,
          config,
          message: 'Network Error',
        });
      }
      throw new Error(`Unexpected request: ${config.url}`);
    });

    renderAuthenticatedEmployee('/employee');

    // Initial load error with Retry
    expect(
      await screen.findByText(/unable to reach the authentication service/i)
    ).toBeInTheDocument();

    failLoad = false;
    await user.click(screen.getByRole('button', { name: /retry/i }));
    expect(await findBalanceSpan(/16\s*\/\s*16d/i)).toBeInTheDocument();

    // Navigate to Leave & Balances and trigger network error on submit
    const nav = screen.getByRole('navigation', { name: /workspace navigation/i });
    await user.click(within(nav).getByRole('button', { name: /leave & balances/i }));

    await user.type(screen.getByLabelText(/start date/i), '2026-12-28');
    await user.type(screen.getByLabelText(/end date/i), '2026-12-28');
    await user.type(screen.getByLabelText(/reason for leave/i), 'Personal errand');
    await user.click(screen.getByRole('button', { name: /submit leave request/i }));

    expect(await screen.findByText(/leave submission failed/i)).toBeInTheDocument();
  });
});
