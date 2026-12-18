import { useState } from 'react';
import {
  CalendarCheck2,
  Check,
  Loader2,
  RefreshCw,
  Search,
  X,
} from 'lucide-react';
import { AlertBanner } from '@/components/ui/AlertBanner';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { Input } from '@/components/ui/Input';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { Textarea } from '@/components/ui/Textarea';
import { normalizeApiError } from '@/services/apiClient';
import { cn, formatShortDate } from '@/lib/utils';
import type { LeaveRequest, LeaveStatus } from '@/types';

interface LeaveRequestsPanelProps {
  requests: LeaveRequest[];
  compact?: boolean;
  isLoading?: boolean;
  errorMessage?: string | null;
  onRetry?: () => void;
  onDecideLeave: (
    requestId: string,
    decision: 'Approved' | 'Rejected',
    note: string
  ) => Promise<void>;
}

const STATUS_FILTERS: Array<'All' | LeaveStatus> = [
  'All',
  'Pending',
  'Approved',
  'Rejected',
];

export function LeaveRequestsPanel({
  requests,
  compact = false,
  isLoading = false,
  errorMessage = null,
  onRetry,
  onDecideLeave,
}: LeaveRequestsPanelProps) {
  const [statusFilter, setStatusFilter] = useState<'All' | LeaveStatus>(
    compact ? 'Pending' : 'All'
  );
  const [searchQuery, setSearchQuery] = useState('');
  const [reviewingTarget, setReviewingTarget] = useState<{
    request: LeaveRequest;
    decision: 'Approved' | 'Rejected';
  } | null>(null);
  const [decisionNote, setDecisionNote] = useState('');
  const [noteError, setNoteError] = useState<string | null>(null);
  const [decisionError, setDecisionError] = useState<string | null>(null);
  const [decisionSuccess, setDecisionSuccess] = useState<string | null>(null);
  const [isSubmittingDecision, setIsSubmittingDecision] = useState(false);

  const filteredRequests = requests.filter((req) => {
    const matchesStatus = statusFilter === 'All' || req.status === statusFilter;
    const q = searchQuery.trim().toLowerCase();
    const matchesSearch =
      !q ||
      req.employeeName.toLowerCase().includes(q) ||
      (req.employeeCode ?? '').toLowerCase().includes(q) ||
      req.id.toLowerCase().includes(q) ||
      req.department.toLowerCase().includes(q) ||
      req.leaveType.toLowerCase().includes(q);
    return matchesStatus && matchesSearch;
  });

  const visibleRequests = compact ? filteredRequests.slice(0, 4) : filteredRequests;

  function openDecisionDialog(
    request: LeaveRequest,
    decision: 'Approved' | 'Rejected'
  ) {
    setReviewingTarget({ request, decision });
    setDecisionNote('');
    setNoteError(null);
    setDecisionError(null);
    setDecisionSuccess(null);
  }

  async function submitDecision() {
    if (!reviewingTarget) return;

    const trimmedNote = decisionNote.trim();
    if (reviewingTarget.decision === 'Rejected' && !trimmedNote) {
      setNoteError(
        'Please enter rejection remarks so the employee understands the decision.'
      );
      return;
    }

    setNoteError(null);
    setDecisionError(null);
    setIsSubmittingDecision(true);

    try {
      await onDecideLeave(
        reviewingTarget.request.id,
        reviewingTarget.decision,
        trimmedNote
      );
      setDecisionSuccess(
        `Leave request ${reviewingTarget.request.id} (${reviewingTarget.request.employeeName}) has been ${reviewingTarget.decision}.`
      );
      setReviewingTarget(null);
      setDecisionNote('');
    } catch (error) {
      setDecisionError(normalizeApiError(error).message);
    } finally {
      setIsSubmittingDecision(false);
    }
  }

  return (
    <Card>
      <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <CardTitle>
            {compact ? 'Pending Leave Requests' : 'Employee Leave Requests'}
          </CardTitle>
          <CardDescription>
            Review submitted leave applications and record HR approval or rejection decisions.
          </CardDescription>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {!compact ? (
            <>
              <div className="relative w-full sm:w-56">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
                <Input
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search employee, code, or ID..."
                  aria-label="Search leave requests"
                  className="h-9 pl-8 text-xs"
                />
              </div>
              <div className="flex rounded-lg border border-slate-200 bg-slate-50 p-0.5">
                {STATUS_FILTERS.map((status) => (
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
            </>
          ) : null}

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
      </CardHeader>

      <CardContent className="space-y-4">
        {errorMessage ? (
          <AlertBanner
            variant="error"
            title="Unable to load leave requests"
            message={errorMessage}
          />
        ) : null}

        {decisionSuccess ? (
          <AlertBanner
            variant="success"
            title="Leave decision recorded"
            message={decisionSuccess}
            onDismiss={() => setDecisionSuccess(null)}
          />
        ) : null}

        {decisionError && !reviewingTarget ? (
          <AlertBanner
            variant="error"
            title="Unable to update leave request"
            message={decisionError}
            onDismiss={() => setDecisionError(null)}
          />
        ) : null}

        {/* Inline Decision Confirmation Drawer */}
        {reviewingTarget ? (
          <div className="rounded-xl border border-indigo-200 bg-indigo-50/50 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h4 className="text-sm font-bold text-slate-900">
                Confirm Leave{' '}
                {reviewingTarget.decision === 'Approved' ? 'Approval' : 'Rejection'} ·{' '}
                <span className="font-mono text-indigo-700">
                  {reviewingTarget.request.id}
                </span>
              </h4>
              <button
                type="button"
                disabled={isSubmittingDecision}
                onClick={() => setReviewingTarget(null)}
                aria-label="Cancel review"
                className="rounded p-1 text-slate-400 hover:bg-white hover:text-slate-600 disabled:opacity-50"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <p className="mt-1 text-xs text-slate-600">
              {reviewingTarget.request.employeeName}
              {reviewingTarget.request.employeeCode
                ? ` (${reviewingTarget.request.employeeCode})`
                : ''}{' '}
              · {reviewingTarget.request.department} —{' '}
              {reviewingTarget.request.leaveType},{' '}
              {formatShortDate(reviewingTarget.request.startDate)} to{' '}
              {formatShortDate(reviewingTarget.request.endDate)} (
              {reviewingTarget.request.days}{' '}
              {reviewingTarget.request.days === 1 ? 'day' : 'days'})
            </p>

            {decisionError ? (
              <AlertBanner
                variant="error"
                title="Decision could not be saved"
                message={decisionError}
                onDismiss={() => setDecisionError(null)}
                className="mt-3"
              />
            ) : null}

            <div className="mt-3">
              <label
                htmlFor="hr-leave-decision-note"
                className="mb-1 block text-xs font-semibold text-slate-700"
              >
                {reviewingTarget.decision === 'Rejected'
                  ? 'Rejection Remarks (Required)'
                  : 'HR Decision Note (Optional)'}
              </label>
              <Textarea
                id="hr-leave-decision-note"
                rows={2}
                value={decisionNote}
                disabled={isSubmittingDecision}
                onChange={(e) => {
                  setDecisionNote(e.target.value);
                  if (noteError) setNoteError(null);
                }}
                placeholder={
                  reviewingTarget.decision === 'Rejected'
                    ? 'Explain why this leave request is being rejected...'
                    : 'Optional note visible to the employee...'
                }
                className="min-h-[64px] bg-white text-xs"
              />
              {noteError ? (
                <p className="mt-1 text-xs font-medium text-rose-600">{noteError}</p>
              ) : null}
            </div>
            <div className="mt-3 flex flex-wrap gap-2">
              <Button
                type="button"
                size="sm"
                disabled={isSubmittingDecision}
                variant={
                  reviewingTarget.decision === 'Approved' ? 'success' : 'destructive'
                }
                onClick={() => void submitDecision()}
              >
                {isSubmittingDecision ? (
                  <>
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    <span>Saving Decision...</span>
                  </>
                ) : reviewingTarget.decision === 'Approved' ? (
                  <>
                    <Check className="h-3.5 w-3.5" />
                    <span>Confirm Approval</span>
                  </>
                ) : (
                  <>
                    <X className="h-3.5 w-3.5" />
                    <span>Confirm Rejection</span>
                  </>
                )}
              </Button>
              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={isSubmittingDecision}
                onClick={() => setReviewingTarget(null)}
              >
                Cancel
              </Button>
            </div>
          </div>
        ) : null}

        {isLoading && requests.length === 0 ? (
          <div className="flex items-center justify-center gap-2 py-10 text-xs text-slate-500">
            <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
            <span>Loading employee leave requests...</span>
          </div>
        ) : visibleRequests.length === 0 ? (
          <EmptyState
            icon={<CalendarCheck2 className="h-5 w-5" />}
            title="No matching leave requests"
            description="Adjust your status filter or search query to inspect other leave records."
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
          <div className="overflow-x-auto">
            <table className="w-full min-w-[760px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                  <th className="pb-3 pr-4">Request</th>
                  <th className="pb-3 pr-4">Employee</th>
                  <th className="pb-3 pr-4">Type &amp; Dates</th>
                  <th className="pb-3 pr-4">Reason</th>
                  <th className="pb-3 pr-4">Status</th>
                  <th className="pb-3 text-right">HR Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {visibleRequests.map((req) => (
                  <tr
                    key={req.id}
                    className="align-top transition-colors hover:bg-slate-50/60"
                  >
                    <td className="py-3.5 pr-4">
                      <span className="font-mono font-semibold text-slate-700">
                        {req.id}
                      </span>
                      <p className="mt-0.5 text-[11px] text-slate-400 tabular-nums">
                        {formatShortDate(req.submittedAt)}
                      </p>
                    </td>
                    <td className="py-3.5 pr-4">
                      <p className="font-semibold text-slate-900">{req.employeeName}</p>
                      <p className="text-[11px] text-slate-500">
                        {req.employeeCode ? `${req.employeeCode} · ` : ''}
                        {req.department}
                      </p>
                    </td>
                    <td className="py-3.5 pr-4">
                      <p className="font-medium text-slate-900">{req.leaveType}</p>
                      <p className="text-[11px] text-slate-500 tabular-nums">
                        {formatShortDate(req.startDate)} –{' '}
                        {formatShortDate(req.endDate)} ({req.days}{' '}
                        {req.days === 1 ? 'day' : 'days'})
                      </p>
                    </td>
                    <td className="max-w-[240px] py-3.5 pr-4 text-slate-600">
                      <p>{req.reason}</p>
                      {req.decisionNote ? (
                        <p className="mt-1 text-[11px] text-slate-500">
                          <span className="font-semibold">Decision note:</span>{' '}
                          {req.decisionNote}
                        </p>
                      ) : null}
                    </td>
                    <td className="py-3.5 pr-4">
                      <StatusBadge status={req.status} />
                    </td>
                    <td className="py-3.5 text-right">
                      {req.status === 'Pending' ? (
                        <div className="inline-flex items-center gap-1.5">
                          <Button
                            type="button"
                            size="sm"
                            variant="success"
                            onClick={() => openDecisionDialog(req, 'Approved')}
                          >
                            <Check className="h-3.5 w-3.5" />
                            <span>Approve</span>
                          </Button>
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            onClick={() => openDecisionDialog(req, 'Rejected')}
                            className="border-rose-200 text-rose-700 hover:bg-rose-50 hover:text-rose-800"
                          >
                            <X className="h-3.5 w-3.5" />
                            <span>Reject</span>
                          </Button>
                        </div>
                      ) : (
                        <span className="text-[11px] text-slate-400">
                          Reviewed by {req.reviewedBy || 'HR'}
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
