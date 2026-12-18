import {
  CalendarCheck2,
  CalendarClock,
  CalendarRange,
  CalendarX2,
  CheckCircle2,
  CircleDot,
  Clock,
  LifeBuoy,
} from 'lucide-react';
import { Card, CardContent } from '@/components/ui/Card';
import { cn } from '@/lib/utils';

export type HrTabId = 'overview' | 'leave' | 'tickets' | 'employees' | 'documents';

interface HrOverviewCardsProps {
  totalLeaveCount: number;
  pendingLeaveCount: number;
  approvedLeaveCount: number;
  rejectedLeaveCount: number;
  isLoadingLeave?: boolean;
  totalTicketCount: number;
  openTicketCount: number;
  inProgressTicketCount: number;
  resolvedTicketCount: number;
  isLoadingTickets?: boolean;
  onNavigateTab: (tab: HrTabId) => void;
}

export function HrOverviewCards({
  totalLeaveCount,
  pendingLeaveCount,
  approvedLeaveCount,
  rejectedLeaveCount,
  isLoadingLeave = false,
  totalTicketCount,
  openTicketCount,
  inProgressTicketCount,
  resolvedTicketCount,
  isLoadingTickets = false,
  onNavigateTab,
}: HrOverviewCardsProps) {
  const leaveMetrics = [
    {
      key: 'total-leave',
      tab: 'leave' as HrTabId,
      label: 'Total Leave Requests',
      value: totalLeaveCount,
      detail: 'All submitted employee applications',
      icon: CalendarRange,
      accent: 'bg-indigo-50 text-indigo-700 ring-indigo-200/80',
    },
    {
      key: 'pending-leave',
      tab: 'leave' as HrTabId,
      label: 'Pending Requests',
      value: pendingLeaveCount,
      detail: 'Awaiting HR approval decision',
      icon: CalendarClock,
      accent: 'bg-amber-50 text-amber-700 ring-amber-200/80',
    },
    {
      key: 'approved-leave',
      tab: 'leave' as HrTabId,
      label: 'Approved Requests',
      value: approvedLeaveCount,
      detail: 'Leave approved & balance deducted',
      icon: CalendarCheck2,
      accent: 'bg-emerald-50 text-emerald-700 ring-emerald-200/80',
    },
    {
      key: 'rejected-leave',
      tab: 'leave' as HrTabId,
      label: 'Rejected Requests',
      value: rejectedLeaveCount,
      detail: 'Declined applications with remarks',
      icon: CalendarX2,
      accent: 'bg-rose-50 text-rose-700 ring-rose-200/80',
    },
  ];

  const ticketMetrics = [
    {
      key: 'total-tickets',
      tab: 'tickets' as HrTabId,
      label: 'Total HR Tickets',
      value: totalTicketCount,
      detail: 'All employee-raised HR issues',
      icon: LifeBuoy,
      accent: 'bg-indigo-50 text-indigo-700 ring-indigo-200/80',
    },
    {
      key: 'open-tickets',
      tab: 'tickets' as HrTabId,
      label: 'Open Tickets',
      value: openTicketCount,
      detail: 'Awaiting initial HR triage',
      icon: CircleDot,
      accent: 'bg-blue-50 text-blue-700 ring-blue-200/80',
    },
    {
      key: 'in-progress-tickets',
      tab: 'tickets' as HrTabId,
      label: 'In-Progress Tickets',
      value: inProgressTicketCount,
      detail: 'Actively handled by HR personnel',
      icon: Clock,
      accent: 'bg-amber-50 text-amber-700 ring-amber-200/80',
    },
    {
      key: 'resolved-tickets',
      tab: 'tickets' as HrTabId,
      label: 'Resolved Tickets',
      value: resolvedTicketCount,
      detail: 'Resolution published to employee',
      icon: CheckCircle2,
      accent: 'bg-emerald-50 text-emerald-700 ring-emerald-200/80',
    },
  ];

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {leaveMetrics.map((metric) => {
          const Icon = metric.icon;
          return (
            <button
              key={metric.key}
              type="button"
              onClick={() => onNavigateTab(metric.tab)}
              className="rounded-xl text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
            >
              <Card className="h-full transition-all duration-150 hover:border-indigo-300 hover:shadow-elevated">
                <CardContent className="p-5">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                        {metric.label}
                      </p>
                      <p className="mt-2 font-display text-3xl font-bold text-slate-900 tabular-nums">
                        {isLoadingLeave ? '—' : metric.value}
                      </p>
                    </div>
                    <div
                      className={cn(
                        'flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ring-1',
                        metric.accent
                      )}
                    >
                      <Icon className="h-5 w-5" />
                    </div>
                  </div>
                  <p className="mt-2 text-xs text-slate-500">{metric.detail}</p>
                </CardContent>
              </Card>
            </button>
          );
        })}
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {ticketMetrics.map((metric) => {
          const Icon = metric.icon;
          return (
            <button
              key={metric.key}
              type="button"
              onClick={() => onNavigateTab(metric.tab)}
              className="rounded-xl text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
            >
              <Card className="h-full transition-all duration-150 hover:border-indigo-300 hover:shadow-elevated">
                <CardContent className="p-5">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                        {metric.label}
                      </p>
                      <p className="mt-2 font-display text-3xl font-bold text-slate-900 tabular-nums">
                        {isLoadingTickets ? '—' : metric.value}
                      </p>
                    </div>
                    <div
                      className={cn(
                        'flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ring-1',
                        metric.accent
                      )}
                    >
                      <Icon className="h-5 w-5" />
                    </div>
                  </div>
                  <p className="mt-2 text-xs text-slate-500">{metric.detail}</p>
                </CardContent>
              </Card>
            </button>
          );
        })}
      </div>
    </div>
  );
}
