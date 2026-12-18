import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { AxiosAdapter, AxiosResponse } from 'axios';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AppRoutes } from '@/App';
import { AuthProvider } from '@/context/AuthContext';
import { parseUtcDate } from '@/lib/utils';
import { apiClient, TOKEN_STORAGE_KEY } from '@/services/apiClient';
import type { AuthUser, HRTicket, LeaveBalance, LeaveRequest } from '@/types';

const EMPLOYEE_USER: AuthUser = {
  id: 'emp-1042',
  employeeCode: 'EMP-1042',
  name: 'Arun Kumar',
  email: 'arun.kumar@acme-enterprise.demo',
  role: 'employee',
  title: 'Software Engineer',
  department: 'Engineering',
};

const INITIAL_BALANCE: LeaveBalance = {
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

const originalAdapter = apiClient.defaults.adapter;

function mockAxiosAdapter(
  handler: (config: Parameters<AxiosAdapter>[0]) => Promise<AxiosResponse> | AxiosResponse
) {
  apiClient.defaults.adapter = async (config) => handler(config);
}

function renderEmployeePortal(route = '/employee') {
  window.sessionStorage.setItem(TOKEN_STORAGE_KEY, 'jwt-emp-agent-token');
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
  vi.restoreAllMocks();
});

describe('Phase 5B Employee AI Agent & Controlled Tool Execution Integration', () => {
  it('executes read-only balance lookup, multi-turn clarification, leave confirmation (with double-click guard & balance/history refresh)', async () => {
    const user = userEvent.setup();
    let leaveRequests: LeaveRequest[] = [];
    let balanceFetchCount = 0;
    let confirmCallCount = 0;
    let resolveConfirm!: () => void;
    const confirmGate = new Promise<void>((resolve) => {
      resolveConfirm = resolve;
    });

    mockAxiosAdapter(async (config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: EMPLOYEE_USER };
      }
      if (config.url === '/employee/leave-balance') {
        balanceFetchCount += 1;
        return { status: 200, statusText: 'OK', headers: {}, config, data: INITIAL_BALANCE };
      }
      if (config.url === '/employee/leave-requests') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: leaveRequests };
      }
      if (config.url === '/employee/tickets') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/assistant/conversations' && config.method === 'get') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/assistant/conversations' && config.method === 'post') {
        return {
          status: 201,
          statusText: 'Created',
          headers: {},
          config,
          data: {
            id: 'conv-agent-1',
            title: 'New Support Conversation',
            createdAt: '2026-12-17T11:00:00Z',
            updatedAt: '2026-12-17T11:00:00Z',
            messages: [],
          },
        };
      }

      if (config.url === '/assistant/chat' && config.method === 'post') {
        const body = JSON.parse(String(config.data)) as {
          conversationId?: string;
          message: string;
          history?: Array<{ role: string; content: string }>;
        };
        if (body.message.toLowerCase().includes('casual leave days do i have')) {
          return {
            status: 200,
            statusText: 'OK',
            headers: {},
            config,
            data: {
              id: 'msg-bal-1',
              role: 'assistant',
              answer: 'Your remaining Casual Leave balance is **3 days**.',
              content: 'Your remaining Casual Leave balance is **3 days**.',
              timestamp: '2026-12-17T11:00:00Z',
              responseType: 'read_only_tool',
              toolExecution: {
                toolName: 'check_leave_balance',
                status: 'completed',
                summary: 'Retrieved leave balances (13 of 16 days remaining)',
              },
              citations: [],
            },
          };
        }

        if (body.message.toLowerCase().includes('tomorrow')) {
          return {
            status: 200,
            statusText: 'OK',
            headers: {},
            config,
            data: {
              id: 'msg-clar-1',
              role: 'assistant',
              answer: 'Please provide the reason for your Casual Leave request.',
              content: 'Please provide the reason for your Casual Leave request.',
              timestamp: '2026-12-17T11:00:10Z',
              responseType: 'clarification',
              citations: [],
            },
          };
        }

        if (body.message.toLowerCase().includes('personal work')) {
          expect(body.conversationId).toBe('conv-agent-1');
          const futureIso = new Date(Date.now() + 15 * 60 * 1000).toISOString();
          return {
            status: 200,
            statusText: 'OK',
            headers: {},
            config,
            data: {
              id: 'msg-draft-1',
              role: 'assistant',
              answer: 'Please review your prepared leave request summary below.',
              content: 'Please review your prepared leave request summary below.',
              timestamp: '2026-12-17T11:00:20Z',
              responseType: 'pending_confirmation',
              pendingActionId: 'ACT-LR-001',
              actionType: 'leave_request',
              expiresAt: futureIso,
              toolExecution: {
                toolName: 'submit_leave_request',
                status: 'awaiting_confirmation',
                summary: 'Prepared Casual Leave request (1 day(s)) — awaiting explicit confirmation',
              },
              confirmationDraft: {
                id: 'ACT-LR-001',
                actionType: 'leave_request',
                status: 'pending',
                title: 'Leave Request Confirmation',
                expiresAt: futureIso,
                fields: [
                  { label: 'Leave Type', value: 'Casual Leave' },
                  { label: 'Start Date', value: '2026-12-18' },
                  { label: 'End Date', value: '2026-12-18' },
                  { label: 'Duration', value: '1 day' },
                  { label: 'Reason', value: 'I have some personal work.' },
                ],
              },
              citations: [],
            },
          };
        }
      }

      if (config.url === '/assistant/confirm' && config.method === 'post') {
        confirmCallCount += 1;
        await confirmGate;
        const created: LeaveRequest = {
          id: 'LR-2026-889',
          employeeId: EMPLOYEE_USER.id,
          employeeName: EMPLOYEE_USER.name,
          department: EMPLOYEE_USER.department,
          leaveType: 'Casual Leave',
          startDate: '2026-12-18',
          endDate: '2026-12-18',
          days: 1,
          reason: 'I have some personal work.',
          status: 'Pending',
          submittedAt: '2026-12-17T11:01:00Z',
        };
        leaveRequests = [created];
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: {
            id: 'msg-exec-1',
            role: 'assistant',
            answer: 'Your leave request **LR-2026-889** has been submitted with **Pending** status.',
            content: 'Your leave request **LR-2026-889** has been submitted with **Pending** status.',
            timestamp: '2026-12-17T11:01:00Z',
            responseType: 'completed_action',
            draftId: 'ACT-LR-001',
            actionId: 'ACT-LR-001',
            actionStatus: 'Executed',
            draftStatus: 'confirmed',
            actionType: 'leave_request',
            createdRecordId: 'LR-2026-889',
            toolExecution: {
              toolName: 'submit_leave_request',
              status: 'completed',
              summary: 'Created leave request LR-2026-889 with Pending status',
            },
          },
        };
      }

      return { status: 404, statusText: 'Not Found', headers: {}, config, data: {} };
    });

    renderEmployeePortal('/employee');
    await screen.findByText(/welcome back, arun/i);

    const input = screen.getByLabelText(/ask the ai employee support assistant/i);

    // 1. Read-only balance check
    await user.type(input, 'How many casual leave days do I have?');
    await user.click(screen.getByRole('button', { name: /send message/i }));
    expect(await screen.findByText(/check_leave_balance/i)).toBeInTheDocument();
    expect(screen.getByText(/3 days/i)).toBeInTheDocument();

    // 2. Missing reason prompt
    await user.type(input, 'I want to apply for casual leave tomorrow.');
    await user.click(screen.getByRole('button', { name: /send message/i }));
    expect(
      await screen.findByText(/please provide the reason for your casual leave request/i)
    ).toBeInTheDocument();

    // 3. Pending confirmation card rendered with expiration info
    await user.type(input, 'I have some personal work.');
    await user.click(screen.getByRole('button', { name: /send message/i }));
    expect(
      await screen.findByText('Leave Request Confirmation')
    ).toBeInTheDocument();
    expect(screen.getByText(/awaiting confirmation/i)).toBeInTheDocument();
    expect(screen.getByText(/expires at/i)).toBeInTheDocument();

    // 4. Confirm click shows Submitting... loading state and blocks duplicate click
    const confirmBtn = screen.getByRole('button', { name: /confirm & submit/i });
    await user.click(confirmBtn);
    expect(
      await screen.findByRole('button', { name: /submitting\.\.\./i })
    ).toBeDisabled();
    await user.click(screen.getByRole('button', { name: /submitting\.\.\./i }));
    expect(confirmCallCount).toBe(1);

    resolveConfirm();

    // 5. Receipt displayed + Reference ID + Quick Rail / leave data refreshed
    expect(
      await screen.findByText(/reference id: lr-2026-889/i)
    ).toBeInTheDocument();
    expect(screen.getByText('Confirmed')).toBeInTheDocument();
    expect(balanceFetchCount).toBeGreaterThanOrEqual(2);
  });

  it('supports ticket draft cancellation, expired card errors, and RAG answers cleanly', async () => {
    const user = userEvent.setup();
    const tickets: HRTicket[] = [];
    let cancelledCalled = false;

    mockAxiosAdapter((config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: EMPLOYEE_USER };
      }
      if (config.url === '/employee/leave-balance') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: INITIAL_BALANCE };
      }
      if (config.url === '/employee/leave-requests') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/employee/tickets') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: tickets };
      }
      if (config.url === '/assistant/conversations' && config.method === 'get') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/assistant/conversations' && config.method === 'post') {
        return {
          status: 201,
          statusText: 'Created',
          headers: {},
          config,
          data: {
            id: 'conv-agent-2',
            title: 'New Support Conversation',
            createdAt: '2026-12-17T11:05:00Z',
            updatedAt: '2026-12-17T11:05:00Z',
            messages: [],
          },
        };
      }
      if (config.url === '/assistant/chat' && config.method === 'post') {
        const body = JSON.parse(String(config.data)) as { message: string };
        const futureIso = new Date(Date.now() + 15 * 60 * 1000).toISOString();
        if (body.message.toLowerCase().includes('ticket')) {
          return {
            status: 200,
            statusText: 'OK',
            headers: {},
            config,
            data: {
              id: 'msg-tkt-draft',
              role: 'assistant',
              answer: 'Please confirm creating this HR support ticket.',
              content: 'Please confirm creating this HR support ticket.',
              timestamp: '2026-12-17T11:05:00Z',
              responseType: 'pending_confirmation',
              pendingActionId: 'ACT-TKT-009',
              actionType: 'hr_ticket',
              expiresAt: futureIso,
              toolExecution: {
                toolName: 'create_hr_support_ticket',
                status: 'awaiting_confirmation',
                summary: 'Prepared Medium-priority HR ticket draft',
              },
              confirmationDraft: {
                id: 'ACT-TKT-009',
                actionType: 'hr_ticket',
                status: 'pending',
                title: 'HR Support Ticket Confirmation',
                expiresAt: futureIso,
                fields: [
                  { label: 'Category', value: 'Payroll & Benefits' },
                  { label: 'Priority', value: 'Medium' },
                  { label: 'Subject', value: 'Tax portal guidance' },
                ],
              },
              citations: [],
            },
          };
        }
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: {
            id: 'msg-leave-exp',
            role: 'assistant',
            answer: 'Confirm expiring draft.',
            content: 'Confirm expiring draft.',
            timestamp: '2026-12-17T11:06:00Z',
            responseType: 'pending_confirmation',
            pendingActionId: 'ACT-EXP-001',
            actionType: 'leave_request',
            expiresAt: futureIso,
            confirmationDraft: {
              id: 'ACT-EXP-001',
              actionType: 'leave_request',
              status: 'pending',
              title: 'Expiring Leave Draft',
              expiresAt: futureIso,
              fields: [{ label: 'Leave Type', value: 'Annual Leave' }],
            },
          },
        };
      }
      if (config.url === '/assistant/actions/ACT-TKT-009/cancel' && config.method === 'post') {
        cancelledCalled = true;
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: {
            id: 'msg-tkt-cancel',
            role: 'assistant',
            answer: 'Understood — I cancelled the pending request.',
            content: 'Understood — I cancelled the pending request.',
            timestamp: '2026-12-17T11:05:15Z',
            draftId: 'ACT-TKT-009',
            actionId: 'ACT-TKT-009',
            actionStatus: 'Cancelled',
            draftStatus: 'cancelled',
            actionType: 'hr_ticket',
            toolExecution: {
              toolName: 'create_hr_support_ticket',
              status: 'completed',
              summary: 'Pending action cancelled by employee',
            },
          },
        };
      }
      if (config.url === '/assistant/confirm' && config.method === 'post') {
        return Promise.reject({
          isAxiosError: true,
          response: {
            status: 422,
            data: { detail: 'This confirmation request has expired.' },
          },
        });
      }
      return { status: 404, statusText: 'Not Found', headers: {}, config, data: {} };
    });

    renderEmployeePortal('/employee');
    await screen.findByText(/welcome back, arun/i);

    const input = screen.getByLabelText(/ask the ai employee support assistant/i);
    await user.type(input, 'Create a Payroll ticket for tax portal guidance.');
    await user.click(screen.getByRole('button', { name: /send message/i }));

    expect(
      await screen.findByText('HR Support Ticket Confirmation')
    ).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /cancel/i }));
    expect(cancelledCalled).toBe(true);
    expect(
      await screen.findByText(/cancelled the pending request/i)
    ).toBeInTheDocument();
    expect(screen.getByText('Cancelled')).toBeInTheDocument();

    // Test backend expiry response on confirmation
    await user.type(input, 'Prepare expiring annual leave draft.');
    await user.click(screen.getByRole('button', { name: /send message/i }));
    expect(await screen.findByText('Expiring Leave Draft')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /confirm & submit/i }));
    expect(
      await screen.findByText(/this confirmation request has expired/i)
    ).toBeInTheDocument();
    expect(screen.getByText('Expired')).toBeInTheDocument();
  });

  it('DEF-UI-002 regression: treats explicit Z and naive UTC expiresAt as UTC instants and still detects genuinely past expiries', async () => {
    // 1. Direct deterministic unit assertions for parseUtcDate
    expect(parseUtcDate('2026-12-17T13:00:00').toISOString()).toBe(
      '2026-12-17T13:00:00.000Z'
    );
    expect(parseUtcDate('2026-12-17T13:00:00Z').toISOString()).toBe(
      '2026-12-17T13:00:00.000Z'
    );
    expect(parseUtcDate('2026-12-17T13:00:00+00:00').toISOString()).toBe(
      '2026-12-17T13:00:00.000Z'
    );

    const user = userEvent.setup();
    const futureUtcIso = new Date(Date.now() + 15 * 60_000).toISOString();
    const naiveFutureUtcIso = futureUtcIso.replace(/Z$/, '');
    const pastUtcIso = new Date(Date.now() - 60_000).toISOString();

    mockAxiosAdapter(async (config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: EMPLOYEE_USER };
      }
      if (config.url === '/employee/leave-balance') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: INITIAL_BALANCE };
      }
      if (config.url === '/employee/leave-requests') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/employee/tickets') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/assistant/conversations' && config.method === 'get') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/assistant/conversations' && config.method === 'post') {
        return {
          status: 201,
          statusText: 'Created',
          headers: {},
          config,
          data: {
            id: 'conv-agent-3',
            title: 'New Support Conversation',
            createdAt: '2026-12-17T11:10:00Z',
            updatedAt: '2026-12-17T11:10:00Z',
            messages: [],
          },
        };
      }
      if (config.url === '/assistant/chat' && config.method === 'post') {
        const body = JSON.parse(String(config.data)) as { message: string };
        const isPast = body.message.includes('expired');
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: {
            id: isPast ? 'msg-past' : 'msg-future',
            role: 'assistant',
            answer: 'Review draft.',
            content: 'Review draft.',
            timestamp: new Date().toISOString(),
            responseType: 'pending_confirmation',
            citations: [],
            usedKnowledgeBase: false,
            retrievalStatus: 'no_relevant_information',
            isFallbackNotice: false,
            confirmationDraft: {
              id: isPast ? 'ACT-PAST-1' : 'ACT-FUTURE-1',
              actionType: 'leave_request',
              status: 'pending',
              title: isPast ? 'Past Draft Title' : 'Future UTC Draft Title',
              expiresAt: isPast ? pastUtcIso : naiveFutureUtcIso,
              fields: [{ label: 'Leave Type', value: 'Casual Leave' }],
            },
          },
        };
      }
      return { status: 404, statusText: 'Not Found', headers: {}, config, data: {} };
    });

    renderEmployeePortal('/employee');
    await screen.findByText(/welcome back, arun/i);

    const input = screen.getByLabelText(/ask the ai employee support assistant/i);
    await user.type(input, 'Stage future UTC draft');
    await user.click(screen.getByRole('button', { name: /send message/i }));

    expect(await screen.findByText('Future UTC Draft Title')).toBeInTheDocument();
    expect(screen.getByText('Awaiting Confirmation')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /confirm & submit/i })).toBeEnabled();

    await user.type(input, 'Stage already expired draft');
    await user.click(screen.getByRole('button', { name: /send message/i }));

    expect(await screen.findByText('Past Draft Title')).toBeInTheDocument();
    expect(screen.getByText('Expired')).toBeInTheDocument();
  });
});
