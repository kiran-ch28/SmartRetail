import type { ReactNode } from 'react';

export type BadgeTone = 'positive' | 'attention' | 'danger' | 'neutral' | 'brand';

const TONE_CLASSES: Record<BadgeTone, string> = {
  positive: 'bg-positive-soft text-positive',
  attention: 'bg-warning-soft text-warning',
  danger: 'bg-danger-soft text-danger',
  neutral: 'bg-surface-3 text-ink-2',
  brand: 'bg-brand-soft text-brand',
};

interface BadgeProps {
  tone?: BadgeTone;
  children: ReactNode;
  dot?: boolean;
  className?: string;
  title?: string;
}

export function Badge({ tone = 'neutral', children, dot = false, className = '', title }: BadgeProps) {
  return (
    <span className={`chip ${TONE_CLASSES[tone]} ${className}`} title={title}>
      {dot && <span className="h-1.5 w-1.5 rounded-full bg-current" aria-hidden="true" />}
      {children}
    </span>
  );
}
