import { useCallback, useEffect, useState } from 'react';
import { LifeBuoy, Loader2, MessageSquare, RefreshCw, Search } from 'lucide-react';
import { AlertBanner } from '@/components/ui/AlertBanner';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { Input } from '@/components/ui/Input';
import { PriorityBadge } from '@/components/ui/PriorityBadge';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { Textarea } from '@/components/ui/Textarea';
import { normalizeApiError } from '@/services/apiClient';
import { cn, formatShortDate } from '@/lib/utils';
import type {
  HRTicket,
  TicketCategory,
  TicketComment,
  TicketPriority,
  TicketStatus,
} from '@/types';

interface TicketManagementPanelProps {
  tickets: HRTicket[];
  isLoading?: boolean;
  errorMessage?: string | null;
  onRetry?: () => void;
  onUpdateTicket: (
    ticketId: string,
    status: TicketStatus,
    resolutionComment: string
  ) => Promise<void>;
  onLoadComments?: (ticketId: string) => Promise<TicketComment[]>;
}

const TICKET_STATUSES: TicketStatus[] = ['Open', 'In Progress', 'Resolved', 'Closed'];
const TICKET_PRIORITIES: TicketPriority[] = ['Low', 'Medium', 'High'];
const TICKET_CATEGORIES: TicketCategory[] = [
  'Payroll & Benefits',
  'Leave & Attendance',
  'Policy Clarification',
  'Onboarding & Access',
  'Workplace & HR Operations',
];

