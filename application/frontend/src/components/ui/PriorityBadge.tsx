import { Flag } from 'lucide-react';
import { Badge } from './Badge';
import type { TicketPriority } from '@/types';

const PRIORITY_VARIANT: Record<TicketPriority, 'neutral' | 'warning' | 'danger'> = {
  Low: 'neutral',
  Medium: 'warning',
  High: 'danger',
};

export function PriorityBadge({ priority }: { priority: TicketPriority }) {
  return (
    <Badge variant={PRIORITY_VARIANT[priority]} className="text-[10px]">
      <Flag className="h-2.5 w-2.5" />
      <span>{priority}</span>
    </Badge>
  );
}
