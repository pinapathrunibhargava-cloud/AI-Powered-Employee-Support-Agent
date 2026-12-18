import {
  AlertCircle,
  CheckCircle2,
  Clock,
  Loader2,
  XCircle,
  CircleDot,
} from 'lucide-react';
import { Badge } from './Badge';
import type {
  DocumentStatus,
  IndexingStatus,
  LeaveStatus,
  TicketStatus,
} from '@/types';

type AnyStatus =
  | LeaveStatus
  | TicketStatus
  | DocumentStatus
  | IndexingStatus
  | 'Processing Failed';

const STATUS_CONFIG: Record<
  AnyStatus,
  { variant: 'warning' | 'success' | 'danger' | 'info' | 'neutral'; icon: React.ReactNode }
> = {
  Pending: { variant: 'warning', icon: <Clock className="h-3 w-3" /> },
  Approved: { variant: 'success', icon: <CheckCircle2 className="h-3 w-3" /> },
  Rejected: { variant: 'danger', icon: <XCircle className="h-3 w-3" /> },
  Open: { variant: 'info', icon: <CircleDot className="h-3 w-3" /> },
  'In Progress': { variant: 'warning', icon: <Clock className="h-3 w-3" /> },
  Resolved: { variant: 'success', icon: <CheckCircle2 className="h-3 w-3" /> },
  Closed: { variant: 'neutral', icon: <CheckCircle2 className="h-3 w-3" /> },
  Indexed: { variant: 'success', icon: <CheckCircle2 className="h-3 w-3" /> },
  'Not Indexed': { variant: 'neutral', icon: <Clock className="h-3 w-3" /> },
  Indexing: { variant: 'info', icon: <Loader2 className="h-3 w-3 animate-spin" /> },
  'Indexing Failed': { variant: 'danger', icon: <AlertCircle className="h-3 w-3" /> },
  'Processing Failed': { variant: 'danger', icon: <AlertCircle className="h-3 w-3" /> },
  Uploaded: { variant: 'info', icon: <Clock className="h-3 w-3" /> },
  Processing: { variant: 'info', icon: <Loader2 className="h-3 w-3 animate-spin" /> },
  Processed: { variant: 'success', icon: <CheckCircle2 className="h-3 w-3" /> },
  Failed: { variant: 'danger', icon: <AlertCircle className="h-3 w-3" /> },
};

export function StatusBadge({ status }: { status: AnyStatus }) {
  const cfg = STATUS_CONFIG[status] ?? { variant: 'neutral' as const, icon: null };
  return (
    <Badge variant={cfg.variant}>
      {cfg.icon}
      <span>{status}</span>
    </Badge>
  );
}