export function TicketManagementPanel({
  tickets,
  isLoading = false,
  errorMessage = null,
  onRetry,
  onUpdateTicket,
  onLoadComments,
}: TicketManagementPanelProps) {
  const [statusFilter, setStatusFilter] = useState<'All' | TicketStatus>('All');
  const [priorityFilter, setPriorityFilter] = useState<'All' | TicketPriority>('All');
  const [categoryFilter, setCategoryFilter] = useState<'All' | TicketCategory>('All');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedTicketId, setSelectedTicketId] = useState<string>(
    tickets[0]?.id ?? ''
  );
  const [editStatus, setEditStatus] = useState<TicketStatus>('Open');
  const [resolutionComment, setResolutionComment] = useState('');
  const [isSaving, setIsSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [savedNotice, setSavedNotice] = useState<string | null>(null);

  const [comments, setComments] = useState<TicketComment[]>([]);
  const [isLoadingComments, setIsLoadingComments] = useState(false);

  const filteredTickets = tickets.filter((ticket) => {
    const matchesStatus = statusFilter === 'All' || ticket.status === statusFilter;
    const matchesPriority =
      priorityFilter === 'All' || ticket.priority === priorityFilter;
    const matchesCategory =
      categoryFilter === 'All' || ticket.category === categoryFilter;
    const q = searchQuery.trim().toLowerCase();
    const matchesSearch =
      !q ||
      ticket.subject.toLowerCase().includes(q) ||
      ticket.employeeName.toLowerCase().includes(q) ||
      ticket.department.toLowerCase().includes(q) ||
      ticket.id.toLowerCase().includes(q) ||
      ticket.category.toLowerCase().includes(q);
    return matchesStatus && matchesPriority && matchesCategory && matchesSearch;
  });

  const selectedTicket =
    filteredTickets.find((t) => t.id === selectedTicketId) ?? filteredTickets[0] ?? null;

  const refreshComments = useCallback(
    async (ticketId: string) => {
      if (!onLoadComments) {
        setComments([]);
        return;
      }
      setIsLoadingComments(true);
      try {
        const list = await onLoadComments(ticketId);
        setComments(list);
      } catch {
        setComments([]);
      } finally {
        setIsLoadingComments(false);
      }
    },
    [onLoadComments]
  );

  useEffect(() => {
    if (selectedTicket) {
      setEditStatus(selectedTicket.status);
      setResolutionComment(selectedTicket.resolutionComment ?? '');
      setSaveError(null);
      void refreshComments(selectedTicket.id);
    } else {
      setComments([]);
    }
  }, [selectedTicket?.id, selectedTicket?.status, selectedTicket?.resolutionComment, refreshComments]); // eslint-disable-line react-hooks/exhaustive-deps

  async function handleSaveUpdate() {
    if (!selectedTicket) return;
    setSaveError(null);
    setSavedNotice(null);
    setIsSaving(true);
    try {
      await onUpdateTicket(
        selectedTicket.id,
        editStatus,
        resolutionComment.trim()
      );
      setSavedNotice(
        `Ticket ${selectedTicket.id} updated to ${editStatus}.`
      );
      await refreshComments(selectedTicket.id);
    } catch (error) {
      setSaveError(normalizeApiError(error).message);
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <div className="grid grid-cols-1 gap-5 xl:grid-cols-[minmax(0,1.2fr)_minmax(340px,0.9fr)]">
      {/* Left: Ticket Queue */}
      <Card>
        <CardHeader className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <CardTitle>HR Support Ticket Queue</CardTitle>
              <CardDescription>
                Select an employee-raised HR ticket to update its status or record resolution notes.
              </CardDescription>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-xs font-medium text-slate-500 tabular-nums">
                {filteredTickets.length} tickets
              </span>
              {onRetry ? (
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={onRetry}
                  disabled={isLoading}
                >
                  <RefreshCw
                    className={cn('h-3.5 w-3.5', isLoading ? 'animate-spin' : '')}
                  />
                  <span>Refresh</span>
                </Button>
              ) : null}
            </div>
          </div>

          <div className="flex flex-col gap-2">
            <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
              <div className="relative flex-1">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
                <Input
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search by ticket ID, employee, or subject..."
                  aria-label="Search HR tickets"
                  className="h-9 pl-8 text-xs"
                />
              </div>
              <select
                aria-label="Filter tickets by priority"
                value={priorityFilter}
                onChange={(e) =>
                  setPriorityFilter(e.target.value as 'All' | TicketPriority)
                }
                className="h-9 rounded-lg border border-slate-200 bg-white px-2.5 text-xs text-slate-700 shadow-sm focus-visible:border-indigo-500 focus-visible:outline-none"
              >
                <option value="All">All Priorities</option>
                {TICKET_PRIORITIES.map((priority) => (
                  <option key={priority} value={priority}>
                    {priority} Priority
                  </option>
                ))}
              </select>
              <select
                aria-label="Filter tickets by category"
                value={categoryFilter}
                onChange={(e) =>
                  setCategoryFilter(e.target.value as 'All' | TicketCategory)
                }
                className="h-9 rounded-lg border border-slate-200 bg-white px-2.5 text-xs text-slate-700 shadow-sm focus-visible:border-indigo-500 focus-visible:outline-none"
              >
                <option value="All">All Categories</option>
                {TICKET_CATEGORIES.map((category) => (
                  <option key={category} value={category}>
                    {category}
                  </option>
                ))}
              </select>
            </div>

            <div className="flex flex-wrap rounded-lg border border-slate-200 bg-slate-50 p-0.5 w-fit">
              {(['All', ...TICKET_STATUSES] as const).map((status) => (
                <button
                  key={status}
                  type="button"
                  onClick={() => setStatusFilter(status)}
                  className={cn(
                    'rounded-md px-2.5 py-1 text-xs font-medium transition-colors',
                    statusFilter === status
                      ? 'bg-white text-slate-900 shadow-xs'
                      : 'text-slate-600 hover:text-slate-900'
                  )}
                >
                  {status}
                </button>
              ))}
            </div>
          </div>
        </CardHeader>

        <CardContent className="space-y-3">
          {errorMessage ? (
            <AlertBanner
              variant="error"
              title="Unable to load HR support tickets"
              message={errorMessage}
            />
          ) : null}

          {isLoading && tickets.length === 0 ? (
            <div className="flex items-center justify-center gap-2 py-10 text-xs text-slate-500">
              <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
              <span>Loading HR support tickets...</span>
            </div>
          ) : filteredTickets.length === 0 ? (
            <EmptyState
              icon={<LifeBuoy className="h-5 w-5" />}
              title="No tickets match your filter"
              description="Try clearing the search query or switching to All tickets."
              action={
                errorMessage && onRetry ? (
                  <Button type="button" size="sm" variant="outline" onClick={onRetry}>
                    <RefreshCw className="h-3.5 w-3.5" />
                    <span>Retry</span>
                  </Button>
                ) : undefined
              }
            />
          ) : (
            <div className="space-y-2.5">
              {filteredTickets.map((ticket) => {
                const isSelected = selectedTicket?.id === ticket.id;
                return (
                  <button
                    key={ticket.id}
                    type="button"
                    onClick={() => {
                      setSelectedTicketId(ticket.id);
                      setSavedNotice(null);
                    }}
                    className={cn(
                      'w-full rounded-xl border p-3.5 text-left transition-all',
                      isSelected
                        ? 'border-indigo-400 bg-indigo-50/40 ring-1 ring-indigo-200'
                        : 'border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50/60'
                    )}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-xs font-semibold text-slate-500">
                          {ticket.id}
                        </span>
                        <Badge variant="neutral" className="text-[10px]">
                          {ticket.category}
                        </Badge>
                      </div>
                      <div className="flex items-center gap-1.5">
                        <PriorityBadge priority={ticket.priority} />
                        <StatusBadge status={ticket.status} />
                      </div>
                    </div>
                    <p className="mt-1.5 text-sm font-semibold text-slate-900">
                      {ticket.subject}
                    </p>
                    <div className="mt-1.5 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
                      <span>
                        {ticket.employeeName} · {ticket.department}
                      </span>
                      <span>Updated {formatShortDate(ticket.updatedAt)}</span>
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Right: Ticket Inspector & Status Updater */}
      <Card className="h-fit">
        <CardHeader>
          <CardTitle>Ticket Details &amp; Resolution</CardTitle>
          <CardDescription>
            Status changes and comments are immediately visible in the Employee Portal.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {!selectedTicket ? (
            <EmptyState
              icon={<LifeBuoy className="h-5 w-5" />}
              title="Select a ticket"
              description="Choose a ticket from the queue to review details and update its resolution."
            />
          ) : (
            <div className="space-y-4">
              <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono text-xs font-semibold text-indigo-700">
                    {selectedTicket.id}
                  </span>
                  <div className="flex items-center gap-1.5">
                    <PriorityBadge priority={selectedTicket.priority} />
                    <StatusBadge status={selectedTicket.status} />
                  </div>
                </div>
                <h4 className="mt-1.5 text-sm font-bold text-slate-900">
                  {selectedTicket.subject}
                </h4>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                  {selectedTicket.description}
                </p>
                <div className="mt-3 grid grid-cols-2 gap-2 border-t border-slate-200/80 pt-2.5 text-[11px]">
                  <div>
                    <span className="text-slate-400">Employee</span>
                    <p className="font-medium text-slate-800">
                      {selectedTicket.employeeName} · {selectedTicket.department}
                    </p>
                  </div>
                  <div>
                    <span className="text-slate-400">Assigned HR</span>
                    <p className="font-medium text-slate-800">
                      {selectedTicket.assignedTo || 'Unassigned'}
                    </p>
                  </div>
                  <div>
                    <span className="text-slate-400">Created</span>
                    <p className="font-medium text-slate-800">
                      {formatShortDate(selectedTicket.createdAt)}
                    </p>
                  </div>
                  <div>
                    <span className="text-slate-400">Last Updated</span>
                    <p className="font-medium text-slate-800">
                      {formatShortDate(selectedTicket.updatedAt)}
                    </p>
                  </div>
                </div>
              </div>

              {saveError ? (
                <AlertBanner
                  variant="error"
                  title="Ticket update failed"
                  message={saveError}
                  onDismiss={() => setSaveError(null)}
                />
              ) : null}

              {savedNotice ? (
                <AlertBanner
                  variant="success"
                  title="Ticket updated"
                  message={savedNotice}
                  onDismiss={() => setSavedNotice(null)}
                />
              ) : null}

              <div>
                <label
                  htmlFor="hr-ticket-status"
                  className="mb-1.5 block text-xs font-semibold text-slate-700"
                >
                  Update Ticket Status
                </label>
                <select
                  id="hr-ticket-status"
                  value={editStatus}
                  disabled={isSaving}
                  onChange={(e) => {
                    setEditStatus(e.target.value as TicketStatus);
                    setSavedNotice(null);
                  }}
                  className="flex h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-900 shadow-sm focus-visible:border-indigo-500 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-100"
                >
                  {TICKET_STATUSES.map((status) => (
                    <option key={status} value={status}>
                      {status}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label
                  htmlFor="hr-ticket-comment"
                  className="mb-1.5 block text-xs font-semibold text-slate-700"
                >
                  HR Resolution / Progress Comment
                </label>
                <Textarea
                  id="hr-ticket-comment"
                  rows={3}
                  value={resolutionComment}
                  disabled={isSaving}
                  onChange={(e) => {
                    setResolutionComment(e.target.value);
                    setSavedNotice(null);
                  }}
                  placeholder="Record investigation steps or resolution details for the employee..."
                />
              </div>

              <Button
                type="button"
                disabled={isSaving}
                onClick={() => void handleSaveUpdate()}
                className="w-full"
              >
                {isSaving ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    <span>Saving Ticket Update...</span>
                  </>
                ) : (
                  <span>Save Ticket Update</span>
                )}
              </Button>

              {/* Ticket Comment Audit History */}
              {onLoadComments ? (
                <div className="border-t border-slate-200 pt-3">
                  <p className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-slate-700">
                    <MessageSquare className="h-3.5 w-3.5 text-indigo-600" />
                    <span>Comment &amp; Resolution History ({comments.length})</span>
                  </p>
                  {isLoadingComments ? (
                    <div className="flex items-center gap-2 text-xs text-slate-500">
                      <Loader2 className="h-3.5 w-3.5 animate-spin text-indigo-600" />
                      <span>Loading comment history...</span>
                    </div>
                  ) : comments.length === 0 ? (
                    <p className="text-xs text-slate-400">
                      No comments logged for this ticket yet.
                    </p>
                  ) : (
                    <div className="max-h-44 space-y-2 overflow-y-auto custom-scrollbar">
                      {comments.map((entry) => (
                        <div
                          key={entry.id}
                          className="rounded-lg border border-slate-200 bg-slate-50/70 px-3 py-2 text-xs"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-semibold text-slate-900">
                              {entry.authorName}
                            </span>
                            <span className="text-[10px] text-slate-400">
                              {formatShortDate(entry.createdAt)}
                            </span>
                          </div>
                          <p className="mt-1 text-slate-700">{entry.comment}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              ) : null}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
