import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { AxiosAdapter, AxiosResponse } from 'axios';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AppRoutes } from '@/App';
import { AuthProvider } from '@/context/AuthContext';
import { apiClient, TOKEN_STORAGE_KEY } from '@/services/apiClient';
import type { AuthUser, LeaveBalance } from '@/types';

const ARUN_USER: AuthUser = {
  id: 'emp-1042',
  employeeCode: 'EMP-1042',
  name: 'Arun Kumar',
  email: 'arun.kumar@acme-enterprise.demo',
  role: 'employee',
  title: 'Software Engineer',
  department: 'Engineering',
};

const MEERA_USER: AuthUser = {
  id: 'emp-1089',
  employeeCode: 'EMP-1089',
  name: 'Meera Nair',
  email: 'meera.nair@acme-enterprise.demo',
  role: 'employee',
  title: 'Senior UX Designer',
  department: 'Product Design',
};

const DEFAULT_BALANCE: LeaveBalance = {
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

const originalAdapter = apiClient.defaults.adapter;

function mockAxiosAdapter(
  handler: (config: Parameters<AxiosAdapter>[0]) => Promise<AxiosResponse> | AxiosResponse
) {
  apiClient.defaults.adapter = async (config) => handler(config);
}

function renderAt(route = '/employee') {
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

describe('Stage B Persistent AI Assistant Conversations', () => {
  it('handles loading, error, retry, empty state, and does not auto-create a conversation when none exist', async () => {
    const user = userEvent.setup();
    let failList = true;
    let createCallCount = 0;
    let resolveList!: () => void;
    const listGate = new Promise<void>((resolve) => {
      resolveList = resolve;
    });

    mockAxiosAdapter(async (config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: ARUN_USER };
      }
      if (config.url === '/employee/leave-balance') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: DEFAULT_BALANCE };
      }
      if (config.url === '/employee/leave-requests' || config.url === '/employee/tickets') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/assistant/conversations' && config.method === 'get') {
        if (failList) {
          await listGate;
          return Promise.reject({
            isAxiosError: true,
            response: { status: 503, data: { detail: 'Failed to load chat history.' } },
          });
        }
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/assistant/conversations' && config.method === 'post') {
        createCallCount += 1;
        return {
          status: 201,
          statusText: 'Created',
          headers: {},
          config,
          data: {
            id: 'conv-created-1',
            title: 'New Support Conversation',
            createdAt: '2026-12-17T12:00:00Z',
            updatedAt: '2026-12-17T12:00:00Z',
            messages: [],
          },
        };
      }
      return { status: 404, statusText: 'Not Found', headers: {}, config, data: {} };
    });

    window.sessionStorage.setItem(TOKEN_STORAGE_KEY, 'jwt-arun');
    renderAt('/employee');

    // Shows loading state in Recent Chats while initial GET is pending
    expect(await screen.findByText(/loading chats\.\.\./i)).toBeInTheDocument();
    resolveList();

    // Error state appears with Retry button; never falls back to demo chats
    expect(await screen.findByText(/failed to load chat history/i)).toBeInTheDocument();
    expect(screen.queryByText(/leave policy & carryover rules/i)).not.toBeInTheDocument();

    failList = false;
    await user.click(screen.getByRole('button', { name: /retry loading conversations/i }));

    // Empty state shown; ZERO POST /conversations calls made automatically
    expect(
      await screen.findByText(/no saved chats yet/i)
    ).toBeInTheDocument();
    expect(screen.getByText(/welcome back, arun/i)).toBeInTheDocument();
    expect(createCallCount).toBe(0);
  });

  it('creates conversations cleanly with duplicate-click guard, switches threads without mixing messages, hydrates citations/drafts, and handles in-flight switch safely', async () => {
    const user = userEvent.setup();
    let createCalls = 0;
    let conv1GetCalls = 0;
    let conv2GetCalls = 0;
    let resolveDelayedChat!: () => void;
    const delayedChatGate = new Promise<void>((resolve) => {
      resolveDelayedChat = resolve;
    });
    let resolveCreateGate!: () => void;
    const createGate = new Promise<void>((resolve) => {
      resolveCreateGate = resolve;
    });

    const serverStore: Record<
      string,
      {
        id: string;
        title: string;
        createdAt: string;
        updatedAt: string;
        messages: Array<Record<string, unknown>>;
      }
    > = {
      'conv-1': {
        id: 'conv-1',
        title: 'Leave Entitlement Policy',
        createdAt: '2026-12-17T09:00:00Z',
        updatedAt: '2026-12-17T11:00:00Z',
        messages: [
          {
            id: 'm1',
            role: 'user',
            content: 'How many casual leave days do we get?',
            timestamp: '2026-12-17T10:59:00Z',
          },
          {
            id: 'm2',
            role: 'assistant',
            content: 'Full-time staff receive **3 casual leave days** per year.',
            timestamp: '2026-12-17T11:00:00Z',
            responseType: 'rag_answer',
            usedKnowledgeBase: true,
            retrievalStatus: 'success',
            citations: [
              {
                id: 'cit-1',
                documentId: 'doc-1',
                documentTitle: 'HR Leave Policy',
                sourceFilename: '01_HR_and_Employee_Leave_Policy.txt',
                filename: '01_HR_and_Employee_Leave_Policy.txt',
                domain: 'Leave & Attendance',
                excerpt: '3 Casual Leave days per calendar year.',
                relevanceScore: 0.94,
              },
            ],
          },
        ],
      },
      'conv-2': {
        id: 'conv-2',
        title: 'Pending Leave Draft Thread',
        createdAt: '2026-12-17T08:00:00Z',
        updatedAt: '2026-12-17T10:00:00Z',
        messages: [
          {
            id: 'm3',
            role: 'user',
            content: 'Apply 1 day casual leave tomorrow',
            timestamp: '2026-12-17T09:59:00Z',
          },
          {
            id: 'm4',
            role: 'assistant',
            content: 'Please confirm your leave request below.',
            timestamp: '2026-12-17T10:00:00Z',
            responseType: 'pending_confirmation',
            pendingActionId: 'ACT-P-1',
            confirmationDraft: {
              id: 'ACT-P-1',
              actionType: 'leave_request',
              status: 'pending',
              title: 'Leave Request Draft #1',
              expiresAt: new Date(Date.now() + 10 * 60_000).toISOString(),
              fields: [{ label: 'Leave Type', value: 'Casual Leave' }],
            },
          },
        ],
      },
    };

    mockAxiosAdapter(async (config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: ARUN_USER };
      }
      if (config.url === '/employee/leave-balance') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: DEFAULT_BALANCE };
      }
      if (config.url === '/employee/leave-requests' || config.url === '/employee/tickets') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/assistant/conversations' && config.method === 'get') {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: Object.values(serverStore)
            .map((c) => ({
              id: c.id,
              title: c.title,
              createdAt: c.createdAt,
              updatedAt: c.updatedAt,
              messageCount: c.messages.length,
            }))
            .sort((a, b) => b.updatedAt.localeCompare(a.updatedAt)),
        };
      }
      if (config.url === '/assistant/conversations' && config.method === 'post') {
        createCalls += 1;
        await createGate;
        const created = {
          id: `conv-new-${createCalls}`,
          title: 'New Support Conversation',
          createdAt: '2026-12-17T12:10:00Z',
          updatedAt: '2026-12-17T12:10:00Z',
          messages: [],
        };
        serverStore[created.id] = created;
        return { status: 201, statusText: 'Created', headers: {}, config, data: created };
      }
      if (config.url === '/assistant/conversations/conv-1' && config.method === 'get') {
        conv1GetCalls += 1;
        return { status: 200, statusText: 'OK', headers: {}, config, data: serverStore['conv-1'] };
      }
      if (config.url === '/assistant/conversations/conv-2' && config.method === 'get') {
        conv2GetCalls += 1;
        // On second load of conv-2, backend reflects confirmed status (never auto-executed by UI!)
        if (conv2GetCalls >= 2) {
          serverStore['conv-2'].messages[1] = {
            ...serverStore['conv-2'].messages[1],
            confirmationDraft: {
              ...(serverStore['conv-2'].messages[1].confirmationDraft as Record<string, unknown>),
              status: 'confirmed',
              createdRecordId: 'LR-2026-991',
            },
          };
        }
        return { status: 200, statusText: 'OK', headers: {}, config, data: serverStore['conv-2'] };
      }
      if (config.url === '/assistant/chat' && config.method === 'post') {
        const body = JSON.parse(String(config.data)) as { conversationId: string; message: string };
        await delayedChatGate;
        const reply = {
          id: 'm-new-reply',
          conversationId: body.conversationId,
          role: 'assistant',
          answer: 'Delayed reply strictly for new thread.',
          content: 'Delayed reply strictly for new thread.',
          timestamp: '2026-12-17T12:11:00Z',
          responseType: 'rag_answer',
          citations: [],
        };
        serverStore[body.conversationId].title = body.message;
        serverStore[body.conversationId].messages.push(
          { id: 'u-1', role: 'user', content: body.message, timestamp: '2026-12-17T12:10:30Z' },
          reply
        );
        return { status: 200, statusText: 'OK', headers: {}, config, data: reply };
      }
      return { status: 404, statusText: 'Not Found', headers: {}, config, data: {} };
    });

    window.sessionStorage.setItem(TOKEN_STORAGE_KEY, 'jwt-arun');
    renderAt('/employee');

    // Initial load opens newest thread (conv-1) with collapsed citations
    expect(await screen.findByText(/full-time staff receive/i)).toBeInTheDocument();
    const conv1CitToggle = screen.getByRole('button', { name: /source references \(1\)/i });
    expect(conv1CitToggle).toHaveAttribute('aria-expanded', 'false');
    expect(screen.queryByText('HR Leave Policy')).not.toBeInTheDocument();
    await user.click(conv1CitToggle);
    expect(screen.getByText('HR Leave Policy')).toBeInTheDocument();
    expect(conv1GetCalls).toBe(1);

    // Switch to conv-2 -> lazily fetches and displays Pending draft
    await user.click(screen.getByRole('button', { name: 'Pending Leave Draft Thread' }));
    expect(await screen.findByText('Leave Request Draft #1')).toBeInTheDocument();
    expect(screen.getByText('Awaiting Confirmation')).toBeInTheDocument();
    expect(screen.queryByText(/full-time staff receive/i)).not.toBeInTheDocument();
    expect(conv2GetCalls).toBe(1);

    // Switch back to already-loaded conv-1 (no pending drafts) -> ZERO duplicate GET!
    await user.click(screen.getByRole('button', { name: 'Leave Entitlement Policy' }));
    expect(await screen.findByText(/full-time staff receive/i)).toBeInTheDocument();
    expect(conv1GetCalls).toBe(1);

    // Reopening conv-2 (which had a pending draft) refreshes live draft status cleanly
    await user.click(screen.getByRole('button', { name: 'Pending Leave Draft Thread' }));
    expect(await screen.findByText('Confirmed')).toBeInTheDocument();
    expect(screen.getByText(/reference id: lr-2026-991/i)).toBeInTheDocument();
    expect(conv2GetCalls).toBe(2);

    // Repeated rapid clicks on New Conversation while POST is pending create ONLY ONE thread
    const newConvBtn = screen.getByRole('button', { name: /start new conversation/i });
    await user.click(newConvBtn);
    await user.click(newConvBtn);
    expect(createCalls).toBe(1);
    resolveCreateGate();
    expect(await screen.findByText(/welcome back, arun/i)).toBeInTheDocument();

    // Send prompt on conv-new-1, then switch back to conv-1 BEFORE delayed response arrives
    const input = screen.getByLabelText(/ask the ai employee support assistant/i);
    await user.type(input, 'VPN check on new thread');
    await user.click(screen.getByRole('button', { name: /send message/i }));

    await user.click(screen.getByRole('button', { name: 'Leave Entitlement Policy' }));
    expect(await screen.findByText(/full-time staff receive/i)).toBeInTheDocument();

    resolveDelayedChat();
    await waitFor(() => {
      // Response must NOT leak into currently open conv-1
      expect(screen.queryByText(/delayed reply strictly for new thread/i)).not.toBeInTheDocument();
    });

    // Opening the new thread shows its isolated persisted reply
    await user.click(screen.getByRole('button', { name: 'VPN check on new thread' }));
    expect(await screen.findByText(/delayed reply strictly for new thread/i)).toBeInTheDocument();
  });

  it('supports delete confirmation, cancel safety, API failure preservation, logout clear, reload restoration, and demo/HR isolation', async () => {
    const user = userEvent.setup();
    let deleteFail = true;
    let deleteCalls = 0;
    let activeUser = ARUN_USER;

    const chatsByUser: Record<string, Array<{ id: string; title: string; updatedAt: string; message: string }>> = {
      [ARUN_USER.id]: [
        {
          id: 'arun-c1',
          title: 'First Arun Thread',
          updatedAt: '2026-12-17T11:00:00Z',
          message: 'Arun persistent reply 1',
        },
        {
          id: 'arun-c2',
          title: 'Second Arun Thread',
          updatedAt: '2026-12-17T10:00:00Z',
          message: 'Arun persistent reply 2',
        },
      ],
      [MEERA_USER.id]: [
        {
          id: 'meera-c1',
          title: 'Meera Design Question',
          updatedAt: '2026-12-17T12:00:00Z',
          message: 'Meera isolated reply',
        },
      ],
    };

    mockAxiosAdapter(async (config) => {
      if (config.url === '/auth/login' && config.method === 'post') {
        const body = JSON.parse(String(config.data)) as { email: string };
        activeUser = body.email.includes('meera') ? MEERA_USER : ARUN_USER;
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: { accessToken: `jwt-${activeUser.id}`, tokenType: 'bearer', user: activeUser },
        };
      }
      if (config.url === '/auth/logout') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: {} };
      }
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: activeUser };
      }
      if (config.url === '/employee/leave-balance') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: DEFAULT_BALANCE };
      }
      if (config.url === '/employee/leave-requests' || config.url === '/employee/tickets') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/assistant/conversations' && config.method === 'get') {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: chatsByUser[activeUser.id].map((c) => ({
            id: c.id,
            title: c.title,
            createdAt: c.updatedAt,
            updatedAt: c.updatedAt,
            messageCount: 1,
          })),
        };
      }
      if (config.url?.startsWith('/assistant/conversations/') && config.method === 'get') {
        const id = config.url.split('/').pop()!;
        const found = chatsByUser[activeUser.id].find((c) => c.id === id);
        if (!found) return { status: 404, statusText: 'Not Found', headers: {}, config, data: {} };
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: {
            id: found.id,
            title: found.title,
            createdAt: found.updatedAt,
            updatedAt: found.updatedAt,
            messages: [
              { id: `${found.id}-u`, role: 'user', content: `Prompt for ${found.id}`, timestamp: found.updatedAt },
              { id: `${found.id}-a`, role: 'assistant', content: found.message, timestamp: found.updatedAt, citations: [] },
            ],
          },
        };
      }
      if (config.url?.startsWith('/assistant/conversations/') && config.method === 'delete') {
        deleteCalls += 1;
        if (deleteFail) {
          return Promise.reject({
            isAxiosError: true,
            response: { status: 500, data: { detail: 'Unable to delete conversation.' } },
          });
        }
        const id = config.url.split('/').pop()!;
        chatsByUser[activeUser.id] = chatsByUser[activeUser.id].filter((c) => c.id !== id);
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: { deletedId: id, cancelledPendingActions: 0, message: 'Deleted.' },
        };
      }
      return { status: 404, statusText: 'Not Found', headers: {}, config, data: {} };
    });

    window.sessionStorage.setItem(TOKEN_STORAGE_KEY, 'jwt-emp-1042');
    const firstRender = renderAt('/employee');

    expect(await screen.findByText('Arun persistent reply 1')).toBeInTheDocument();

    // 1. Click delete -> Cancel leaves conversation untouched (0 DELETE calls)
    await user.click(screen.getByRole('button', { name: 'Delete conversation First Arun Thread' }));
    const dialog = await screen.findByRole('dialog');
    expect(within(dialog).getByText(/first arun thread/i)).toBeInTheDocument();
    await user.click(within(dialog).getByRole('button', { name: /^cancel$/i }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(deleteCalls).toBe(0);
    expect(screen.getByRole('button', { name: 'First Arun Thread' })).toBeInTheDocument();

    // 2. Confirm deletion when backend fails -> preserves conversation and displays error
    await user.click(screen.getByRole('button', { name: 'Delete conversation First Arun Thread' }));
    await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: /^delete$/i }));
    expect(await screen.findByText(/unable to delete conversation/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'First Arun Thread' })).toBeInTheDocument();

    // 3. Retry delete succeeds -> removes First Arun Thread and switches to Second Arun Thread
    deleteFail = false;
    await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: /^delete$/i }));
    expect(await screen.findByText('Arun persistent reply 2')).toBeInTheDocument();
    expect(screen.queryByText('First Arun Thread')).not.toBeInTheDocument();
    expect(screen.getByText('Conversation deleted.')).toBeInTheDocument();

    // 4. Logout clears conversations; login as Meera loads ONLY Meera's persisted chats
    await user.click(screen.getAllByRole('button', { name: /sign out/i })[0]);
    expect(await screen.findByRole('heading', { name: /sign in to your account/i })).toBeInTheDocument();

    await user.type(screen.getByLabelText(/corporate email/i), MEERA_USER.email);
    await user.type(screen.getByLabelText(/^password$/i), 'Employee@2026');
    await user.click(screen.getByRole('button', { name: /^sign in$/i }));

    expect(await screen.findByText('Meera isolated reply')).toBeInTheDocument();
    expect(screen.queryByText('Second Arun Thread')).not.toBeInTheDocument();

    // 5. Simulate browser refresh (unmount & fresh render with persisted sessionStorage token) -> Meera's chat restores
    firstRender.unmount();
    renderAt('/employee');
    expect(await screen.findByText('Meera isolated reply')).toBeInTheDocument();
  });
});
