import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function getInitials(name: string): string {
  return name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? '')
    .join('');
}

export function formatShortDate(isoDate: string): string {
  const parsed = new Date(isoDate);
  if (Number.isNaN(parsed.getTime())) {
    return isoDate;
  }
  return new Intl.DateTimeFormat('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  }).format(parsed);
}

const HAS_TIMEZONE_SUFFIX_RE = /(Z|[+-]\d{2}:?\d{2})$/i;

export function parseUtcDate(isoDate: string): Date {
  const trimmed = isoDate.trim();
  if (!trimmed) {
    return new Date(Number.NaN);
  }
  const normalized =
    trimmed.includes('T') && !HAS_TIMEZONE_SUFFIX_RE.test(trimmed)
      ? `${trimmed}Z`
      : trimmed;
  return new Date(normalized);
}

export function formatTime(isoDate: string): string {
  const parsed = parseUtcDate(isoDate);
  if (Number.isNaN(parsed.getTime())) {
    return '';
  }
  return new Intl.DateTimeFormat('en-US', {
    hour: 'numeric',
    minute: '2-digit',
  }).format(parsed);
}
