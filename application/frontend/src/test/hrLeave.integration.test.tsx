import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { AxiosAdapter, AxiosResponse } from 'axios';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AppRoutes } from '@/App';
import { AuthProvider } from '@/context/AuthContext';
import { apiClient, TOKEN_STORAGE_KEY } from '@/services/apiClient';
import type { AuthUser, LeaveRequest } from '@/types';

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

const INITIAL_HR_LEAVE_REQUESTS: LeaveRequest[] = [
  {
    id: 'LR-2026-041',
    employeeId: 'emp-1042',
    employeeCode: 'EMP-1042',
    employeeName: 'Arun Kumar',
    department: 'Engineering',
    leaveType: 'Annual Leave',
    startDate: '2026-12-28',
    endDate: '2026-12-30',
    days: 3,
    reason: 'Year-end family travel',
    status: 'Pending',
    submittedAt: '2026-12-15T09:30:00Z',
  },
  {
    id: 'LR-2026-042',
    employeeId: 'emp-1089',
    employeeCode: 'EMP-1089',
    employeeName: 'Meera Nair',
    department: 'Product Design',
    leaveType: 'Annual Leave',
    startDate: '2026-12-22',
    endDate: '2026-12-24',
    days: 3,
    reason: 'Planned winter vacation',
    status: 'Pending',
    submittedAt: '2026-12-15T14:12:00Z',
  },
  {
    id: 'LR-2026-034',
    employeeId: 'emp-1042',
    employeeCode: 'EMP-1042',
    employeeName: 'Arun Kumar',
    department: 'Engineering',
    leaveType: 'Sick Leave',
    startDate: '2026-11-12',
    endDate: '2026-11-12',
    days: 1,
    reason: 'Seasonal flu and medical rest',
    status: 'Approved',
    submittedAt: '2026-11-12T07:45:00Z',
    reviewedBy: 'Priya Sharma',
    decisionNote: 'Approved under standard sick leave policy.',
  },
  {
    id: 'LR-2026-039',
    employeeId: 'emp-1156',
    employeeCode: 'EMP-1156',
    employeeName: 'Kavya Iyer',
    department: 'Finance & Operations',
    leaveType: 'Casual Leave',
    startDate: '2026-12-29',
    endDate: '2026-12-29',
    days: 1,
    reason: 'Year-end personal trip',
    status: 'Rejected',
    submittedAt: '2026-12-10T16:20:00Z',
    reviewedBy: 'Priya Sharma',
    decisionNote: 'Quarter-end close coverage required.',
  },
];

const originalAdapter = apiClient.defaults.adapter;

function mockAxiosAdapter(
  handler: (config: Parameters<AxiosAdapter>[0]) => Promise<AxiosResponse> | AxiosResponse
) {
  apiClient.defaults.adapter = async (config) => handler(config);
}

function renderHrDashboard(route = '/hr') {
  window.sessionStorage.setItem(TOKEN_STORAGE_KEY, 'jwt-hr-token');
  return render(
    <AuthProvider>
      <MemoryRouter initialEntries={[route]}>
        <AppRoutes />
      </MemoryRouter>
    </AuthProvider>
  );
}

function getOverviewStatValue(label: string): string | null {
  const labelEl = screen.getByText(label);
  const cardContent = labelEl.parentElement;
  return cardContent?.querySelectorAll('p')[1]?.textContent ?? null;
}

afterEach(() => {
  apiClient.defaults.adapter = originalAdapter;
  vi.restoreAllMocks();
});

