import type { ReactNode } from 'react';

interface StatProps {
  label: string;
  value: ReactNode;
  hint?: ReactNode;
}

/** Compact label/value pair used in segment and customer detail views. */
export function Stat({ label, value, hint }: StatProps) {
  return (
    <div className="rounded-lg border border-line bg-surface-2 px-3 py-2.5">
      <dt className="text-[0.65rem] font-semibold uppercase tracking-[0.06em] text-muted">
        {label}
      </dt>
      <dd className="mt-0.5 text-sm font-semibold text-ink tabular-nums">{value}</dd>
      {hint && <dd className="mt-0.5 text-[0.7rem] text-muted">{hint}</dd>}
    </div>
  );
}

export function StatGrid({ children, columns = 2 }: { children: ReactNode; columns?: 2 | 3 }) {
  return (
    <dl className={`grid gap-2 ${columns === 3 ? 'grid-cols-2 sm:grid-cols-3' : 'grid-cols-2'}`}>
      {children}
    </dl>
  );
}
