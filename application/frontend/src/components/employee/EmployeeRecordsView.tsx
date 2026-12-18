import { useState, type FormEvent } from 'react';
import {
  CalendarDays,
  CalendarPlus,
  ChevronDown,
  ChevronUp,
  LifeBuoy,
  Loader2,
  MessageSquare,
  PlusCircle,
  RefreshCw,
  Send,
} from 'lucide-react';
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
import { formatShortDate } from '@/lib/utils';
import type {
  HRTicket,
  LeaveBalance,
  LeaveRequest,
  LeaveRequestCreatePayload,
  LeaveType,
  TicketCategory,
  TicketComment,
  TicketCreatePayload,
  TicketPriority,
} from '@/types';

interface EmployeeRecordsViewProps {
  mode: 'leave' | 'tickets';
  leaveBalance: LeaveBalance | null;
  leaveRequests: LeaveRequest[];
  tickets: HRTicket[];
  isLoadingLeave?: boolean;
  leaveError?: string | null;
  onRetryLeave?: () => void;
  onSubmitLeaveRequest: (payload: LeaveRequestCreatePayload) => Promise<LeaveRequest>;
  isLoadingTickets?: boolean;
  ticketError?: string | null;
  onRetryTickets?: () => void;
  onCreateTicket: (payload: TicketCreatePayload) => Promise<HRTicket>;
  onLoadTicketComments?: (ticketId: string) => Promise<TicketComment[]>;
}

interface LeaveFormErrors {
  leaveType?: string;
  startDate?: string;
  endDate?: string;
  reason?: string;
}

interface TicketFormErrors {
  category?: string;
  subject?: string;
  description?: string;
}

const LEAVE_TYPES: LeaveType[] = ['Annual Leave', 'Sick Leave', 'Casual Leave'];

const TICKET_CATEGORIES: TicketCategory[] = [
  'Payroll & Benefits',
  'Leave & Attendance',
  'Policy Clarification',
  'Onboarding & Access',
  'Workplace & HR Operations',
];

const TICKET_PRIORITIES: TicketPriority[] = ['Low', 'Medium', 'High'];

function calculateInclusiveDays(startDate: string, endDate: string): number | null {
  if (!startDate || !endDate) return null;
  const start = new Date(`${startDate}T00:00:00Z`);
  const end = new Date(`${endDate}T00:00:00Z`);
  if (Number.isNaN(start.getTime()) || Number.isNaN(end.getTime())) return null;
  const diffDays = Math.round((end.getTime() - start.getTime()) / 86400000) + 1;
  return diffDays;
}

