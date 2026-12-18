import { useCallback, useEffect, useRef, useState } from 'react';
import {
  CalendarDays,
  History,
  LifeBuoy,
  Loader2,
  MessageSquareText,
  Plus,
  RefreshCw,
  Trash2,
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { AppShell, type SidebarNavItem } from '@/components/layout/AppShell';
import { AssistantWorkspace } from '@/components/employee/AssistantWorkspace';
import { DeleteConversationModal } from '@/components/employee/DeleteConversationModal';
import { EmployeeQuickRail } from '@/components/employee/EmployeeQuickRail';
import { EmployeeRecordsView } from '@/components/employee/EmployeeRecordsView';
import { useAuth } from '@/hooks/useAuth';
import { assistantService } from '@/services/assistantService';
import { employeeService } from '@/services/employeeService';
import { normalizeApiError } from '@/services/apiClient';
import {
  DEMO_CONVERSATIONS,
  DEMO_HR_TICKETS,
  DEMO_LEAVE_REQUESTS,
  DEMO_SUGGESTED_QUESTIONS,
} from '@/demo/demoData';
import { DEMO_EMPLOYEES } from '@/demo/demoUsers';
import { buildDemoAssistantReply } from '@/demo/demoAssistantResponder';
import { cn } from '@/lib/utils';
import type {
  ChatMessage,
  Conversation,
  HRTicket,
  LeaveBalance,
  LeaveRequest,
  LeaveRequestCreatePayload,
  TicketComment,
  TicketCreatePayload,
} from '@/types';

type EmployeeNavSection = 'assistant' | 'leave' | 'tickets';

function sortConversationsByRecent(list: Conversation[]): Conversation[] {
  return [...list].sort(
    (a, b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime()
  );
}

function getDemoInitialConversations(): Conversation[] {
  return DEMO_CONVERSATIONS.map((conv) => ({
    ...conv,
    messagesLoaded: true,
    messageCount: conv.messages.length,
  }));
}

export function EmployeeDashboardPage() {
  const { user, isDemoPreview, logout } = useAuth();
  const navigate = useNavigate();

  const [activeSection, setActiveSection] = useState<EmployeeNavSection>('assistant');
  const [conversations, setConversations] = useState<Conversation[]>(() =>
    isDemoPreview ? getDemoInitialConversations() : []
  );
  const [activeConversationId, setActiveConversationId] = useState<string | null>(() =>
    isDemoPreview ? DEMO_CONVERSATIONS[0].id : null
  );
  const [isLoadingConversations, setIsLoadingConversations] = useState<boolean>(
    () => !isDemoPreview
  );
  const [conversationsError, setConversationsError] = useState<string | null>(null);
  const [loadingConversationId, setLoadingConversationId] = useState<string | null>(
    null
  );
  const [isCreatingConversation, setIsCreatingConversation] = useState(false);
  const [sendingConversationId, setSendingConversationId] = useState<string | null>(
    null
  );
  const [confirmingDraftId, setConfirmingDraftId] = useState<string | null>(null);
  const [draftErrors, setDraftErrors] = useState<Record<string, string>>({});
  const [chatError, setChatError] = useState<string | null>(null);
  const [lastFailedPrompt, setLastFailedPrompt] = useState<string | null>(null);
  const [conversationStatusMessage, setConversationStatusMessage] = useState<
    string | null
  >(null);
  const [deleteTarget, setDeleteTarget] = useState<Conversation | null>(null);
  const [isDeletingConversation, setIsDeletingConversation] = useState(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);

  const activeConversationIdRef = useRef<string | null>(activeConversationId);
  activeConversationIdRef.current = activeConversationId;
  const conversationsRef = useRef<Conversation[]>(conversations);
  conversationsRef.current = conversations;
  const creatingConversationRef = useRef(false);
  const deletingConversationRef = useRef(false);
  const loadingDetailRef = useRef<Set<string>>(new Set());

  const demoEmployeeRecord =
    DEMO_EMPLOYEES.find((emp) => emp.email === user?.email) ?? DEMO_EMPLOYEES[0];

  const [leaveBalance, setLeaveBalance] = useState<LeaveBalance | null>(() =>
    isDemoPreview ? demoEmployeeRecord.leaveBalance : null
  );
  const [leaveRequests, setLeaveRequests] = useState<LeaveRequest[]>(() =>
    isDemoPreview
      ? DEMO_LEAVE_REQUESTS.filter((item) => item.employeeId === demoEmployeeRecord.id)
      : []
  );
  const [isLoadingLeave, setIsLoadingLeave] = useState<boolean>(() => !isDemoPreview);
  const [leaveError, setLeaveError] = useState<string | null>(null);

  const [tickets, setTickets] = useState<HRTicket[]>(() =>
    isDemoPreview
      ? DEMO_HR_TICKETS.filter((item) => item.employeeId === demoEmployeeRecord.id)
      : []
  );
  const [isLoadingTickets, setIsLoadingTickets] = useState<boolean>(() => !isDemoPreview);
  const [ticketError, setTicketError] = useState<string | null>(null);

  const loadLeaveData = useCallback(async () => {
    if (isDemoPreview) {
      setLeaveBalance(demoEmployeeRecord.leaveBalance);
      setLeaveRequests(
        DEMO_LEAVE_REQUESTS.filter((item) => item.employeeId === demoEmployeeRecord.id)
      );
      setIsLoadingLeave(false);
      setLeaveError(null);
      return;
    }

    setIsLoadingLeave(true);
    setLeaveError(null);
    try {
      const [balanceRes, requestsRes] = await Promise.all([
        employeeService.getMyLeaveBalance(),
        employeeService.getMyLeaveRequests(),
      ]);
      setLeaveBalance(balanceRes);
      setLeaveRequests(requestsRes);
    } catch (error) {
      setLeaveError(normalizeApiError(error).message);
    } finally {
      setIsLoadingLeave(false);
    }
  }, [isDemoPreview, demoEmployeeRecord.id, demoEmployeeRecord.leaveBalance]);

  const loadTickets = useCallback(async () => {
    if (isDemoPreview) {
      setTickets(
        DEMO_HR_TICKETS.filter((item) => item.employeeId === demoEmployeeRecord.id)
      );
      setIsLoadingTickets(false);
      setTicketError(null);
      return;
    }

    setIsLoadingTickets(true);
    setTicketError(null);
    try {
      const ticketRes = await employeeService.getMyTickets();
      setTickets(ticketRes);
    } catch (error) {
      setTicketError(normalizeApiError(error).message);
    } finally {
      setIsLoadingTickets(false);
    }
  }, [isDemoPreview, demoEmployeeRecord.id]);

  const loadConversationDetail = useCallback(
    async (conversationId: string) => {
      if (isDemoPreview || loadingDetailRef.current.has(conversationId)) {
        return;
      }

      loadingDetailRef.current.add(conversationId);
      setLoadingConversationId(conversationId);
      try {
        const detail = await assistantService.getConversation(conversationId);
        setConversations((prev) => {
          if (!prev.some((conv) => conv.id === conversationId)) {
            return prev;
          }
          return prev.map((conv) =>
            conv.id === conversationId
              ? {
                  ...conv,
                  title: detail.title,
                  createdAt: detail.createdAt,
                  updatedAt: detail.updatedAt,
                  messageCount: detail.messages.length,
                  messagesLoaded: true,
                  messages: detail.messages,
                }
              : conv
          );
        });
      } catch (error) {
        if (activeConversationIdRef.current === conversationId) {
          setChatError(normalizeApiError(error).message);
        }
      } finally {
        loadingDetailRef.current.delete(conversationId);
        setLoadingConversationId((curr) =>
          curr === conversationId ? null : curr
        );
      }
    },
    [isDemoPreview]
  );

  const loadConversations = useCallback(async () => {
    if (isDemoPreview) {
      const demoList = getDemoInitialConversations();
      setConversations(demoList);
      setActiveConversationId(demoList[0]?.id ?? null);
      setIsLoadingConversations(false);
      setConversationsError(null);
      return;
    }

    setIsLoadingConversations(true);
    setConversationsError(null);
    try {
      const summaries = sortConversationsByRecent(
        await assistantService.getConversations()
      );
      setConversations(summaries);
      if (summaries.length === 0) {
        setActiveConversationId(null);
      } else {
        const currentStillExists =
          activeConversationIdRef.current &&
          summaries.some((s) => s.id === activeConversationIdRef.current);
        const nextActiveId = currentStillExists
          ? activeConversationIdRef.current!
          : summaries[0].id;
        setActiveConversationId(nextActiveId);
        void loadConversationDetail(nextActiveId);
      }
    } catch (error) {
      setConversationsError(normalizeApiError(error).message);
    } finally {
      setIsLoadingConversations(false);
    }
  }, [isDemoPreview, loadConversationDetail]);

  useEffect(() => {
    if (!user) {
      setConversations([]);
      setActiveConversationId(null);
      setChatError(null);
      setConversationsError(null);
      setConversationStatusMessage(null);
      setDeleteTarget(null);
      return;
    }
    void loadLeaveData();
    void loadTickets();
    void loadConversations();
  }, [user, loadLeaveData, loadTickets, loadConversations]);

  if (!user) return null;

  const activeConversation =
    conversations.find((conv) => conv.id === activeConversationId) ?? null;
  const isSending =
    Boolean(sendingConversationId) &&
    sendingConversationId === activeConversationId;
  const isLoadingActiveMessages =
    Boolean(loadingConversationId) &&
    loadingConversationId === activeConversationId;

  const navItems: SidebarNavItem[] = [
    {
      id: 'assistant',
      label: 'AI Assistant',
      icon: <MessageSquareText className="h-4 w-4" />,
    },
    {
      id: 'leave',
      label: 'Leave & Balances',
      icon: <CalendarDays className="h-4 w-4" />,
      badge: leaveRequests.length,
    },
    {
      id: 'tickets',
      label: 'HR Support Tickets',
      icon: <LifeBuoy className="h-4 w-4" />,
      badge: tickets.length,
    },
  ];

  async function handleSubmitLeaveRequest(
    payload: LeaveRequestCreatePayload
  ): Promise<LeaveRequest> {
    if (isDemoPreview) {
      const start = new Date(`${payload.startDate}T00:00:00Z`);
      const end = new Date(`${payload.endDate}T00:00:00Z`);
      const days = Math.max(
        1,
        Math.round((end.getTime() - start.getTime()) / 86400000) + 1
      );
      const demoCreated: LeaveRequest = {
        id: `LR-DEMO-${Math.floor(100 + Math.random() * 899)}`,
        employeeId: demoEmployeeRecord.id,
        employeeName: demoEmployeeRecord.name,
        department: demoEmployeeRecord.department,
        leaveType: payload.leaveType,
        startDate: payload.startDate,
        endDate: payload.endDate,
        days,
        reason: payload.reason,
        status: 'Pending',
        submittedAt: new Date().toISOString(),
      };
      setLeaveRequests((prev) => [demoCreated, ...prev]);
      return demoCreated;
    }

    const created = await employeeService.submitLeaveRequest(payload);
    await loadLeaveData();
    return created;
  }

  async function handleCreateTicket(
    payload: TicketCreatePayload
  ): Promise<HRTicket> {
    if (isDemoPreview) {
      const nowIso = new Date().toISOString();
      const demoTicket: HRTicket = {
        id: `TKT-DEMO-${Math.floor(100 + Math.random() * 899)}`,
        employeeId: demoEmployeeRecord.id,
        employeeName: demoEmployeeRecord.name,
        department: demoEmployeeRecord.department,
        category: payload.category,
        subject: payload.subject,
        description: payload.description,
        priority: payload.priority,
        status: 'Open',
        createdAt: nowIso,
        updatedAt: nowIso,
      };
      setTickets((prev) => [demoTicket, ...prev]);
      return demoTicket;
    }

    const created = await employeeService.createTicket(payload);
    await loadTickets();
    return created;
  }

  async function handleLoadTicketComments(
    ticketId: string
  ): Promise<TicketComment[]> {
    if (isDemoPreview) {
      return [];
    }
    return employeeService.getMyTicketComments(ticketId);
  }

  async function createNewConversation(): Promise<string | null> {
    if (creatingConversationRef.current) {
      return null;
    }

    if (isDemoPreview) {
      const newId = `conv-${Date.now()}`;
      const fresh: Conversation = {
        id: newId,
        title: 'New Support Conversation',
        updatedAt: new Date().toISOString(),
        messageCount: 0,
        messagesLoaded: true,
        messages: [],
      };
      setConversations((prev) => [fresh, ...prev]);
      setActiveConversationId(newId);
      setActiveSection('assistant');
      setChatError(null);
      setConversationStatusMessage(null);
      return newId;
    }

    creatingConversationRef.current = true;
    setIsCreatingConversation(true);
    setChatError(null);
    setConversationsError(null);
    setConversationStatusMessage(null);
    try {
      const created = await assistantService.createConversation();
      setConversations((prev) => sortConversationsByRecent([created, ...prev]));
      setActiveConversationId(created.id);
      setActiveSection('assistant');
      return created.id;
    } catch (error) {
      const msg = normalizeApiError(error).message;
      setChatError(msg);
      return null;
    } finally {
      creatingConversationRef.current = false;
      setIsCreatingConversation(false);
    }
  }

  function handleSelectConversation(conversationId: string) {
    setActiveConversationId(conversationId);
    setActiveSection('assistant');
    setChatError(null);
    setConversationStatusMessage(null);

    if (isDemoPreview) return;

    const target = conversations.find((conv) => conv.id === conversationId);
    if (!target) return;

    const hasPendingDraft = target.messages.some(
      (msg) => msg.confirmationDraft?.status === 'pending'
    );
    if (!target.messagesLoaded || hasPendingDraft) {
      void loadConversationDetail(conversationId);
    }
  }

  async function handleConfirmDeleteConversation() {
    if (!deleteTarget || deletingConversationRef.current) {
      return;
    }

    const target = deleteTarget;
    if (isDemoPreview) {
      const remaining = conversations.filter((conv) => conv.id !== target.id);
      setConversations(remaining);
      if (activeConversationId === target.id) {
        setActiveConversationId(remaining[0]?.id ?? null);
      }
      setDeleteTarget(null);
      setDeleteError(null);
      setConversationStatusMessage('Conversation deleted.');
      return;
    }

    deletingConversationRef.current = true;
    setIsDeletingConversation(true);
    setDeleteError(null);
    try {
      await assistantService.deleteConversation(target.id);
      const remaining = conversationsRef.current.filter(
        (conv) => conv.id !== target.id
      );
      setConversations(remaining);
      setDeleteTarget(null);
      setChatError(null);
      setConversationStatusMessage('Conversation deleted.');

      if (activeConversationIdRef.current === target.id) {
        const fallback = remaining[0] ?? null;
        setActiveConversationId(fallback?.id ?? null);
        if (
          fallback &&
          (!fallback.messagesLoaded ||
            fallback.messages.some(
              (m) => m.confirmationDraft?.status === 'pending'
            ))
        ) {
          void loadConversationDetail(fallback.id);
        }
      }
    } catch (error) {
      setDeleteError(normalizeApiError(error).message);
    } finally {
      deletingConversationRef.current = false;
      setIsDeletingConversation(false);
    }
  }

  async function handleSendMessage(prompt: string) {
    if (sendingConversationId && sendingConversationId === activeConversationId) {
      return;
    }

    setChatError(null);
    setLastFailedPrompt(null);
    setConversationStatusMessage(null);
    setActiveSection('assistant');

    let targetConvId = activeConversationId;
    const existingConv = targetConvId
      ? conversations.find((c) => c.id === targetConvId)
      : undefined;

    if (!existingConv) {
      targetConvId = await createNewConversation();
      if (!targetConvId) {
        setLastFailedPrompt(prompt);
        return;
      }
    }

    const guaranteedConvId = targetConvId as string;
    const userMsg: ChatMessage = {
      id: `msg-user-${Date.now()}`,
      role: 'user',
      content: prompt,
      timestamp: new Date().toISOString(),
    };

    setConversations((prev) =>
      prev.map((conv) =>
        conv.id === guaranteedConvId
          ? {
              ...conv,
              title:
                conv.messages.length === 0
                  ? prompt.slice(0, 42) + (prompt.length > 42 ? '…' : '')
                  : conv.title,
              updatedAt: userMsg.timestamp,
              messagesLoaded: true,
              messageCount: conv.messages.length + 1,
              messages: [...conv.messages, userMsg],
            }
          : conv
      )
    );

    setSendingConversationId(guaranteedConvId);
    try {
      let assistantReply: ChatMessage;

      if (isDemoPreview) {
        await new Promise((resolve) => setTimeout(resolve, 450));
        assistantReply = buildDemoAssistantReply(
          prompt,
          leaveBalance ?? demoEmployeeRecord.leaveBalance
        );
      } else {
        // Backend loads authoritative conversation history from MySQL for persisted conversations
        assistantReply = await assistantService.sendMessage(
          guaranteedConvId,
          prompt,
          []
        );
      }

      setConversations((prev) => {
        if (!prev.some((conv) => conv.id === guaranteedConvId)) {
          return prev;
        }
        return sortConversationsByRecent(
          prev.map((conv) =>
            conv.id === guaranteedConvId
              ? {
                  ...conv,
                  updatedAt: assistantReply.timestamp,
                  messagesLoaded: true,
                  messageCount: conv.messages.length + 1,
                  messages: [...conv.messages, assistantReply],
                }
              : conv
          )
        );
      });
    } catch (error) {
      const normalized = normalizeApiError(error);
      if (activeConversationIdRef.current === guaranteedConvId) {
        setChatError(normalized.message);
        setLastFailedPrompt(prompt);
      }
    } finally {
      setSendingConversationId((curr) =>
        curr === guaranteedConvId ? null : curr
      );
    }
  }

  async function handleConfirmDraft(
    messageId: string,
    draftId: string,
    confirmed: boolean
  ) {
    if (!activeConversation) return;

    const targetConvId = activeConversation.id;
    const targetMessage = activeConversation.messages.find((m) => m.id === messageId);
    const draft = targetMessage?.confirmationDraft;
    if (!draft) return;

    const draftStatus: 'confirmed' | 'cancelled' = confirmed
      ? 'confirmed'
      : 'cancelled';

    if (!isDemoPreview) {
      if (confirmingDraftId === draftId || draft.status !== 'pending') {
        return;
      }

      setConfirmingDraftId(draftId);
      setDraftErrors((prev) => {
        const next = { ...prev };
        delete next[draftId];
        return next;
      });

      try {
        const resultMsg = await assistantService.confirmAction(
          targetConvId,
          draftId,
          confirmed
        );
        setConversations((prev) =>
          sortConversationsByRecent(
            prev.map((conv) =>
              conv.id === targetConvId
                ? {
                    ...conv,
                    updatedAt: resultMsg.timestamp,
                    messageCount: conv.messages.length + 1,
                    messages: conv.messages
                      .map((msg) =>
                        msg.id === messageId && msg.confirmationDraft
                          ? {
                              ...msg,
                              confirmationDraft: {
                                ...msg.confirmationDraft,
                                status: draftStatus,
                                createdRecordId: resultMsg.createdRecordId ?? null,
                              },
                            }
                          : msg
                      )
                      .concat(resultMsg),
                  }
                : conv
            )
          )
        );
        if (confirmed) {
          if (draft.actionType === 'leave_request') {
            void loadLeaveData();
          } else if (draft.actionType === 'hr_ticket') {
            void loadTickets();
          }
        }
      } catch (error) {
        const normalized = normalizeApiError(error);
        const lowerMsg = normalized.message.toLowerCase();
        const isExpiredError = lowerMsg.includes('expired');
        const isTerminalError =
          isExpiredError ||
          lowerMsg.includes('already') ||
          lowerMsg.includes('integrity');

        setDraftErrors((prev) => ({
          ...prev,
          [draftId]: normalized.message,
        }));

        if (isTerminalError) {
          setConversations((prev) =>
            prev.map((conv) =>
              conv.id === targetConvId
                ? {
                    ...conv,
                    messages: conv.messages.map((msg) =>
                      msg.id === messageId && msg.confirmationDraft
                        ? {
                            ...msg,
                            confirmationDraft: {
                              ...msg.confirmationDraft,
                              status: isExpiredError ? 'expired' : 'failed',
                            },
                          }
                        : msg
                    ),
                  }
                : conv
            )
          );
        }
      } finally {
        setConfirmingDraftId(null);
      }
      return;
    }

    // Isolated UI preview confirmation update (no backend write)
    const nowIso = new Date().toISOString();
    let followUpMessage: ChatMessage;

    if (!confirmed) {
      followUpMessage = {
        id: `msg-cancel-${Date.now()}`,
        role: 'assistant',
        timestamp: nowIso,
        content:
          'Understood — I cancelled the submission. No leave request or ticket was created.',
      };
    } else if (draft.actionType === 'leave_request') {
      const newId = `LR-2026-0${Math.floor(50 + Math.random() * 40)}`;
      const newLeave: LeaveRequest = {
        id: newId,
        employeeId: demoEmployeeRecord.id,
        employeeName: demoEmployeeRecord.name,
        department: demoEmployeeRecord.department,
        leaveType: 'Annual Leave',
        startDate: '2026-12-23',
        endDate: '2026-12-24',
        days: 2,
        reason: 'Personal year-end break',
        status: 'Pending',
        submittedAt: nowIso,
      };
      setLeaveRequests((prev) => [newLeave, ...prev]);
      followUpMessage = {
        id: `msg-ok-${Date.now()}`,
        role: 'assistant',
        timestamp: nowIso,
        toolExecution: {
          toolName: 'submit_leave_request',
          status: 'completed',
          summary: `Created request ${newId} with Pending status`,
        },
        content: `Your leave request **${newId}** has been submitted with **Pending** status and routed to HR for review.`,
      };
    } else {
      const newTicketId = `TKT-2026-${Math.floor(120 + Math.random() * 70)}`;
      const newTicket: HRTicket = {
        id: newTicketId,
        employeeId: demoEmployeeRecord.id,
        employeeName: demoEmployeeRecord.name,
        department: demoEmployeeRecord.department,
        category: 'Payroll & Benefits',
        subject: 'Payroll deduction / benefits clarification',
        description:
          draft.fields.find((f) => f.label === 'Description')?.value ||
          'Employee requested HR follow-up via AI Assistant.',
        priority: 'Medium',
        status: 'Open',
        createdAt: nowIso,
        updatedAt: nowIso,
      };
      setTickets((prev) => [newTicket, ...prev]);
      followUpMessage = {
        id: `msg-ok-${Date.now()}`,
        role: 'assistant',
        timestamp: nowIso,
        toolExecution: {
          toolName: 'create_hr_support_ticket',
          status: 'completed',
          summary: `Created ticket ${newTicketId} with Open status`,
        },
        content: `HR support ticket **${newTicketId}** has been created with **Open** status. You can track HR updates from your Support Tickets panel.`,
      };
    }

    setConversations((prev) =>
      prev.map((conv) =>
        conv.id === activeConversation.id
          ? {
              ...conv,
              updatedAt: nowIso,
              messages: conv.messages
                .map((msg) =>
                  msg.id === messageId && msg.confirmationDraft
                    ? {
                        ...msg,
                        confirmationDraft: {
                          ...msg.confirmationDraft,
                          status: draftStatus,
                        },
                      }
                    : msg
                )
                .concat(followUpMessage),
            }
          : conv
      )
    );
  }

  async function handleLogout() {
    setConversations([]);
    setActiveConversationId(null);
    setChatError(null);
    setConversationsError(null);
    setConversationStatusMessage(null);
    setDeleteTarget(null);
    await logout();
    navigate('/login', { replace: true });
  }

  const conversationHistorySidebar = (
    <div>
      <div className="mb-2 flex items-center justify-between px-2">
        <span className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          <History className="h-3.5 w-3.5" />
          <span>Recent Chats</span>
        </span>
        <button
          type="button"
          disabled={isCreatingConversation}
          onClick={() => void createNewConversation()}
          aria-label="Start new conversation"
          className="rounded p-1 text-slate-400 transition-colors hover:bg-white/10 hover:text-white disabled:opacity-50"
        >
          {isCreatingConversation ? (
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
          ) : (
            <Plus className="h-3.5 w-3.5" />
          )}
        </button>
      </div>
      {isLoadingConversations ? (
        <div className="flex items-center gap-2 px-2.5 py-2 text-xs text-slate-400">
          <Loader2 className="h-3.5 w-3.5 animate-spin" />
          <span>Loading chats...</span>
        </div>
      ) : conversationsError ? (
        <div className="mx-1 rounded-lg border border-rose-400/30 bg-rose-950/40 p-2.5 text-xs text-rose-200">
          <p className="leading-snug">{conversationsError}</p>
          <button
            type="button"
            onClick={() => void loadConversations()}
            aria-label="Retry loading conversations"
            className="mt-2 inline-flex items-center gap-1 rounded bg-white/10 px-2 py-1 text-[11px] font-medium text-white hover:bg-white/20"
          >
            <RefreshCw className="h-3 w-3" />
            <span>Retry chats</span>
          </button>
        </div>
      ) : conversations.length === 0 ? (
        <p className="px-2.5 py-1.5 text-[11px] leading-relaxed text-slate-400">
          No saved chats yet. Click + or ask a question to start.
        </p>
      ) : (
        <div className="space-y-1">
          {conversations.map((conv) => {
            const isCurrent =
              activeSection === 'assistant' && conv.id === activeConversationId;
            return (
              <div
                key={conv.id}
                className={cn(
                  'group flex items-center gap-1 rounded-lg px-1.5 py-1 text-xs transition-colors',
                  isCurrent
                    ? 'bg-white/15 font-medium text-white'
                    : 'text-slate-300 hover:bg-white/5 hover:text-white'
                )}
              >
                <button
                  type="button"
                  onClick={() => handleSelectConversation(conv.id)}
                  className="min-w-0 flex-1 truncate px-1.5 py-1 text-left"
                >
                  {conv.title}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setDeleteError(null);
                    setDeleteTarget(conv);
                  }}
                  aria-label={`Delete conversation ${conv.title}`}
                  title="Delete conversation"
                  className="shrink-0 rounded p-1 text-slate-400 transition-colors hover:bg-white/10 hover:text-rose-300 focus:opacity-100 sm:opacity-75 sm:group-hover:opacity-100"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );

  const headerTitle =
    activeSection === 'assistant'
      ? 'AI Employee Support Assistant'
      : activeSection === 'leave'
      ? 'Leave Balance & Requests'
      : 'HR Support Tickets';

  return (
    <AppShell
      user={user}
      isDemoPreview={isDemoPreview}
      workspaceLabel="Employee Portal"
      pageTitle={headerTitle}
      pageSubtitle="Centralized organizational knowledge & controlled self-service"
      navItems={navItems}
      activeNavId={activeSection}
      onSelectNav={(id) => setActiveSection(id as EmployeeNavSection)}
      sidebarExtra={conversationHistorySidebar}
      onLogout={handleLogout}
    >
      {activeSection === 'assistant' ? (
        <div className="mx-auto grid max-w-[1440px] grid-cols-1 gap-5 p-4 sm:p-6 xl:h-full xl:min-h-0 xl:grid-cols-[minmax(0,1fr)_320px] xl:grid-rows-[minmax(0,1fr)] xl:overflow-hidden">
          <AssistantWorkspace
            userName={user.name}
            activeConversation={activeConversation}
            suggestedQuestions={DEMO_SUGGESTED_QUESTIONS}
            isSending={isSending}
            isCreatingConversation={isCreatingConversation}
            isLoadingMessages={isLoadingActiveMessages}
            confirmingDraftId={confirmingDraftId}
            draftErrors={draftErrors}
            errorMessage={chatError}
            statusMessage={conversationStatusMessage}
            canRetryLastMessage={Boolean(lastFailedPrompt)}
            isDemoPreview={isDemoPreview}
            onDismissError={() => {
              setChatError(null);
              setLastFailedPrompt(null);
            }}
            onDismissStatus={() => setConversationStatusMessage(null)}
            onRetryLastMessage={() => {
              if (lastFailedPrompt) {
                void handleSendMessage(lastFailedPrompt);
              }
            }}
            onOpenTickets={() => setActiveSection('tickets')}
            onNewConversation={() => void createNewConversation()}
            onSendMessage={handleSendMessage}
            onConfirmDraft={handleConfirmDraft}
          />
          <div className="min-w-0 xl:min-h-0 xl:overflow-y-auto xl:pr-1 custom-scrollbar">
            <EmployeeQuickRail
              leaveBalance={leaveBalance}
              leaveRequests={leaveRequests}
              tickets={tickets}
              isLoadingLeave={isLoadingLeave}
              leaveError={leaveError}
              onRetryLeave={() => void loadLeaveData()}
              isLoadingTickets={isLoadingTickets}
              ticketError={ticketError}
              onRetryTickets={() => void loadTickets()}
              onOpenSection={(section) => setActiveSection(section)}
            />
          </div>
        </div>
      ) : (
        <div className="mx-auto max-w-5xl">
          <EmployeeRecordsView
            mode={activeSection}
            leaveBalance={leaveBalance}
            leaveRequests={leaveRequests}
            tickets={tickets}
            isLoadingLeave={isLoadingLeave}
            leaveError={leaveError}
            onRetryLeave={() => void loadLeaveData()}
            onSubmitLeaveRequest={handleSubmitLeaveRequest}
            isLoadingTickets={isLoadingTickets}
            ticketError={ticketError}
            onRetryTickets={() => void loadTickets()}
            onCreateTicket={handleCreateTicket}
            onLoadTicketComments={handleLoadTicketComments}
          />
        </div>
      )}
      <DeleteConversationModal
        conversationTitle={deleteTarget?.title ?? null}
        isDeleting={isDeletingConversation}
        errorMessage={deleteError}
        onCancel={() => {
          if (!isDeletingConversation) {
            setDeleteTarget(null);
            setDeleteError(null);
          }
        }}
        onConfirm={() => void handleConfirmDeleteConversation()}
      />
    </AppShell>
  );
}