describe('Phase 3C HR Leave Management Integration', () => {
  it('retrieves HR leave requests, displays overview statistics, and filters Pending/Approved/Rejected', async () => {
    const user = userEvent.setup();

    mockAxiosAdapter((config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: HR_USER };
      }
      if (config.url === '/hr/leave-requests') {
        expect(config.headers?.Authorization).toBe('Bearer jwt-hr-token');
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: INITIAL_HR_LEAVE_REQUESTS,
        };
      }
      if (config.url === '/hr/tickets') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      throw new Error(`Unexpected request: ${config.url}`);
    });

    renderHrDashboard('/hr');

    expect(await screen.findByText('LR-2026-041')).toBeInTheDocument();
    expect(screen.getByText(/EMP-1042/)).toBeInTheDocument();
    expect(screen.getByText(/EMP-1089/)).toBeInTheDocument();

    // Real overview counts: 4 total, 2 pending, 1 approved, 1 rejected
    expect(getOverviewStatValue('Total Leave Requests')).toBe('4');
    expect(getOverviewStatValue('Pending Requests')).toBe('2');
    expect(getOverviewStatValue('Approved Requests')).toBe('1');
    expect(getOverviewStatValue('Rejected Requests')).toBe('1');

    // Navigate to Leave Requests tab and test status filters
    const nav = screen.getByRole('navigation', { name: /workspace navigation/i });
    await user.click(within(nav).getByRole('button', { name: /leave requests/i }));

    expect(screen.getByText('LR-2026-041')).toBeInTheDocument();
    expect(screen.getByText('LR-2026-034')).toBeInTheDocument();
    expect(screen.getByText('LR-2026-039')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /^Pending$/i }));
    expect(screen.getByText('LR-2026-041')).toBeInTheDocument();
    expect(screen.queryByText('LR-2026-034')).not.toBeInTheDocument();
    expect(screen.queryByText('LR-2026-039')).not.toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /^Approved$/i }));
    expect(screen.getByText('LR-2026-034')).toBeInTheDocument();
    expect(screen.queryByText('LR-2026-041')).not.toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /^Rejected$/i }));
    expect(screen.getByText('LR-2026-039')).toBeInTheDocument();
    expect(screen.queryByText('LR-2026-034')).not.toBeInTheDocument();
  });

  it('approves and rejects leave requests, requires rejection remarks, and refreshes list & stats', async () => {
    const user = userEvent.setup();
    let leaveStore = INITIAL_HR_LEAVE_REQUESTS.map((r) => ({ ...r }));
    let getListCount = 0;

    mockAxiosAdapter((config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: HR_USER };
      }
      if (config.url === '/hr/leave-requests' && config.method === 'get') {
        getListCount += 1;
        return { status: 200, statusText: 'OK', headers: {}, config, data: leaveStore };
      }
      if (config.url === '/hr/tickets') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/hr/tickets') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url?.startsWith('/hr/leave-requests/') && config.method === 'patch') {
        const reqId = config.url.split('/').pop()!;
        const body = JSON.parse(String(config.data)) as {
          status: 'Approved' | 'Rejected';
          decisionNote?: string;
        };
        leaveStore = leaveStore.map((item) =>
          item.id === reqId
            ? {
                ...item,
                status: body.status,
                decisionNote: body.decisionNote,
                reviewedBy: 'Priya Sharma',
                reviewedAt: '2026-12-17T10:00:00Z',
              }
            : item
        );
        const updated = leaveStore.find((item) => item.id === reqId)!;
        return { status: 200, statusText: 'OK', headers: {}, config, data: updated };
      }
      throw new Error(`Unexpected request: ${config.method} ${config.url}`);
    });

    renderHrDashboard('/hr');
    await screen.findByText('LR-2026-041');

    const nav = screen.getByRole('navigation', { name: /workspace navigation/i });
    await user.click(within(nav).getByRole('button', { name: /leave requests/i }));

    // 1. Approve first pending request (LR-2026-041)
    const row41 = screen.getByText('LR-2026-041').closest('tr')!;
    await user.click(within(row41).getByRole('button', { name: /approve/i }));
    await user.type(
      screen.getByLabelText(/hr decision note/i),
      'Approved with team coverage.'
    );
    await user.click(screen.getByRole('button', { name: /confirm approval/i }));

    expect(
      await screen.findByText(/leave request lr-2026-041.*has been approved/i)
    ).toBeInTheDocument();

    // 2. Reject second pending request (LR-2026-042) — requires rejection remarks
    const row42 = screen.getByText('LR-2026-042').closest('tr')!;
    await user.click(within(row42).getByRole('button', { name: /reject/i }));
    await user.click(screen.getByRole('button', { name: /confirm rejection/i }));
    expect(
      await screen.findByText(/please enter rejection remarks/i)
    ).toBeInTheDocument();

    await user.type(
      screen.getByLabelText(/rejection remarks/i),
      'Peak sprint release requires design sign-off.'
    );
    await user.click(screen.getByRole('button', { name: /confirm rejection/i }));

    expect(
      await screen.findByText(/leave request lr-2026-042.*has been rejected/i)
    ).toBeInTheDocument();
    expect(getListCount).toBeGreaterThanOrEqual(3);

    // Return to Overview and verify updated statistics (0 pending, 2 approved, 2 rejected)
    await user.click(within(nav).getByRole('button', { name: /overview/i }));
    expect(getOverviewStatValue('Total Leave Requests')).toBe('4');
    expect(getOverviewStatValue('Pending Requests')).toBe('0');
    expect(getOverviewStatValue('Approved Requests')).toBe('2');
    expect(getOverviewStatValue('Rejected Requests')).toBe('2');
  });

  it('surfaces duplicate decision 422 errors and handles network failure with retry', async () => {
    const user = userEvent.setup();
    let failInitialLoad = true;

    mockAxiosAdapter((config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: HR_USER };
      }
      if (config.url === '/hr/leave-requests' && config.method === 'get') {
        if (failInitialLoad) {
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
          data: [INITIAL_HR_LEAVE_REQUESTS[0]],
        };
      }
      if (config.url === '/hr/tickets') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url?.startsWith('/hr/leave-requests/') && config.method === 'patch') {
        return Promise.reject({
          isAxiosError: true,
          config,
          response: {
            status: 422,
            data: { detail: 'Leave request LR-2026-041 has already been Approved.' },
          },
        });
      }
      throw new Error(`Unexpected request: ${config.url}`);
    });

    renderHrDashboard('/hr');

    // Initial network error + Retry
    expect(
      await screen.findByText(/unable to load leave requests/i)
    ).toBeInTheDocument();
    failInitialLoad = false;
    await user.click(screen.getByRole('button', { name: /retry/i }));

    expect(await screen.findByText('LR-2026-041')).toBeInTheDocument();

    // Attempt approval that backend rejects as duplicate decision (422)
    const row = screen.getByText('LR-2026-041').closest('tr')!;
    await user.click(within(row).getByRole('button', { name: /^approve$/i }));
    await user.click(screen.getByRole('button', { name: /confirm approval/i }));

    expect(
      await screen.findByText(/leave request lr-2026-041 has already been approved\./i)
    ).toBeInTheDocument();
  });

  it('blocks an authenticated employee from accessing /hr', async () => {
    window.sessionStorage.setItem(TOKEN_STORAGE_KEY, 'jwt-emp-token');
    mockAxiosAdapter((config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: EMPLOYEE_USER };
      }
      throw new Error(`Unexpected request: ${config.url}`);
    });

    render(
      <AuthProvider>
        <MemoryRouter initialEntries={['/hr']}>
          <AppRoutes />
        </MemoryRouter>
      </AuthProvider>
    );

    expect(
      await screen.findByRole('heading', { name: /access restricted/i })
    ).toBeInTheDocument();
  });
});
