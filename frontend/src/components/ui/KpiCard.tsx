import type { ReactNode } from 'react';
import { Icon, type IconName } from './Icon';
import type { BadgeTone } from './Badge';

interface KpiCardProps {
  label: string;
  value: string;
  hint?: string;
  icon?: IconName;
  tone?: BadgeTone;
  footer?: ReactNode;
}

const TONE_CLASSES: Record<BadgeTone, string> = {
  positive: 'bg-positive-soft text-positive',
  attention: 'bg-warning-soft text-warning',
  danger: 'bg-danger-soft text-danger',
  neutral: 'bg-surface-3 text-ink-2',
  brand: 'bg-brand-soft text-brand',
};

export function KpiCard({ label, value, hint, icon, tone = 'brand', footer }: KpiCardProps) {
  return (
    <div className="card flex flex-col gap-3 p-4 sm:p-5">
      <div className="flex items-start justify-between gap-3">
        <p className="text-[0.7rem] font-semibold uppercase tracking-[0.07em] text-muted">
          {label}
        </p>
        {icon && (
          <span
            className={`flex h-7 w-7 items-center justify-center rounded-lg ${TONE_CLASSES[tone]}`}
            aria-hidden="true"
          >
            <Icon name={icon} size={15} />
          </span>
        )}
      </div>
      <p className="kpi-value">{value}</p>
      {(hint || footer) && (
        <div className="mt-auto space-y-1 text-xs leading-relaxed text-muted">
          {hint && <p>{hint}</p>}
          {footer}
        </div>
      )}
    </div>
  );
}
