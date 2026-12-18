import { ShieldCheck } from 'lucide-react';
import { cn } from '@/lib/utils';

interface BrandMarkProps {
  inverted?: boolean;
  compact?: boolean;
  className?: string;
}

export function BrandMark({
  inverted = false,
  compact = false,
  className,
}: BrandMarkProps) {
  return (
    <div className={cn('flex items-center gap-3', className)}>
      <div
        className={cn(
          'flex h-9 w-9 shrink-0 items-center justify-center rounded-xl shadow-sm',
          inverted
            ? 'bg-white/15 text-blue-200 ring-1 ring-white/20'
            : 'bg-gradient-to-br from-navy-900 via-indigo-800 to-indigo-600 text-white'
        )}
      >
        <ShieldCheck className="h-5 w-5" />
      </div>
      {!compact ? (
        <div className="min-w-0">
          <p
            className={cn(
              'truncate font-display text-sm font-bold tracking-tight',
              inverted ? 'text-white' : 'text-slate-900'
            )}
          >
            Employee Support AI
          </p>
          <p
            className={cn(
              'truncate text-[11px] font-medium',
              inverted ? 'text-blue-200/80' : 'text-slate-500'
            )}
          >
            Enterprise Self-Service
          </p>
        </div>
      ) : null}
    </div>
  );
}
