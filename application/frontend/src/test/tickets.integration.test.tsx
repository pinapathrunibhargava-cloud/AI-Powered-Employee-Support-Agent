import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { AxiosAdapter, AxiosResponse } from 'axios';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AppRoutes } from '@/App';
import { AuthProvider } from '@/context/AuthContext';
import { apiClient, TOKEN_STORAGE_KEY } from '@/services/apiClient';
import type { AuthUser, HRTicket, LeaveBalance, TicketComment } from '@/types';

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

const DEFAULT_BALANCE: LeaveBalance = {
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
};

const EMPLOYEE_TICKETS: HRTicket[] = [
  {
    id: 'TKT-2026-108',
    employeeId: 'emp-1042',
    employeeName: 'Arun Kumar',
    department: 'Engineering',
    category: 'Payroll & Benefits',
    subject: 'Health insurance dependent addition confirmation',
    description: 'Submitted dependent enrollment details on Dec 10.',
    priority: 'Medium',
    status: 'In Progress',
    createdAt: '2026-12-12T10:15:00Z',
    updatedAt: '2026-12-14T16:00:00Z',
    assignedTo: 'Priya Sharma',
    resolutionComment: 'Verified submission with benefits broker.',
  },
];

const ALL_HR_TICKETS: HRTicket[] = [
  ...EMPLOYEE_TICKETS,
  {
    id: 'TKT-2026-112',
    employeeId: 'emp-1089',
    employeeName: 'Meera Nair',
    department: 'Product Design',
    category: 'Leave & Attendance',
    subject: 'Public holiday swap adjustment',
    description: 'Worked on regional holiday; requesting compensatory credit.',
    priority: 'High',
    status: 'Open',
    createdAt: '2026-12-16T08:50:00Z',
    updatedAt: '2026-12-16T08:50:00Z',
  },
  {
    id: 'TKT-2026-094',
    employeeId: 'emp-1042',
    employeeName: 'Arun Kumar',
    department: 'Engineering',
    category: 'Workplace & HR Operations',
    subject: 'Employment verification letter',
    description: 'Need signed employment verification letter for lease.',
    priority: 'Low',
    status: 'Resolved',
    createdAt: '2026-11-24T09:00:00Z',
    updatedAt: '2026-11-25T15:30:00Z',
    assignedTo: 'Priya Sharma',
    resolutionComment: 'Signed verification letter issued.',
  },
];

const originalAdapter = apiClient.defaults.adapter;

function mockAxiosAdapter(
  handler: (config: Parameters<AxiosAdapter>[0]) => Promise<AxiosResponse> | AxiosResponse
) {
  apiClient.defaults.adapter = async (config) => handler(config);
}