export function EmployeeRecordsView({
  mode,
  leaveBalance,
  leaveRequests,
  tickets,
  isLoadingLeave = false,
  leaveError = null,
  onRetryLeave,
  onSubmitLeaveRequest,
  isLoadingTickets = false,
  ticketError = null,
  onRetryTickets,
  onCreateTicket,
  onLoadTicketComments,
}: EmployeeRecordsViewProps) {
  // Leave Form State
  const [leaveType, setLeaveType] = useState<LeaveType>('Annual Leave');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [reason, setReason] = useState('');
  const [formErrors, setFormErrors] = useState<LeaveFormErrors>({});
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitSuccess, setSubmitSuccess] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // HR Ticket Form State
  const [ticketCategory, setTicketCategory] =
    useState<TicketCategory>('Payroll & Benefits');
  const [ticketPriority, setTicketPriority] = useState<TicketPriority>('Medium');
  const [ticketSubject, setTicketSubject] = useState('');
  const [ticketDescription, setTicketDescription] = useState('');
  const [ticketFormErrors, setTicketFormErrors] = useState<TicketFormErrors>({});
  const [ticketSubmitError, setTicketSubmitError] = useState<string | null>(null);
  const [ticketSubmitSuccess, setTicketSubmitSuccess] = useState<string | null>(null);
  const [isSubmittingTicket, setIsSubmittingTicket] = useState(false);

  // Expanded ticket comments cache
  const [expandedTicketId, setExpandedTicketId] = useState<string | null>(null);
  const [commentsByTicket, setCommentsByTicket] = useState<
    Record<string, TicketComment[]>
  >({});
  const [loadingCommentsFor, setLoadingCommentsFor] = useState<string | null>(null);

  if (mode === 'leave') {
    const totalEntitlement = leaveBalance
      ? leaveBalance.totalEntitlement ??
        leaveBalance.annualTotal + leaveBalance.sickTotal + leaveBalance.casualTotal
      : 0;
    const totalUsed = leaveBalance
      ? leaveBalance.annualUsed + leaveBalance.sickUsed + leaveBalance.casualUsed
      : 0;
    const totalRemaining = leaveBalance
      ? leaveBalance.annualRemaining +
        leaveBalance.sickRemaining +
        leaveBalance.casualRemaining
      : 0;

    const cards = leaveBalance
      ? [
          {
            title: 'Total Entitlement',
            remaining: totalRemaining,
            used: totalUsed,
            total: totalEntitlement,
            highlight: true,
          },
          {
            title: 'Annual Leave',
            remaining: leaveBalance.annualRemaining,
            used: leaveBalance.annualUsed,
            total: leaveBalance.annualTotal,
            highlight: false,
          },
          {
            title: 'Sick Leave',
            remaining: leaveBalance.sickRemaining,
            used: leaveBalance.sickUsed,
            total: leaveBalance.sickTotal,
            highlight: false,
          },
          {
            title: 'Casual Leave',
            remaining: leaveBalance.casualRemaining,
            used: leaveBalance.casualUsed,
            total: leaveBalance.casualTotal,
            highlight: false,
          },
        ]
      : [];

    const requestedDays = calculateInclusiveDays(startDate, endDate);

    function validateLeaveForm(): LeaveFormErrors {
      const errors: LeaveFormErrors = {};
      if (!leaveType) {
        errors.leaveType = 'Select a leave type.';
      }
      if (!startDate) {
        errors.startDate = 'Start date is required.';
      }
      if (!endDate) {
        errors.endDate = 'End date is required.';
      } else if (startDate && endDate < startDate) {
        errors.endDate = 'End date cannot be earlier than start date.';
      }

      const trimmedReason = reason.trim();
      if (!trimmedReason) {
        errors.reason = 'Reason for leave is required.';
      } else if (trimmedReason.length < 3) {
        errors.reason = 'Reason must be at least 3 characters.';
      }
      return errors;
    }

    async function handleLeaveSubmit(event: FormEvent<HTMLFormElement>) {
      event.preventDefault();
      setSubmitError(null);
      setSubmitSuccess(null);

      const errors = validateLeaveForm();
      setFormErrors(errors);
      if (Object.keys(errors).length > 0) {
        return;
      }

      setIsSubmitting(true);
      try {
        const created = await onSubmitLeaveRequest({
          leaveType,
          startDate,
          endDate,
          reason: reason.trim(),
        });
        setSubmitSuccess(
          `Leave request ${created.id} (${created.leaveType}, ${created.days} ${
            created.days === 1 ? 'day' : 'days'
          }) submitted with ${created.status} status.`
        );
        setStartDate('');
        setEndDate('');
        setReason('');
        setFormErrors({});
      } catch (error) {
        setSubmitError(normalizeApiError(error).message);
      } finally {
        setIsSubmitting(false);
      }
    }

    return (
      <div className="space-y-6 p-4 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="font-display text-lg font-bold text-slate-900">
              Leave Balance &amp; Submitted Requests
            </h2>
            <p className="text-xs text-slate-500">
              View your leave balances, submit new leave applications, and track HR approval decisions.
            </p>
          </div>
          {onRetryLeave ? (
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={onRetryLeave}
              disabled={isLoadingLeave}
            >
              <RefreshCw
                className={`h-3.5 w-3.5 ${isLoadingLeave ? 'animate-spin' : ''}`}
              />
              <span>Refresh Balances</span>
            </Button>
          ) : null}
        </div>

        {leaveError ? (
          <AlertBanner
            variant="error"
            title="Unable to load leave records"
            message={leaveError}
          />
        ) : null}

        {/* Leave Balance Cards */}
        {isLoadingLeave && !leaveBalance ? (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[0, 1, 2, 3].map((slot) => (
              <Card key={slot}>
                <CardContent className="space-y-2 p-5">
                  <div className="h-3 w-24 animate-pulse rounded bg-slate-200" />
                  <div className="h-8 w-20 animate-pulse rounded bg-slate-200" />
                  <div className="h-3 w-32 animate-pulse rounded bg-slate-100" />
                </CardContent>
              </Card>
            ))}
          </div>
        ) : leaveBalance ? (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {cards.map((card) => (
              <Card
                key={card.title}
                className={
                  card.highlight ? 'border-indigo-200 bg-indigo-50/30' : undefined
                }
              >
                <CardContent className="p-5">
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    {card.title}
                  </p>
                  <p className="mt-2 font-display text-3xl font-bold text-slate-900 tabular-nums">
                    {card.remaining}{' '}
                    <span className="text-sm font-medium text-slate-400">days left</span>
                  </p>
                  <p className="mt-1 text-xs text-slate-500 tabular-nums">
                    {card.used} used of {card.total} days entitlement
                  </p>
                </CardContent>
              </Card>
            ))}
          </div>
        ) : null}

        {/* Submit Leave Request Form */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <CalendarPlus className="h-4 w-4 text-indigo-600" />
              <span>Submit Leave Request</span>
            </CardTitle>
            <CardDescription>
              All submitted leave applications start in Pending status and require HR approval.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {submitSuccess ? (
              <AlertBanner
                variant="success"
                title="Leave request submitted"
                message={submitSuccess}
                onDismiss={() => setSubmitSuccess(null)}
                className="mb-4"
              />
            ) : null}

            {submitError ? (
              <AlertBanner
                variant="error"
                title="Leave submission failed"
                message={submitError}
                onDismiss={() => setSubmitError(null)}
                className="mb-4"
              />
            ) : null}

            <form onSubmit={handleLeaveSubmit} noValidate className="space-y-4">
              <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
                <div>
                  <label
                    htmlFor="leave-type-select"
                    className="mb-1.5 block text-xs font-semibold text-slate-700"
                  >
                    Leave Type
                  </label>
                  <select
                    id="leave-type-select"
                    value={leaveType}
                    onChange={(e) => {
                      setLeaveType(e.target.value as LeaveType);
                      if (formErrors.leaveType) {
                        setFormErrors((prev) => ({ ...prev, leaveType: undefined }));
                      }
                    }}
                    className="flex h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-900 shadow-sm focus-visible:border-indigo-500 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-100"
                  >
                    {LEAVE_TYPES.map((typeOption) => (
                      <option key={typeOption} value={typeOption}>
                        {typeOption}
                      </option>
                    ))}
                  </select>
                  {formErrors.leaveType ? (
                    <p className="mt-1 text-xs font-medium text-rose-600">
                      {formErrors.leaveType}
                    </p>
                  ) : null}
                </div>

                <div>
                  <label
                    htmlFor="leave-start-date"
                    className="mb-1.5 block text-xs font-semibold text-slate-700"
                  >
                    Start Date
                  </label>
                  <Input
                    id="leave-start-date"
                    type="date"
                    value={startDate}
                    hasError={Boolean(formErrors.startDate)}
                    onChange={(e) => {
                      setStartDate(e.target.value);
                      if (formErrors.startDate || formErrors.endDate) {
                        setFormErrors((prev) => ({
                          ...prev,
                          startDate: undefined,
                          endDate: undefined,
                        }));
                      }
                    }}
                  />
                  {formErrors.startDate ? (
                    <p className="mt-1 text-xs font-medium text-rose-600">
                      {formErrors.startDate}
                    </p>
                  ) : null}
                </div>

                <div>
                  <label
                    htmlFor="leave-end-date"
                    className="mb-1.5 block text-xs font-semibold text-slate-700"
                  >
                    End Date
                  </label>
                  <Input
                    id="leave-end-date"
                    type="date"
                    value={endDate}
                    hasError={Boolean(formErrors.endDate)}
                    onChange={(e) => {
                      setEndDate(e.target.value);
                      if (formErrors.endDate) {
                        setFormErrors((prev) => ({ ...prev, endDate: undefined }));
                      }
                    }}
                  />
                  {formErrors.endDate ? (
                    <p className="mt-1 text-xs font-medium text-rose-600">
                      {formErrors.endDate}
                    </p>
                  ) : null}
                </div>
              </div>

              <div>
                <div className="mb-1.5 flex items-center justify-between">
                  <label
                    htmlFor="leave-reason-input"
                    className="block text-xs font-semibold text-slate-700"
                  >
                    Reason for Leave
                  </label>
                  {requestedDays !== null && requestedDays >= 1 ? (
                    <span className="text-xs font-medium text-indigo-700 tabular-nums">
                      Duration: {requestedDays}{' '}
                      {requestedDays === 1 ? 'day' : 'days'}
                    </span>
                  ) : null}
                </div>
                <Textarea
                  id="leave-reason-input"
                  rows={3}
                  value={reason}
                  onChange={(e) => {
                    setReason(e.target.value);
                    if (formErrors.reason) {
                      setFormErrors((prev) => ({ ...prev, reason: undefined }));
                    }
                  }}
                  placeholder="Briefly describe the reason for your leave request..."
                />
                {formErrors.reason ? (
                  <p className="mt-1 text-xs font-medium text-rose-600">
                    {formErrors.reason}
                  </p>
                ) : null}
              </div>

              <div className="flex justify-end">
                <Button type="submit" disabled={isSubmitting}>
                  {isSubmitting ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      <span>Submitting Request...</span>
                    </>
                  ) : (
                    <>
                      <Send className="h-4 w-4" />
                      <span>Submit Leave Request</span>
                    </>
                  )}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>

        {/* Leave Request History */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <CalendarDays className="h-4 w-4 text-indigo-600" />
              <span>Your Leave Request History ({leaveRequests.length})</span>
            </CardTitle>
          </CardHeader>
          <CardContent>
            {isLoadingLeave && leaveRequests.length === 0 ? (
              <div className="flex items-center gap-2 py-8 text-xs text-slate-500">
                <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
                <span>Loading leave request history...</span>
              </div>
            ) : leaveRequests.length === 0 ? (
              <EmptyState
                icon={<CalendarDays className="h-5 w-5" />}
                title="No leave requests submitted"
                description="Use the Submit Leave Request form above to apply for leave."
              />
            ) : (
              <div className="divide-y divide-slate-100">
                {leaveRequests.map((req) => (
                  <div
                    key={req.id}
                    className="flex flex-col justify-between gap-3 py-4 first:pt-1 last:pb-1 sm:flex-row sm:items-center"
                  >
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-xs font-semibold text-slate-500">
                          {req.id}
                        </span>
                        <span className="text-sm font-semibold text-slate-900">
                          {req.leaveType}
                        </span>
                        <StatusBadge status={req.status} />
                      </div>
                      <p className="mt-1 text-xs text-slate-600">
                        {formatShortDate(req.startDate)} – {formatShortDate(req.endDate)} (
                        {req.days} {req.days === 1 ? 'day' : 'days'}) · {req.reason}
                      </p>
                      {req.decisionNote ? (
                        <p className="mt-1.5 rounded-md bg-slate-50 px-2.5 py-1.5 text-xs text-slate-600">
                          <span className="font-semibold text-slate-700">
                            HR Remarks{req.reviewedBy ? ` (${req.reviewedBy})` : ''}:
                          </span>{' '}
                          {req.decisionNote}
                        </p>
                      ) : null}
                    </div>
                    <p className="shrink-0 text-xs text-slate-400 tabular-nums">
                      Submitted {formatShortDate(req.submittedAt)}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    );
  }

  function validateTicketForm(): TicketFormErrors {
    const errors: TicketFormErrors = {};
    if (!ticketCategory) {
      errors.category = 'Select an HR support category.';
    }
    const trimmedSubject = ticketSubject.trim();
    if (!trimmedSubject) {
      errors.subject = 'Ticket subject is required.';
    } else if (trimmedSubject.length < 3) {
      errors.subject = 'Subject must be at least 3 characters.';
    }
    const trimmedDesc = ticketDescription.trim();
    if (!trimmedDesc) {
      errors.description = 'Detailed description is required.';
    } else if (trimmedDesc.length < 5) {
      errors.description = 'Description must be at least 5 characters.';
    }
    return errors;
  }

  async function handleTicketSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setTicketSubmitError(null);
    setTicketSubmitSuccess(null);

    const errors = validateTicketForm();
    setTicketFormErrors(errors);
    if (Object.keys(errors).length > 0) {
      return;
    }

    setIsSubmittingTicket(true);
    try {
      const created = await onCreateTicket({
        category: ticketCategory,
        priority: ticketPriority,
        subject: ticketSubject.trim(),
        description: ticketDescription.trim(),
      });
      setTicketSubmitSuccess(
        `HR support ticket ${created.id} created with ${created.status} status.`
      );
      setTicketSubject('');
      setTicketDescription('');
      setTicketFormErrors({});
    } catch (error) {
      setTicketSubmitError(normalizeApiError(error).message);
    } finally {
      setIsSubmittingTicket(false);
    }
  }

  async function toggleComments(ticketId: string) {
    if (expandedTicketId === ticketId) {
      setExpandedTicketId(null);
      return;
    }
    setExpandedTicketId(ticketId);
    if (!onLoadTicketComments) return;

    setLoadingCommentsFor(ticketId);
    try {
      const loaded = await onLoadTicketComments(ticketId);
      setCommentsByTicket((prev) => ({ ...prev, [ticketId]: loaded }));
    } catch {
      // Keep UI resilient; resolutionComment already renders if present
    } finally {
      setLoadingCommentsFor(null);
    }
  }

  return (
    <div className="space-y-6 p-4 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-display text-lg font-bold text-slate-900">
            My HR Support Tickets
          </h2>
          <p className="text-xs text-slate-500">
            Submit HR support requests and monitor progress and resolution comments from HR personnel.
          </p>
        </div>
        {onRetryTickets ? (
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={onRetryTickets}
            disabled={isLoadingTickets}
          >
            <RefreshCw
              className={`h-3.5 w-3.5 ${isLoadingTickets ? 'animate-spin' : ''}`}
            />
            <span>Refresh Tickets</span>
          </Button>
        ) : null}
      </div>

      {ticketError ? (
        <AlertBanner
          variant="error"
          title="Unable to load HR support tickets"
          message={ticketError}
        />
      ) : null}

      {/* Create HR Support Ticket Form */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <PlusCircle className="h-4 w-4 text-indigo-600" />
            <span>Create HR Support Ticket</span>
          </CardTitle>
          <CardDescription>
            Raise an HR-related issue (payroll, benefits, leave policy, onboarding, or HR operations).
          </CardDescription>
        </CardHeader>
        <CardContent>
          {ticketSubmitSuccess ? (
            <AlertBanner
              variant="success"
              title="Ticket created"
              message={ticketSubmitSuccess}
              onDismiss={() => setTicketSubmitSuccess(null)}
              className="mb-4"
            />
          ) : null}

          {ticketSubmitError ? (
            <AlertBanner
              variant="error"
              title="Ticket creation failed"
              message={ticketSubmitError}
              onDismiss={() => setTicketSubmitError(null)}
              className="mb-4"
            />
          ) : null}

          <form onSubmit={handleTicketSubmit} noValidate className="space-y-4">
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <div>
                <label
                  htmlFor="ticket-category-select"
                  className="mb-1.5 block text-xs font-semibold text-slate-700"
                >
                  HR Ticket Category
                </label>
                <select
                  id="ticket-category-select"
                  value={ticketCategory}
                  onChange={(e) => {
                    setTicketCategory(e.target.value as TicketCategory);
                    if (ticketFormErrors.category) {
                      setTicketFormErrors((prev) => ({
                        ...prev,
                        category: undefined,
                      }));
                    }
                  }}
                  className="flex h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-900 shadow-sm focus-visible:border-indigo-500 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-100"
                >
                  {TICKET_CATEGORIES.map((category) => (
                    <option key={category} value={category}>
                      {category}
                    </option>
                  ))}
                </select>
                {ticketFormErrors.category ? (
                  <p className="mt-1 text-xs font-medium text-rose-600">
                    {ticketFormErrors.category}
                  </p>
                ) : null}
              </div>

              <div>
                <label
                  htmlFor="ticket-priority-select"
                  className="mb-1.5 block text-xs font-semibold text-slate-700"
                >
                  Priority
                </label>
                <select
                  id="ticket-priority-select"
                  value={ticketPriority}
                  onChange={(e) =>
                    setTicketPriority(e.target.value as TicketPriority)
                  }
                  className="flex h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-900 shadow-sm focus-visible:border-indigo-500 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-100"
                >
                  {TICKET_PRIORITIES.map((priority) => (
                    <option key={priority} value={priority}>
                      {priority}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div>
              <label
                htmlFor="ticket-subject-input"
                className="mb-1.5 block text-xs font-semibold text-slate-700"
              >
                Subject
              </label>
              <Input
                id="ticket-subject-input"
                value={ticketSubject}
                hasError={Boolean(ticketFormErrors.subject)}
                onChange={(e) => {
                  setTicketSubject(e.target.value);
                  if (ticketFormErrors.subject) {
                    setTicketFormErrors((prev) => ({
                      ...prev,
                      subject: undefined,
                    }));
                  }
                }}
                placeholder="Brief summary of your HR inquiry or issue"
              />
              {ticketFormErrors.subject ? (
                <p className="mt-1 text-xs font-medium text-rose-600">
                  {ticketFormErrors.subject}
                </p>
              ) : null}
            </div>

            <div>
              <label
                htmlFor="ticket-description-input"
                className="mb-1.5 block text-xs font-semibold text-slate-700"
              >
                Detailed Description
              </label>
              <Textarea
                id="ticket-description-input"
                rows={3}
                value={ticketDescription}
                onChange={(e) => {
                  setTicketDescription(e.target.value);
                  if (ticketFormErrors.description) {
                    setTicketFormErrors((prev) => ({
                      ...prev,
                      description: undefined,
                    }));
                  }
                }}
                placeholder="Provide context, dates, or policy details for HR review..."
              />
              {ticketFormErrors.description ? (
                <p className="mt-1 text-xs font-medium text-rose-600">
                  {ticketFormErrors.description}
                </p>
              ) : null}
            </div>

            <div className="flex justify-end">
              <Button type="submit" disabled={isSubmittingTicket}>
                {isSubmittingTicket ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    <span>Submitting Ticket...</span>
                  </>
                ) : (
                  <>
                    <Send className="h-4 w-4" />
                    <span>Submit HR Ticket</span>
                  </>
                )}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {/* Submitted Tickets List */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <LifeBuoy className="h-4 w-4 text-blue-600" />
            <span>Submitted HR Tickets ({tickets.length})</span>
          </CardTitle>
        </CardHeader>
        <CardContent>
          {isLoadingTickets && tickets.length === 0 ? (
            <div className="flex items-center gap-2 py-8 text-xs text-slate-500">
              <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
              <span>Loading your HR support tickets...</span>
            </div>
          ) : tickets.length === 0 ? (
            <EmptyState
              icon={<LifeBuoy className="h-5 w-5" />}
              title="No HR support tickets yet"
              description="Use the Create HR Support Ticket form above when you need assistance from HR personnel."
              action={
                ticketError && onRetryTickets ? (
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    onClick={onRetryTickets}
                  >
                    <RefreshCw className="h-3.5 w-3.5" />
                    <span>Retry</span>
                  </Button>
                ) : undefined
              }
            />
          ) : (
            <div className="divide-y divide-slate-100">
              {tickets.map((ticket) => {
                const isExpanded = expandedTicketId === ticket.id;
                const thread = commentsByTicket[ticket.id] ?? [];
                return (
                  <div key={ticket.id} className="space-y-2 py-4 first:pt-1 last:pb-1">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-xs font-semibold text-slate-500">
                          {ticket.id}
                        </span>
                        <span className="text-sm font-semibold text-slate-900">
                          {ticket.subject}
                        </span>
                      </div>
                      <div className="flex items-center gap-1.5">
                        <PriorityBadge priority={ticket.priority} />
                        <StatusBadge status={ticket.status} />
                      </div>
                    </div>

                    <p className="text-xs text-slate-600">{ticket.description}</p>

                    <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-400">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge variant="neutral" className="text-[10px]">
                          {ticket.category}
                        </Badge>
                        {ticket.assignedTo ? (
                          <span>Assigned: {ticket.assignedTo}</span>
                        ) : null}
                        <span>Created {formatShortDate(ticket.createdAt)}</span>
                        <span>·</span>
                        <span>Updated {formatShortDate(ticket.updatedAt)}</span>
                      </div>
                      {onLoadTicketComments ? (
                        <button
                          type="button"
                          onClick={() => void toggleComments(ticket.id)}
                          className="inline-flex items-center gap-1 font-medium text-indigo-600 hover:text-indigo-700"
                        >
                          <MessageSquare className="h-3 w-3" />
                          <span>{isExpanded ? 'Hide Comments' : 'View Comments'}</span>
                          {isExpanded ? (
                            <ChevronUp className="h-3 w-3" />
                          ) : (
                            <ChevronDown className="h-3 w-3" />
                          )}
                        </button>
                      ) : null}
                    </div>

                    {ticket.resolutionComment ? (
                      <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-700">
                        <span className="font-semibold text-slate-900">HR Update:</span>{' '}
                        {ticket.resolutionComment}
                      </div>
                    ) : null}

                    {isExpanded ? (
                      <div className="mt-2 rounded-lg border border-slate-200 bg-slate-50/60 p-3">
                        {loadingCommentsFor === ticket.id ? (
                          <div className="flex items-center gap-2 text-xs text-slate-500">
                            <Loader2 className="h-3.5 w-3.5 animate-spin text-indigo-600" />
                            <span>Loading comments...</span>
                          </div>
                        ) : thread.length === 0 ? (
                          <p className="text-xs text-slate-500">
                            No comment history recorded on this ticket yet.
                          </p>
                        ) : (
                          <div className="space-y-2">
                            {thread.map((entry) => (
                              <div
                                key={entry.id}
                                className="rounded-md border border-slate-200 bg-white px-3 py-2 text-xs"
                              >
                                <div className="flex items-center justify-between gap-2">
                                  <span className="font-semibold text-slate-900">
                                    {entry.authorName}{' '}
                                    <span className="font-normal text-slate-400">
                                      ({entry.authorRole.toUpperCase()})
                                    </span>
                                  </span>
                                  <span className="text-[11px] text-slate-400">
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
                );
              })}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
