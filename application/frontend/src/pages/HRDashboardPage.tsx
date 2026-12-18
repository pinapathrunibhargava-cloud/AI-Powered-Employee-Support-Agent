import { useCallback, useEffect, useState } from 'react';
import {
  CalendarClock,
  FolderKanban,
  LayoutDashboard,
  LifeBuoy,
  Users,
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { AppShell, type SidebarNavItem } from '@/components/layout/AppShell';
import { HrOverviewCards, type HrTabId } from '@/components/hr/HrOverviewCards';
import { LeaveRequestsPanel } from '@/components/hr/LeaveRequestsPanel';
import { TicketManagementPanel } from '@/components/hr/TicketManagementPanel';
import { EmployeeDirectoryPanel } from '@/components/hr/EmployeeDirectoryPanel';
import { KnowledgeBasePanel } from '@/components/hr/KnowledgeBasePanel';
import { useAuth } from '@/hooks/useAuth';
import { normalizeApiError } from '@/services/apiClient';
import { hrService } from '@/services/hrService';
import {
  DEMO_HR_TICKETS,
  DEMO_KNOWLEDGE_DOCUMENTS,
  DEMO_LEAVE_REQUESTS,
} from '@/demo/demoData';
import { DEMO_EMPLOYEES } from '@/demo/demoUsers';
import type {
  EmployeeRecord,
  HRTicket,
  KnowledgeDocument,
  LeaveRequest,
  RebuildIndexResponse,
  TicketComment,
  TicketStatus,
  UploadKnowledgeDocumentPayload,
} from '@/types';

export function HRDashboardPage() {
  const { user, isDemoPreview, logout } = useAuth();
  const navigate = useNavigate();

  const [activeTab, setActiveTab] = useState<HrTabId>('overview');

  const [leaveRequests, setLeaveRequests] = useState<LeaveRequest[]>(() =>
    isDemoPreview ? DEMO_LEAVE_REQUESTS : []
  );
  const [isLoadingLeave, setIsLoadingLeave] = useState<boolean>(() => !isDemoPreview);
  const [leaveError, setLeaveError] = useState<string | null>(null);

  const [tickets, setTickets] = useState<HRTicket[]>(() =>
    isDemoPreview ? DEMO_HR_TICKETS : []
  );
  const [isLoadingTickets, setIsLoadingTickets] = useState<boolean>(() => !isDemoPreview);
  const [ticketError, setTicketError] = useState<string | null>(null);

  const [documents, setDocuments] = useState<KnowledgeDocument[]>(() =>
    isDemoPreview ? DEMO_KNOWLEDGE_DOCUMENTS : []
  );
  const [isLoadingDocuments, setIsLoadingDocuments] = useState<boolean>(
    () => !isDemoPreview
  );
  const [documentsError, setDocumentsError] = useState<string | null>(null);
  const [employees, setEmployees] = useState<EmployeeRecord[]>(() =>
    isDemoPreview ? DEMO_EMPLOYEES : []
  );
  const [isLoadingEmployees, setIsLoadingEmployees] = useState<boolean>(
    () => !isDemoPreview
  );
  const [employeesError, setEmployeesError] = useState<string | null>(null);

  const loadLeaveRequests = useCallback(async () => {
    if (isDemoPreview) {
      setLeaveRequests(DEMO_LEAVE_REQUESTS);
      setIsLoadingLeave(false);
      setLeaveError(null);
      return;
    }

    setIsLoadingLeave(true);
    setLeaveError(null);
    try {
      const data = await hrService.getAllLeaveRequests();
      setLeaveRequests(data);
    } catch (error) {
      setLeaveError(normalizeApiError(error).message);
    } finally {
      setIsLoadingLeave(false);
    }
  }, [isDemoPreview]);

  const loadTickets = useCallback(async () => {
    if (isDemoPreview) {
      setTickets(DEMO_HR_TICKETS);
      setIsLoadingTickets(false);
      setTicketError(null);
      return;
    }

    setIsLoadingTickets(true);
    setTicketError(null);
    try {
      const data = await hrService.getAllTickets();
      setTickets(data);
    } catch (error) {
      setTicketError(normalizeApiError(error).message);
    } finally {
      setIsLoadingTickets(false);
    }
  }, [isDemoPreview]);

  const loadDocuments = useCallback(async () => {
    if (isDemoPreview) {
      setDocuments(DEMO_KNOWLEDGE_DOCUMENTS);
      setIsLoadingDocuments(false);
      setDocumentsError(null);
      return;
    }

    setIsLoadingDocuments(true);
    setDocumentsError(null);
    try {
      const response = await hrService.getDocuments({ page: 1, pageSize: 50 });
      setDocuments(response.items);
    } catch (error) {
      setDocumentsError(normalizeApiError(error).message);
    } finally {
      setIsLoadingDocuments(false);
    }
  }, [isDemoPreview]);

  const loadEmployees = useCallback(async () => {
    if (isDemoPreview) {
      setEmployees(DEMO_EMPLOYEES);
      setIsLoadingEmployees(false);
      setEmployeesError(null);
      return;
    }

    setIsLoadingEmployees(true);
    setEmployeesError(null);
    try {
      const data = await hrService.getEmployees();
      setEmployees(data);
    } catch (error) {
      setEmployeesError(normalizeApiError(error).message);
    } finally {
      setIsLoadingEmployees(false);
    }
  }, [isDemoPreview]);

  useEffect(() => {
    if (!user) return;
    void loadLeaveRequests();
    void loadTickets();
    void loadEmployees();
    void loadDocuments();
  }, [user, loadLeaveRequests, loadTickets, loadEmployees, loadDocuments]);

  if (!user) return null;

  const totalLeaveCount = leaveRequests.length;
  const pendingLeaveCount = leaveRequests.filter((r) => r.status === 'Pending').length;
  const approvedLeaveCount = leaveRequests.filter((r) => r.status === 'Approved').length;
  const rejectedLeaveCount = leaveRequests.filter((r) => r.status === 'Rejected').length;

  const totalTicketCount = tickets.length;
  const openTicketCount = tickets.filter((t) => t.status === 'Open').length;
  const inProgressTicketCount = tickets.filter(
    (t) => t.status === 'In Progress'
  ).length;
  const resolvedTicketCount = tickets.filter((t) => t.status === 'Resolved').length;
  const activeTicketCount = openTicketCount + inProgressTicketCount;

  const navItems: SidebarNavItem[] = [
    {
      id: 'overview',
      label: 'Overview',
      icon: <LayoutDashboard className="h-4 w-4" />,
    },
    {
      id: 'leave',
      label: 'Leave Requests',
      icon: <CalendarClock className="h-4 w-4" />,
      badge: pendingLeaveCount,
    },
    {
      id: 'tickets',
      label: 'Support Tickets',
      icon: <LifeBuoy className="h-4 w-4" />,
      badge: activeTicketCount,
    },
    {
      id: 'employees',
      label: 'Employee Info',
      icon: <Users className="h-4 w-4" />,
      badge: employees.length,
    },
    {
      id: 'documents',
      label: 'Knowledge Base',
      icon: <FolderKanban className="h-4 w-4" />,
      badge: documents.length,
    },
  ];

  async function handleDecideLeave(
    requestId: string,
    decision: 'Approved' | 'Rejected',
    note: string
  ) {
    if (!isDemoPreview) {
      await hrService.decideLeaveRequest(requestId, decision, note);
      await loadLeaveRequests();
      return;
    }

    setLeaveRequests((prev) =>
      prev.map((item) =>
        item.id === requestId
          ? {
              ...item,
              status: decision,
              decisionNote: note || undefined,
              reviewedBy: user?.name,
              reviewedAt: new Date().toISOString(),
            }
          : item
      )
    );
  }

  async function handleUpdateTicket(
    ticketId: string,
    status: TicketStatus,
    resolutionComment: string
  ) {
    if (!isDemoPreview) {
      await hrService.updateTicket(ticketId, status, resolutionComment);
      await loadTickets();
      return;
    }

    setTickets((prev) =>
      prev.map((item) =>
        item.id === ticketId
          ? {
              ...item,
              status,
              resolutionComment: resolutionComment || undefined,
              assignedTo: user?.name,
              updatedAt: new Date().toISOString(),
            }
          : item
      )
    );
  }

  async function handleLoadTicketComments(
    ticketId: string
  ): Promise<TicketComment[]> {
    if (isDemoPreview) {
      return [];
    }
    return hrService.getTicketComments(ticketId);
  }

  async function handleUploadDocument(
    payload: UploadKnowledgeDocumentPayload
  ): Promise<KnowledgeDocument> {
    if (!isDemoPreview) {
      const created = await hrService.uploadDocument(payload);
      await loadDocuments();
      return created;
    }

    await new Promise((resolve) => setTimeout(resolve, 250));
    const sizeLabel =
      payload.file.size >= 1024 * 1024
        ? `${(payload.file.size / (1024 * 1024)).toFixed(1)} MB`
        : `${Math.max(1, Math.round(payload.file.size / 1024))} KB`;

    const newDoc: KnowledgeDocument = {
      id: `doc-${Date.now()}`,
      title: payload.title || payload.file.name.replace(/\.[^.]+$/, ''),
      filename: payload.file.name,
      originalFilename: payload.file.name,
      category: payload.category,
      description: payload.description,
      fileSizeLabel: sizeLabel,
      uploadedAt: new Date().toISOString(),
      uploadedBy: user?.name ?? 'HR Personnel',
      status: 'Indexed',
      chunkCount: 16,
      hasExtractedText: true,
    };
    setDocuments((prev) => [newDoc, ...prev]);
    return newDoc;
  }

  async function handleDeleteDocument(documentId: string): Promise<void> {
    if (!isDemoPreview) {
      await hrService.deleteDocument(documentId);
      await loadDocuments();
      return;
    }
    setDocuments((prev) => prev.filter((item) => item.id !== documentId));
  }

  async function handleRetryDocument(
    documentId: string
  ): Promise<KnowledgeDocument | void> {
    if (!isDemoPreview) {
      const retried = await hrService.retryDocumentProcessing(documentId);
      await loadDocuments();
      return retried;
    }
    setDocuments((prev) =>
      prev.map((item) =>
        item.id === documentId ? { ...item, status: 'Indexed', chunkCount: 12 } : item
      )
    );
  }

  async function handleInspectDocument(
    documentId: string
  ): Promise<KnowledgeDocument> {
    if (!isDemoPreview) {
      return hrService.getDocumentDetails(documentId);
    }
    const found = documents.find((d) => d.id === documentId);
    if (!found) {
      throw new Error('Document not found in preview state.');
    }
    return found;
  }

  async function handleIndexDocument(
    documentId: string
  ): Promise<KnowledgeDocument | void> {
    if (!isDemoPreview) {
      const updated = await hrService.indexDocument(documentId);
      await loadDocuments();
      return updated;
    }
    setDocuments((prev) =>
      prev.map((item) =>
        item.id === documentId
          ? {
              ...item,
              indexingStatus: 'Indexed',
              indexedChunkCount: item.chunkCount,
              lastIndexedAt: new Date().toISOString(),
            }
          : item
      )
    );
  }

  async function handleRebuildVectorIndex(): Promise<RebuildIndexResponse | void> {
    if (!isDemoPreview) {
      const result = await hrService.rebuildVectorIndex();
      await loadDocuments();
      return result;
    }
    return {
      totalProcessedDocuments: documents.length,
      indexedDocuments: documents.length,
      failedDocuments: 0,
      totalVectors: documents.reduce((acc, doc) => acc + doc.chunkCount, 0),
    };
  }

  async function handleLogout() {
    await logout();
    navigate('/login', { replace: true });
  }

  const pageMeta: Record<HrTabId, { title: string; subtitle: string }> = {
    overview: {
      title: 'HR Operations Overview',
      subtitle: 'Monitor leave requests, HR support tickets, and pending approvals',
    },
    leave: {
      title: 'Leave Request Management',
      subtitle: 'Review employee leave submissions and record HR approval decisions',
    },
    tickets: {
      title: 'HR Support Tickets',
      subtitle: 'Update ticket statuses and publish resolution comments for employees',
    },
    employees: {
      title: 'Employee Information',
      subtitle: 'View employee profiles, department assignments, and leave balances',
    },
    documents: {
      title: 'RAG Knowledge Base Documents',
      subtitle: 'Upload company policies and inspect document indexing status',
    },
  };

  return (
    <AppShell
      user={user}
      isDemoPreview={isDemoPreview}
      workspaceLabel="HR Operations"
      pageTitle={pageMeta[activeTab].title}
      pageSubtitle={pageMeta[activeTab].subtitle}
      navItems={navItems}
      activeNavId={activeTab}
      onSelectNav={(id) => setActiveTab(id as HrTabId)}
      onLogout={handleLogout}
    >
      <div className="mx-auto max-w-[1440px] space-y-6 p-4 sm:p-6">
        {activeTab === 'overview' ? (
          <>
            <HrOverviewCards
              totalLeaveCount={totalLeaveCount}
              pendingLeaveCount={pendingLeaveCount}
              approvedLeaveCount={approvedLeaveCount}
              rejectedLeaveCount={rejectedLeaveCount}
              isLoadingLeave={isLoadingLeave}
              totalTicketCount={totalTicketCount}
              openTicketCount={openTicketCount}
              inProgressTicketCount={inProgressTicketCount}
              resolvedTicketCount={resolvedTicketCount}
              isLoadingTickets={isLoadingTickets}
              onNavigateTab={setActiveTab}
            />
            <LeaveRequestsPanel
              requests={leaveRequests}
              compact
              isLoading={isLoadingLeave}
              errorMessage={leaveError}
              onRetry={() => void loadLeaveRequests()}
              onDecideLeave={handleDecideLeave}
            />
            <TicketManagementPanel
              tickets={tickets}
              isLoading={isLoadingTickets}
              errorMessage={ticketError}
              onRetry={() => void loadTickets()}
              onUpdateTicket={handleUpdateTicket}
              onLoadComments={handleLoadTicketComments}
            />
          </>
        ) : null}

        {activeTab === 'leave' ? (
          <LeaveRequestsPanel
            requests={leaveRequests}
            isLoading={isLoadingLeave}
            errorMessage={leaveError}
            onRetry={() => void loadLeaveRequests()}
            onDecideLeave={handleDecideLeave}
          />
        ) : null}

        {activeTab === 'tickets' ? (
          <TicketManagementPanel
            tickets={tickets}
            isLoading={isLoadingTickets}
            errorMessage={ticketError}
            onRetry={() => void loadTickets()}
            onUpdateTicket={handleUpdateTicket}
            onLoadComments={handleLoadTicketComments}
          />
        ) : null}

        {activeTab === 'employees' ? (
          <EmployeeDirectoryPanel
            employees={employees}
            isLoading={isLoadingEmployees}
            errorMessage={employeesError}
            onRetry={() => void loadEmployees()}
          />
        ) : null}

        {activeTab === 'documents' ? (
          <KnowledgeBasePanel
            documents={documents}
            isLoading={isLoadingDocuments}
            errorMessage={documentsError}
            onRefresh={() => void loadDocuments()}
            onUploadDocument={handleUploadDocument}
            onDeleteDocument={handleDeleteDocument}
            onRetryDocument={handleRetryDocument}
            onIndexDocument={handleIndexDocument}
            onRebuildIndex={handleRebuildVectorIndex}
            onInspectDocument={handleInspectDocument}
          />
        ) : null}
      </div>
    </AppShell>
  );
}
