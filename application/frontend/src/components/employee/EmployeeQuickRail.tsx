import {
  ArrowUpRight,
  CalendarDays,
  CalendarPlus,
  LifeBuoy,
  Loader2,
  PlusCircle,
  RefreshCw,
} from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { PriorityBadge } from '@/components/ui/PriorityBadge';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { formatShortDate } from '@/lib/utils';
import type { HRTicket, LeaveBalance, LeaveRequest } from '@/types';

interface EmployeeQuickRailProps {
  leaveBalance: LeaveBalance | null;
  leaveRequests: LeaveRequest[];
  tickets: HRTicket[];
  isLoadingLeave?: boolean;
  leaveError?: string | null;
  onRetryLeave?: () => void;
  isLoadingTickets?: boolean;
  ticketError?: string | null;
  onRetryTickets?: () => void;
  onOpenSection: (section: 'leave' | 'tickets') => void;
}

export function EmployeeQuickRail({
  leaveBalance,
  leaveRequests,
  tickets,
  isLoadingLeave = false,
  leaveError = null,
  onRetryLeave,
  isLoadingTickets = false,
  ticketError = null,
  onRetryTickets,
  onOpenSection,
}: EmployeeQuickRailProps) {
  const totalEntitlement = leaveBalance
    ? leaveBalance.totalEntitlement ??
      leaveBalance.annualTotal + leaveBalance.sickTotal + leaveBalance.casualTotal
    : 0;
  const totalRemaining = leaveBalance
    ? leaveBalance.annualRemaining +
      leaveBalance.sickRemaining +
      leaveBalance.casualRemaining
    : 0;

  const balanceItems = leaveBalance
    ? [
        {
          label: 'Annual Leave',
          remaining: leaveBalance.annualRemaining,
          total: leaveBalance.annualTotal,
          barColor: 'bg-indigo-600',
        },
        {
          label: 'Sick Leave',
          remaining: leaveBalance.sickRemaining,
          total: leaveBalance.sickTotal,
          barColor: 'bg-blue-500',
        },
        {
          label: 'Casual Leave',
          remaining: leaveBalance.casualRemaining,
          total: leaveBalance.casualTotal,
          barColor: 'bg-slate-600',
        },
      ]
    : [];

  return (
    <aside aria-label="Employee quick access information" className="space-y-4">
      {/* Leave Balance Card */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="flex items-center gap-2 text-sm">
            <CalendarDays className="h-4 w-4 text-indigo-600" />
            <span>Leave Balance</span>
          </CardTitle>
          <button
            type="button"
            onClick={() => onOpenSection('leave')}
            className="inline-flex items-center gap-0.5 text-xs font-medium text-indigo-600 hover:text-indigo-700"
          >
            <span>View all</span>
            <ArrowUpRight className="h-3.5 w-3.5" />
          </button>
        </CardHeader>
        <CardContent className="space-y-3 pt-1">
          {isLoadingLeave ? (
            <div className="flex items-center gap-2 py-4 text-xs text-slate-500">
              <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
              <span>Loading leave balances...</span>
            </div>
          ) : leaveError ? (
            <div className="space-y-2 rounded-lg border border-rose-200 bg-rose-50/70 p-3 text-xs text-rose-800">
              <p>{leaveError}</p>
              {onRetryLeave ? (
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={onRetryLeave}
                  className="bg-white"
                >
                  <RefreshCw className="h-3 w-3" />
                  <span>Retry</span>
                </Button>
              ) : null}
            </div>
          ) : leaveBalance ? (
            <>
              <div className="flex items-center justify-between rounded-lg border border-indigo-100 bg-indigo-50/60 px-3 py-2 text-xs">
                <span className="font-semibold text-slate-700">Total Remaining</span>
                <span className="font-bold text-indigo-700 tabular-nums">
                  {totalRemaining}{' '}
                  <span className="font-normal text-slate-500">/ {totalEntitlement}d</span>
                </span>
              </div>
              {balanceItems.map((item) => {
                const pct =
                  item.total > 0 ? Math.round((item.remaining / item.total) * 100) : 0;
                return (
                  <div key={item.label}>
                    <div className="mb-1 flex items-center justify-between text-xs">
                      <span className="font-medium text-slate-700">{item.label}</span>
                      <span className="font-semibold text-slate-900 tabular-nums">
                        {item.remaining}{' '}
                        <span className="font-normal text-slate-400">/ {item.total}d</span>
                      </span>
                    </div>
                    <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
                      <div
                        className={`h-full rounded-full transition-all ${item.barColor}`}
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </>
          ) : (
            <p className="text-xs text-slate-500">Leave balance unavailable.</p>
          )}

          <Button
            type="button"
            variant="secondary"
            size="sm"
            onClick={() => onOpenSection('leave')}
            className="mt-2 w-full"
          >
            <CalendarPlus className="h-3.5 w-3.5 text-indigo-600" />
            <span>Apply for Leave</span>
          </Button>
        </CardContent>
      </Card>

      {/* Recent Leave Requests */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm">Leave Requests</CardTitle>
          <span className="text-xs font-medium text-slate-400 tabular-nums">
            {leaveRequests.length} total
          </span>
        </CardHeader>
        <CardContent className="space-y-2.5 pt-1">
          {isLoadingLeave ? (
            <div className="flex items-center gap-2 py-2 text-xs text-slate-500">
              <Loader2 className="h-3.5 w-3.5 animate-spin text-indigo-600" />
              <span>Loading requests...</span>
            </div>
          ) : leaveRequests.length === 0 ? (
            <p className="py-2 text-xs text-slate-500">
              No leave requests submitted yet.
            </p>
          ) : (
            leaveRequests.slice(0, 3).map((req) => (
              <div
                key={req.id}
                className="rounded-lg border border-slate-100 bg-slate-50/70 p-2.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-slate-900">
                    {req.leaveType}
                  </span>
                  <StatusBadge status={req.status} />
                </div>
                <p className="mt-1 text-[11px] text-slate-500 tabular-nums">
                  {formatShortDate(req.startDate)} – {formatShortDate(req.endDate)} (
                  {req.days}d)
                </p>
              </div>
            ))
          )}
        </CardContent>
      </Card>

      {/* Recent HR Support Tickets */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="flex items-center gap-2 text-sm">
            <LifeBuoy className="h-4 w-4 text-blue-600" />
            <span>HR Support Tickets</span>
          </CardTitle>
          <button
            type="button"
            onClick={() => onOpenSection('tickets')}
            className="inline-flex items-center gap-0.5 text-xs font-medium text-indigo-600 hover:text-indigo-700"
          >
            <span>View all</span>
            <ArrowUpRight className="h-3.5 w-3.5" />
          </button>
        </CardHeader>
        <CardContent className="space-y-2.5 pt-1">
          {isLoadingTickets ? (
            <div className="flex items-center gap-2 py-2 text-xs text-slate-500">
              <Loader2 className="h-3.5 w-3.5 animate-spin text-indigo-600" />
              <span>Loading HR tickets...</span>
            </div>
          ) : ticketError ? (
            <div className="space-y-2 rounded-lg border border-rose-200 bg-rose-50/70 p-3 text-xs text-rose-800">
              <p>{ticketError}</p>
              {onRetryTickets ? (
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={onRetryTickets}
                  className="bg-white"
                >
                  <RefreshCw className="h-3 w-3" />
                  <span>Retry</span>
                </Button>
              ) : null}
            </div>
          ) : tickets.length === 0 ? (
            <p className="py-1 text-xs text-slate-500">
              No HR support tickets submitted yet.
            </p>
          ) : (
            tickets.slice(0, 3).map((ticket) => (
              <div
                key={ticket.id}
                className="rounded-lg border border-slate-100 bg-slate-50/70 p-2.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-[11px] font-semibold text-slate-500">
                    {ticket.id}
                  </span>
                  <div className="flex items-center gap-1">
                    <PriorityBadge priority={ticket.priority} />
                    <StatusBadge status={ticket.status} />
                  </div>
                </div>
                <p className="mt-1 line-clamp-1 text-xs font-medium text-slate-900">
                  {ticket.subject}
                </p>
              </div>
            ))
          )}
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => onOpenSection('tickets')}
            className="w-full"
          >
            <PlusCircle className="h-3.5 w-3.5 text-indigo-600" />
            <span>Raise HR Ticket</span>
          </Button>
        </CardContent>
      </Card>
    </aside>
  );
}
