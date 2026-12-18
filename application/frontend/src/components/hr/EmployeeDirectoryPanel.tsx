import { useState } from 'react';
import { Loader2, MapPin, RefreshCw, Search, Users } from 'lucide-react';
import { AlertBanner } from '@/components/ui/AlertBanner';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { Input } from '@/components/ui/Input';
import { cn, formatShortDate, getInitials } from '@/lib/utils';
import type { EmployeeRecord } from '@/types';

interface EmployeeDirectoryPanelProps {
  employees: EmployeeRecord[];
  isLoading?: boolean;
  errorMessage?: string | null;
  onRetry?: () => void;
}

export function EmployeeDirectoryPanel({
  employees,
  isLoading = false,
  errorMessage = null,
  onRetry,
}: EmployeeDirectoryPanelProps) {
  const [searchQuery, setSearchQuery] = useState('');

  const filtered = employees.filter((emp) => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return true;
    return (
      emp.name.toLowerCase().includes(q) ||
      emp.email.toLowerCase().includes(q) ||
      emp.department.toLowerCase().includes(q) ||
      emp.employeeCode.toLowerCase().includes(q)
    );
  });

  return (
    <Card>
      <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <CardTitle>Employee Information Directory</CardTitle>
          <CardDescription>
            Reference directory showing employee profiles, departments, and available leave balances.
          </CardDescription>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative w-full sm:w-64">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
            <Input
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search name, ID, or department..."
              aria-label="Search employee directory"
              className="h-9 pl-8 text-xs"
            />
          </div>
          {onRetry ? (
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={onRetry}
              disabled={isLoading}
              aria-label="Refresh employee directory"
              className="h-9 bg-white text-xs"
            >
              <RefreshCw
                className={cn('h-3.5 w-3.5', isLoading && 'animate-spin')}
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
            title="Unable to load employee directory"
            message={errorMessage}
          />
        ) : null}

        {isLoading && employees.length === 0 ? (
          <div className="flex items-center justify-center gap-2 py-10 text-xs text-slate-500">
            <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
            <span>Loading employee directory...</span>
          </div>
        ) : errorMessage && employees.length === 0 ? (
          <EmptyState
            icon={<Users className="h-5 w-5" />}
            title="Employee directory unavailable"
            description="Could not retrieve employee records from the HR service."
            action={
              onRetry ? (
                <Button type="button" size="sm" variant="outline" onClick={onRetry}>
                  <RefreshCw className="h-3.5 w-3.5" />
                  <span>Retry</span>
                </Button>
              ) : undefined
            }
          />
        ) : filtered.length === 0 ? (
          <EmptyState
            icon={<Users className="h-5 w-5" />}
            title="No employees found"
            description={
              employees.length === 0
                ? 'No employee records were returned by the HR service.'
                : 'Try searching with a different name, employee code, or department.'
            }
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[740px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                  <th className="pb-3 pr-4">Employee</th>
                  <th className="pb-3 pr-4">Department &amp; Role</th>
                  <th className="pb-3 pr-4">Location &amp; Joined</th>
                  <th className="pb-3 pr-4">Leave Balance (Rem.)</th>
                  <th className="pb-3 text-right">Active Requests</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filtered.map((emp) => (
                  <tr key={emp.id} className="hover:bg-slate-50/60">
                    <td className="py-3.5 pr-4">
                      <div className="flex items-center gap-3">
                        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-indigo-50 text-[11px] font-bold text-indigo-700 ring-1 ring-indigo-200">
                          {getInitials(emp.name)}
                        </div>
                        <div>
                          <p className="font-semibold text-slate-900">{emp.name}</p>
                          <p className="text-[11px] text-slate-500">
                            {emp.employeeCode} · {emp.email}
                          </p>
                        </div>
                      </div>
                    </td>
                    <td className="py-3.5 pr-4">
                      <p className="font-medium text-slate-900">{emp.title}</p>
                      <p className="text-[11px] text-slate-500">{emp.department}</p>
                    </td>
                    <td className="py-3.5 pr-4 text-slate-600">
                      <p className="flex items-center gap-1">
                        <MapPin className="h-3 w-3 text-slate-400" />
                        <span>{emp.location}</span>
                      </p>
                      <p className="mt-0.5 text-[11px] text-slate-400">
                        Joined {formatShortDate(emp.joinedDate)}
                      </p>
                    </td>
                    <td className="py-3.5 pr-4">
                      <div className="flex flex-wrap gap-1.5 tabular-nums">
                        <Badge variant="info" className="text-[10px]">
                          Annual: {emp.leaveBalance.annualRemaining}d
                        </Badge>
                        <Badge variant="neutral" className="text-[10px]">
                          Sick: {emp.leaveBalance.sickRemaining}d
                        </Badge>
                        <Badge variant="neutral" className="text-[10px]">
                          Casual: {emp.leaveBalance.casualRemaining}d
                        </Badge>
                      </div>
                    </td>
                    <td className="py-3.5 text-right font-semibold text-slate-900 tabular-nums">
                      {emp.activeRequestsCount}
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