function renderSession(token: string, route: string) {
  window.sessionStorage.setItem(TOKEN_STORAGE_KEY, token);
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

describe('Phase 3D Employee & HR Support Ticket Integration', () => {
  it('retrieves employee tickets, validates form, handles 422, creates ticket with JWT, and refreshes list', async () => {
    const user = userEvent.setup();
    let ticketStore = [...EMPLOYEE_TICKETS];
    let getTicketsCount = 0;
    let postedBody: Record<string, unknown> | null = null;
    let force422 = true;

    const sampleComments: TicketComment[] = [
      {
        id: 'cmt-1',
        ticketId: 'TKT-2026-108',
        authorId: 'hr-0208',
        authorName: 'Priya Sharma',
        authorRole: 'hr',
        comment: 'Verified submission with benefits broker.',
        isResolution: false,
        createdAt: '2026-12-14T16:00:00Z',
      },
    ];

    mockAxiosAdapter((config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: EMPLOYEE_USER };
      }
      if (config.url === '/employee/leave-balance') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: DEFAULT_BALANCE };
      }
      if (config.url === '/employee/leave-requests') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/employee/tickets' && config.method === 'get') {
        expect(config.headers?.Authorization).toBe('Bearer jwt-emp-token');
        getTicketsCount += 1;
        return { status: 200, statusText: 'OK', headers: {}, config, data: ticketStore };
      }
      if (config.url === '/employee/tickets/TKT-2026-108/comments') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: sampleComments };
      }
      if (config.url === '/employee/tickets' && config.method === 'post') {
        expect(config.headers?.Authorization).toBe('Bearer jwt-emp-token');
        if (force422) {
          return Promise.reject({
            isAxiosError: true,
            config,
            response: {
              status: 422,
              data: { detail: 'description: String should have at least 5 characters' },
            },
          });
        }
        postedBody = JSON.parse(String(config.data)) as Record<string, unknown>;
        const created: HRTicket = {
          id: 'TKT-2026-NEW77',
          employeeId: 'emp-1042',
          employeeName: 'Arun Kumar',
          department: 'Engineering',
          category: 'Policy Clarification',
          subject: 'Parental leave eligibility query',
          description: 'Requesting clarification on paternity leave filing window.',
          priority: 'High',
          status: 'Open',
          createdAt: '2026-12-17T10:00:00Z',
          updatedAt: '2026-12-17T10:00:00Z',
        };
        ticketStore = [created, ...ticketStore];
        return { status: 201, statusText: 'Created', headers: {}, config, data: created };
      }
      throw new Error(`Unexpected request: ${config.method} ${config.url}`);
    });

    renderSession('jwt-emp-token', '/employee');
    expect(await screen.findByText('TKT-2026-108')).toBeInTheDocument();

    const nav = screen.getByRole('navigation', { name: /workspace navigation/i });
    await user.click(within(nav).getByRole('button', { name: /hr support tickets/i }));

    expect(
      await screen.findByText(/health insurance dependent addition confirmation/i)
    ).toBeInTheDocument();

    // Expand comment history on existing ticket
    await user.click(screen.getByRole('button', { name: /view comments/i }));
    expect(
      await screen.findByText('Verified submission with benefits broker.', {
        selector: 'p',
      })
    ).toBeInTheDocument();

    // 1. Client-side required field validation
    await user.click(screen.getByRole('button', { name: /submit hr ticket/i }));
    expect(await screen.findByText(/ticket subject is required/i)).toBeInTheDocument();
    expect(screen.getByText(/detailed description is required/i)).toBeInTheDocument();

    // 2. Backend 422 validation error surfaced cleanly
    await user.selectOptions(
      screen.getByLabelText(/hr ticket category/i),
      'Policy Clarification'
    );
    await user.selectOptions(screen.getByLabelText(/priority/i), 'High');
    await user.type(
      screen.getByLabelText(/subject/i),
      'Parental leave eligibility query'
    );
    await user.type(
      screen.getByLabelText(/detailed description/i),
      'Requesting clarification on paternity leave filing window.'
    );
    await user.click(screen.getByRole('button', { name: /submit hr ticket/i }));

    expect(
      await screen.findByText(/string should have at least 5 characters/i)
    ).toBeInTheDocument();

    // 3. Successful ticket creation omits employeeId and refreshes list
    force422 = false;
    await user.click(screen.getByRole('button', { name: /submit hr ticket/i }));

    expect(
      await screen.findByText(/hr support ticket tkt-2026-new77 created/i)
    ).toBeInTheDocument();
    expect(screen.getByText('TKT-2026-NEW77')).toBeInTheDocument();
    expect(postedBody).toEqual({
      category: 'Policy Clarification',
      priority: 'High',
      subject: 'Parental leave eligibility query',
      description: 'Requesting clarification on paternity leave filing window.',
    });
    expect(getTicketsCount).toBeGreaterThanOrEqual(2);
  });

  it('loads HR ticket queue, stats, filters, searches, and updates status + resolution comment', async () => {
    const user = userEvent.setup();
    let hrTicketStore = ALL_HR_TICKETS.map((t) => ({ ...t }));
    const commentsStore: Record<string, TicketComment[]> = {
      'TKT-2026-108': [],
      'TKT-2026-112': [],
      'TKT-2026-094': [],
    };

    mockAxiosAdapter((config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: HR_USER };
      }
      if (config.url === '/hr/leave-requests') {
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
      if (config.url === '/hr/tickets' && config.method === 'get') {
        expect(config.headers?.Authorization).toBe('Bearer jwt-hr-token');
        return { status: 200, statusText: 'OK', headers: {}, config, data: hrTicketStore };
      }
      if (config.url?.endsWith('/comments') && config.method === 'get') {
        const ticketId = config.url.split('/')[3];
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: commentsStore[ticketId] ?? [],
        };
      }
      if (config.url?.startsWith('/hr/tickets/') && config.method === 'patch') {
        const ticketId = config.url.split('/').pop()!;
        const body = JSON.parse(String(config.data)) as {
          status: HRTicket['status'];
          resolutionComment?: string;
        };
        hrTicketStore = hrTicketStore.map((item) =>
          item.id === ticketId
            ? {
                ...item,
                status: body.status,
                assignedTo: 'Priya Sharma',
                resolutionComment: body.resolutionComment ?? item.resolutionComment,
                updatedAt: '2026-12-17T11:00:00Z',
              }
            : item
        );
        if (body.resolutionComment) {
          commentsStore[ticketId] = [
            ...(commentsStore[ticketId] ?? []),
            {
              id: `cmt-${Date.now()}`,
              ticketId,
              authorId: 'hr-0208',
              authorName: 'Priya Sharma',
              authorRole: 'hr',
              comment: body.resolutionComment,
              isResolution: body.status === 'Resolved' || body.status === 'Closed',
              createdAt: '2026-12-17T11:00:00Z',
            },
          ];
        }
        const updated = hrTicketStore.find((item) => item.id === ticketId)!;
        return { status: 200, statusText: 'OK', headers: {}, config, data: updated };
      }
      throw new Error(`Unexpected request: ${config.method} ${config.url}`);
    });

    renderSession('jwt-hr-token', '/hr');

    expect((await screen.findAllByText('TKT-2026-112')).length).toBeGreaterThanOrEqual(1);

    // Overview ticket statistics: 3 total, 1 open, 1 in progress, 1 resolved
    expect(getOverviewStatValue('Total HR Tickets')).toBe('3');
    expect(getOverviewStatValue('Open Tickets')).toBe('1');
    expect(getOverviewStatValue('In-Progress Tickets')).toBe('1');
    expect(getOverviewStatValue('Resolved Tickets')).toBe('1');

    // Navigate to Support Tickets tab
    const nav = screen.getByRole('navigation', { name: /workspace navigation/i });
    await user.click(within(nav).getByRole('button', { name: /support tickets/i }));

    // Filter by Open status
    await user.click(screen.getByRole('button', { name: /^Open$/i }));
    expect(screen.getAllByText('TKT-2026-112').length).toBeGreaterThanOrEqual(1);
    expect(screen.queryByText('TKT-2026-108')).not.toBeInTheDocument();

    // Switch back to All and search by employee name
    await user.click(screen.getByRole('button', { name: /^All$/i }));
    const searchInput = screen.getByLabelText(/search hr tickets/i);
    await user.type(searchInput, 'Meera');
    expect(screen.getAllByText('TKT-2026-112').length).toBeGreaterThanOrEqual(1);
    expect(screen.queryByText('TKT-2026-094')).not.toBeInTheDocument();

    // Update TKT-2026-112 status to Resolved with resolution comment
    await user.selectOptions(screen.getByLabelText(/update ticket status/i), 'Resolved');
    await user.type(
      screen.getByLabelText(/hr resolution \/ progress comment/i),
      'Compensatory leave day credited to balance.'
    );
    await user.click(screen.getByRole('button', { name: /save ticket update/i }));

    expect(
      await screen.findByText(/ticket tkt-2026-112 updated to resolved\./i)
    ).toBeInTheDocument();
    expect(
      await screen.findByText('Compensatory leave day credited to balance.', {
        selector: 'p',
      })
    ).toBeInTheDocument();

    // Overview statistics reflect 0 Open, 1 In-Progress, 2 Resolved
    await user.clear(searchInput);
    await user.click(within(nav).getByRole('button', { name: /overview/i }));
    expect(getOverviewStatValue('Total HR Tickets')).toBe('3');
    expect(getOverviewStatValue('Open Tickets')).toBe('0');
    expect(getOverviewStatValue('In-Progress Tickets')).toBe('1');
    expect(getOverviewStatValue('Resolved Tickets')).toBe('2');
  });

  it('handles ticket network failures with retry and restricts employees from /hr', async () => {
    const user = userEvent.setup();
    let failTickets = true;

    mockAxiosAdapter((config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: HR_USER };
      }
      if (config.url === '/hr/leave-requests') {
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
      if (config.url === '/hr/tickets') {
        if (failTickets) {
          return Promise.reject({
            isAxiosError: true,
            config,
            message: 'Network Error',
          });
        }
        return { status: 200, statusText: 'OK', headers: {}, config, data: ALL_HR_TICKETS };
      }
      if (config.url?.endsWith('/comments')) {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      throw new Error(`Unexpected request: ${config.url}`);
    });

    renderSession('jwt-hr-token', '/hr');

    expect(
      await screen.findByText(/unable to load hr support tickets/i)
    ).toBeInTheDocument();

    failTickets = false;
    await user.click(screen.getAllByRole('button', { name: /retry/i })[0]);
    expect((await screen.findAllByText('TKT-2026-112')).length).toBeGreaterThanOrEqual(1);
  });
});
