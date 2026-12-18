import { AlertCircle, CheckCircle2, Info, X } from 'lucide-react';
import { cn } from '@/lib/utils';

interface AlertBannerProps {
  variant?: 'error' | 'info' | 'warning' | 'success';
  title?: string;
  message: string;
  onDismiss?: () => void;
  className?: string;
}

export function AlertBanner({
  variant = 'error',
  title,
  message,
  onDismiss,
  className,
}: AlertBannerProps) {
  const styles = {
    error: 'border-rose-200 bg-rose-50/90 text-rose-900',
    warning: 'border-amber-200 bg-amber-50/90 text-amber-900',
    info: 'border-blue-200 bg-blue-50/90 text-blue-900',
    success: 'border-emerald-200 bg-emerald-50/90 text-emerald-900',
  }[variant];

  const Icon =
    variant === 'info'
      ? Info
      : variant === 'success'
      ? CheckCircle2
      : AlertCircle;

  return (
    <div
      role={variant === 'error' ? 'alert' : 'status'}
      className={cn(
        'flex items-start gap-2.5 rounded-lg border px-3.5 py-2.5 text-xs leading-relaxed',
        styles,
        className
      )}
    >
      <Icon className="mt-0.5 h-4 w-4 shrink-0" />
      <div className="flex-1">
        {title ? <p className="font-semibold">{title}</p> : null}
        <p>{message}</p>
      </div>
      {onDismiss ? (
        <button
          type="button"
          onClick={onDismiss}
          aria-label="Dismiss message"
          className="rounded p-0.5 opacity-70 transition-opacity hover:opacity-100"
        >
          <X className="h-3.5 w-3.5" />
        </button>
      ) : null}
    </div>
  );
}
