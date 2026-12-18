import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { AxiosAdapter, AxiosResponse } from 'axios';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AppRoutes } from '@/App';
import { AuthProvider } from '@/context/AuthContext';
import { apiClient, TOKEN_STORAGE_KEY } from '@/services/apiClient';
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

const originalAdapter = apiClient.defaults.adapter;

function mockAxiosAdapter(
  handler: (config: Parameters<AxiosAdapter>[0]) => Promise<AxiosResponse> | AxiosResponse
) {
  apiClient.defaults.adapter = async (config) => handler(config);
}

function renderEmployeeDashboard(route = '/employee') {
  window.sessionStorage.setItem(TOKEN_STORAGE_KEY, 'jwt-emp-rag-token');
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

describe('Phase 4B Employee AI Assistant Integration', () => {
  it('starts isolated from demo chats, shows loading state, renders grounded RAG answer and source citations', async () => {
    const user = userEvent.setup();
    let resolveChat!: () => void;
    const chatGate = new Promise<void>((resolve) => {
      resolveChat = resolve;
    });

    mockAxiosAdapter(async (config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: EMPLOYEE_USER };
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
      if (config.url === '/employee/leave-requests' || config.url === '/employee/tickets') {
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
            id: 'conv-test-1',
            title: 'New Support Conversation',
            createdAt: '2026-12-17T10:30:00Z',
            updatedAt: '2026-12-17T10:30:00Z',
            messages: [],
          },
        };
      }
      if (config.url === '/assistant/chat' && config.method === 'post') {
        expect(config.headers?.Authorization).toBe('Bearer jwt-emp-rag-token');
        await chatGate;
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: {
            id: 'msg-rag-1',
            role: 'assistant',
            answer:
              'Employees are entitled to **3 casual leave days** per calendar year.',
            content:
              'Employees are entitled to **3 casual leave days** per calendar year.',
            timestamp: '2026-12-17T10:30:00Z',
            usedKnowledgeBase: true,
            retrievalStatus: 'success',
            isFallbackNotice: false,
            citations: [
              {
                id: 'cit-DOC-1',
                documentId: 'DOC-1',
                documentTitle: 'Employee Leave Policy 2026',
                sourceFilename: 'employee_leave_policy.pdf',
                filename: 'employee_leave_policy.pdf',
                category: 'Leave & Attendance',
                domain: 'Leave & Attendance',
                pageStart: 1,
                pageEnd: 2,
                chunkIndex: 0,
                excerpt: 'Full-time staff receive 3 casual leave days annually.',
                relevanceScore: 0.91,
              },
            ],
          },
        };
      }
      return { status: 404, statusText: 'Not Found', headers: {}, config, data: {} };
    });

    renderEmployeeDashboard('/employee');

    // Authenticated employee session starts cleanly without preloaded demo conversations
    expect(await screen.findByText(/welcome back, arun/i)).toBeInTheDocument();
    expect(
      screen.queryByText(/annual leave policy & carryover rules/i)
    ).not.toBeInTheDocument();

    const input = screen.getByLabelText(/ask the ai employee support assistant/i);
    await user.type(input, 'How many casual leave days are available?');
    await user.click(screen.getByRole('button', { name: /send message/i }));

    // Loading state visible while awaiting response
    expect(
      await screen.findByText(/searching company knowledge base/i)
    ).toBeInTheDocument();

    resolveChat();

    expect(
      await screen.findByText(/employees are entitled to/i)
    ).toBeInTheDocument();
    expect(screen.getAllByText(/3 casual leave days/i).length).toBeGreaterThan(0);

    // Source References starts collapsed by default
    const citationsToggle = screen.getByRole('button', {
      name: /source references \(1\)/i,
    });
    expect(citationsToggle).toHaveAttribute('aria-expanded', 'false');
    expect(
      screen.queryByText('Employee Leave Policy 2026')
    ).not.toBeInTheDocument();

    // Expanding displays all citation details
    await user.click(citationsToggle);
    expect(citationsToggle).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getByText('Employee Leave Policy 2026')).toBeInTheDocument();
    expect(
      screen.getByText(/employee_leave_policy\.pdf · pages 1–2 · chunk #1/i)
    ).toBeInTheDocument();

    // Collapsing hides citation details again without removing the control
    await user.click(citationsToggle);
    expect(citationsToggle).toHaveAttribute('aria-expanded', 'false');
    expect(
      screen.queryByText('Employee Leave Policy 2026')
    ).not.toBeInTheDocument();
  });

  it('displays API errors with retry and handles empty/no-relevant knowledge base notices without demo fallback', async () => {
    const user = userEvent.setup();
    let shouldFail = true;

    mockAxiosAdapter((config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: EMPLOYEE_USER };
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
      if (config.url === '/employee/leave-requests' || config.url === '/employee/tickets') {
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
            id: 'conv-test-2',
            title: 'New Support Conversation',
            createdAt: '2026-12-17T10:35:00Z',
            updatedAt: '2026-12-17T10:35:00Z',
            messages: [],
          },
        };
      }
      if (config.url === '/assistant/chat' && config.method === 'post') {
        if (shouldFail) {
          return Promise.reject({
            isAxiosError: true,
            response: {
              status: 503,
              data: {
                detail:
                  'AI response generation is unavailable because GROQ_API_KEY is not configured.',
              },
            },
          });
        }
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: {
            id: 'msg-fallback-1',
            role: 'assistant',
            answer:
              'The approved company knowledge base does not contain sufficient information to answer this question reliably.',
            content:
              'The approved company knowledge base does not contain sufficient information to answer this question reliably.',
            timestamp: '2026-12-17T10:35:00Z',
            usedKnowledgeBase: false,
            retrievalStatus: 'no_relevant_information',
            isFallbackNotice: true,
            citations: [],
          },
        };
      }
      return { status: 404, statusText: 'Not Found', headers: {}, config, data: {} };
    });

    renderEmployeeDashboard('/employee');
    await screen.findByText(/welcome back, arun/i);

    const input = screen.getByLabelText(/ask the ai employee support assistant/i);
    await user.type(input, "What is the company's exact annual revenue?");
    await user.click(screen.getByRole('button', { name: /send message/i }));

    // Displays controlled backend error and Retry action (no silent demo answer)
    expect(
      await screen.findByText(/groq_api_key is not configured/i)
    ).toBeInTheDocument();

    shouldFail = false;
    await user.click(
      screen.getByRole('button', { name: /retry last question/i })
    );

    expect(
      await screen.findByText(/does not contain sufficient information/i)
    ).toBeInTheDocument();
    expect(
      screen.getByRole('button', { name: /open hr support tickets/i })
    ).toBeInTheDocument();

    // Switching to Demo Preview remains isolated via demo workflow in app.test.tsx
    const nav = screen.getByRole('navigation', { name: /workspace navigation/i });
    await user.click(
      within(nav).getByRole('button', { name: /hr support tickets/i })
    );
    expect(
      await screen.findByRole('heading', { name: /^my hr support tickets$/i })
    ).toBeInTheDocument();
  });

  it('keeps composer anchored outside scrollable messages, auto-resizes dynamically, enforces max-height scroll, and resets after submit', async () => {
    const user = userEvent.setup();
    const originalInnerHeight = window.innerHeight;
    Object.defineProperty(window, 'innerHeight', {
      configurable: true,
      writable: true,
      value: 900,
    });

    const submittedPrompts: string[] = [];

    mockAxiosAdapter(async (config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: EMPLOYEE_USER };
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
      if (config.url === '/employee/leave-requests' || config.url === '/employee/tickets') {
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
            id: 'conv-test-composer',
            title: 'New Support Conversation',
            createdAt: '2026-12-17T10:40:00Z',
            updatedAt: '2026-12-17T10:40:00Z',
            messages: [],
          },
        };
      }
      if (config.url === '/assistant/chat' && config.method === 'post') {
        const body = JSON.parse(String(config.data)) as { message: string };
        submittedPrompts.push(body.message);
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: {
            id: `msg-echo-${submittedPrompts.length}`,
            role: 'assistant',
            answer: 'Policy response received.',
            content: 'Policy response received.',
            timestamp: '2026-12-17T10:40:00Z',
            usedKnowledgeBase: true,
            retrievalStatus: 'success',
            isFallbackNotice: false,
            citations: [],
          },
        };
      }
      return { status: 404, statusText: 'Not Found', headers: {}, config, data: {} };
    });

    try {
      renderEmployeeDashboard('/employee');
      await screen.findByText(/welcome back, arun/i);

      const chatSection = screen.getByRole('region', { name: /ai support assistant/i });
      const messagesContainer = screen.getByTestId('assistant-messages-container');
      const composerForm = screen.getByTestId('assistant-composer-form');

      // Structural separation: composer is a direct sibling of scrollable messages, not inside it
      expect(composerForm.parentElement).toBe(chatSection);
      expect(messagesContainer.parentElement).toBe(chatSection);
      expect(messagesContainer.contains(composerForm)).toBe(false);
      expect(chatSection.className).toContain('flex-col');
      expect(chatSection.className).toContain('overflow-hidden');
      expect(messagesContainer.className).toContain('flex-1');
      expect(messagesContainer.className).toContain('min-h-0');
      expect(messagesContainer.className).toContain('overflow-y-auto');
      expect(composerForm.className).toContain('shrink-0');

      const textarea = screen.getByLabelText(
        /ask the ai employee support assistant/i
      ) as HTMLTextAreaElement;
      const sendButton = screen.getByRole('button', { name: /send message/i });

      expect(textarea.style.height).toBe('48px');
      expect(textarea.style.overflowY).toBe('hidden');

      // Whitespace-only input must remain disabled / unsubmittable
      await user.type(textarea, '   ');
      expect(sendButton).toBeDisabled();
      await user.keyboard('{Enter}');
      expect(submittedPrompts).toHaveLength(0);
      await user.clear(textarea);

      // Simulate scrollHeight growing for multi-line prompt (< 220px cap)
      let dynamicScrollHeight = 48;
      Object.defineProperty(textarea, 'scrollHeight', {
        configurable: true,
        get: () => dynamicScrollHeight,
      });

      dynamicScrollHeight = 136;
      await user.type(textarea, 'Line one policy question');
      await user.keyboard('{Shift>}{Enter}{/Shift}');
      await user.type(textarea, 'Line two details');
      expect(submittedPrompts).toHaveLength(0);
      expect(textarea.value).toContain('\n');
      expect(textarea.style.height).toBe('136px');
      expect(textarea.style.overflowY).toBe('hidden');

      // Exceed max height (220px at 900px viewport) -> capped at 220px with internal scroll
      dynamicScrollHeight = 360;
      await user.type(textarea, '{Shift>}{Enter}{/Shift}Line three long content');
      expect(textarea.style.height).toBe('220px');
      expect(textarea.style.overflowY).toBe('auto');

      // Enter submits and restores initial height & overflowY
      await user.keyboard('{Enter}');
      await screen.findByText('Policy response received.');
      expect(submittedPrompts).toHaveLength(1);
      expect(textarea.value).toBe('');
      expect(textarea.style.height).toBe('48px');
      expect(textarea.style.overflowY).toBe('hidden');
    } finally {
      Object.defineProperty(window, 'innerHeight', {
        configurable: true,
        writable: true,
        value: originalInnerHeight,
      });
    }
  });

  it('keeps independent collapsed/expanded citation state per message, shows all citations when expanded, and omits section when citations are empty', async () => {
    const user = userEvent.setup();
    let turn = 0;

    mockAxiosAdapter(async (config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: EMPLOYEE_USER };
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
      if (config.url === '/employee/leave-requests' || config.url === '/employee/tickets') {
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
            id: 'conv-cit-indep',
            title: 'New Support Conversation',
            createdAt: '2026-12-17T10:50:00Z',
            updatedAt: '2026-12-17T10:50:00Z',
            messages: [],
          },
        };
      }
      if (config.url === '/assistant/chat' && config.method === 'post') {
        turn += 1;
        if (turn === 1) {
          return {
            status: 200,
            statusText: 'OK',
            headers: {},
            config,
            data: {
              id: 'msg-multi-cit-1',
              role: 'assistant',
              answer: 'First response with two sources.',
              content: 'First response with two sources.',
              timestamp: '2026-12-17T10:50:10Z',
              usedKnowledgeBase: true,
              retrievalStatus: 'success',
              citations: [
                {
                  id: 'c1',
                  documentId: 'd1',
                  documentTitle: 'Leave Policy Doc',
                  sourceFilename: 'leave.txt',
                  filename: 'leave.txt',
                  domain: 'Leave & Attendance',
                  excerpt: 'Leave excerpt one',
                },
                {
                  id: 'c2',
                  documentId: 'd2',
                  documentTitle: 'Workflow Guide Doc',
                  sourceFilename: 'workflow.txt',
                  filename: 'workflow.txt',
                  domain: 'Internal Workflows',
                  excerpt: 'Workflow excerpt two',
                },
              ],
            },
          };
        }
        if (turn === 2) {
          return {
            status: 200,
            statusText: 'OK',
            headers: {},
            config,
            data: {
              id: 'msg-multi-cit-2',
              role: 'assistant',
              answer: 'Second response with one source.',
              content: 'Second response with one source.',
              timestamp: '2026-12-17T10:50:20Z',
              usedKnowledgeBase: true,
              retrievalStatus: 'success',
              citations: [
                {
                  id: 'c3',
                  documentId: 'd3',
                  documentTitle: 'Onboarding Guide Doc',
                  sourceFilename: 'onboarding.txt',
                  filename: 'onboarding.txt',
                  domain: 'Employee Onboarding',
                  excerpt: 'Onboarding excerpt three',
                },
              ],
            },
          };
        }
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: {
            id: 'msg-no-cit-3',
            role: 'assistant',
            answer: 'Third response without citations.',
            content: 'Third response without citations.',
            timestamp: '2026-12-17T10:50:30Z',
            responseType: 'clarification',
            usedKnowledgeBase: false,
            citations: [],
          },
        };
      }
      return { status: 404, statusText: 'Not Found', headers: {}, config, data: {} };
    });

    renderEmployeeDashboard('/employee');
    await screen.findByText(/welcome back, arun/i);

    const input = screen.getByLabelText(/ask the ai employee support assistant/i);

    // Send 1st, 2nd, and 3rd messages
    await user.type(input, 'First policy question{Enter}');
    expect(await screen.findByText('First response with two sources.')).toBeInTheDocument();

    await user.type(input, 'Second onboarding question{Enter}');
    expect(await screen.findByText('Second response with one source.')).toBeInTheDocument();

    await user.type(input, 'Third question with no citations{Enter}');
    expect(await screen.findByText('Third response without citations.')).toBeInTheDocument();

    // Only 2 Source References toggles exist (none for the 3rd response with empty citations)
    const toggle1 = screen.getByRole('button', { name: /source references \(2\)/i });
    const toggle2 = screen.getByRole('button', { name: /source references \(1\)/i });
    expect(screen.getAllByRole('button', { name: /source references/i })).toHaveLength(2);

    // Both start collapsed
    expect(toggle1).toHaveAttribute('aria-expanded', 'false');
    expect(toggle2).toHaveAttribute('aria-expanded', 'false');
    expect(screen.queryByText('Leave Policy Doc')).not.toBeInTheDocument();
    expect(screen.queryByText('Workflow Guide Doc')).not.toBeInTheDocument();
    expect(screen.queryByText('Onboarding Guide Doc')).not.toBeInTheDocument();

    // Expanding toggle1 displays ALL citations for message 1 while leaving message 2 collapsed
    await user.click(toggle1);
    expect(toggle1).toHaveAttribute('aria-expanded', 'true');
    expect(toggle2).toHaveAttribute('aria-expanded', 'false');
    expect(screen.getByText('Leave Policy Doc')).toBeInTheDocument();
    expect(screen.getByText('Workflow Guide Doc')).toBeInTheDocument();
    expect(screen.queryByText('Onboarding Guide Doc')).not.toBeInTheDocument();

    // Expanding toggle2 & collapsing toggle1 preserves independent state
    await user.click(toggle2);
    await user.click(toggle1);
    expect(toggle1).toHaveAttribute('aria-expanded', 'false');
    expect(toggle2).toHaveAttribute('aria-expanded', 'true');
    expect(screen.queryByText('Leave Policy Doc')).not.toBeInTheDocument();
    expect(screen.getByText('Onboarding Guide Doc')).toBeInTheDocument();
  });
});
