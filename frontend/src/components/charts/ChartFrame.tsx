import type { ReactNode } from 'react';

interface ChartFrameProps {
  title: string;
  description?: ReactNode;
  actions?: ReactNode;
  children: ReactNode;
  footnote?: ReactNode;
  /** Text alternative summarising the chart for screen-reader users. */
  ariaLabel: string;
  className?: string;
}

export function ChartFrame({
  title,
  description,
  actions,
  children,
  footnote,
  ariaLabel,
  className = '',
}: ChartFrameProps) {
  return (
    <section className={`card overflow-hidden ${className}`}>
      <header className="flex flex-wrap items-start justify-between gap-2 px-5 pt-4 sm:px-6">
        <div className="min-w-0">
          <h2 className="text-[0.9rem] font-semibold text-ink">{title}</h2>
          {description && (
            <p className="mt-0.5 max-w-xl text-xs leading-relaxed text-muted">{description}</p>
          )}
        </div>
        {actions && <div className="flex shrink-0 items-center gap-2">{actions}</div>}
      </header>
      <div role="img" aria-label={ariaLabel} className="px-3 pb-3 pt-3 sm:px-4">
        {children}
      </div>
      {footnote && (
        <p className="border-t border-line px-5 py-2.5 text-[0.68rem] leading-relaxed text-muted sm:px-6">
          {footnote}
        </p>
      )}
    </section>
  );
}
