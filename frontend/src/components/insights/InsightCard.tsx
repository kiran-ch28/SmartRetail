import type { Insight } from '../../data/types';
import { Badge } from '../ui/Badge';
import { Icon } from '../ui/Icon';

const CATEGORY_LABELS: Record<Insight['category'], string> = {
  revenue: 'Revenue',
  retention: 'Retention',
  frequency: 'Frequency',
  stability: 'Stability',
  caveat: 'Caveat',
};

const SEVERITY_TONE: Record<Insight['severity'], 'positive' | 'attention' | 'neutral'> = {
  positive: 'positive',
  attention: 'attention',
  info: 'neutral',
};

export function InsightCard({ insight }: { insight: Insight }) {
  return (
    <article className="card flex flex-col overflow-hidden">
      <header className="flex flex-wrap items-start justify-between gap-2 border-b border-line px-5 py-4">
        <div className="flex items-start gap-2.5">
          <span
            className={`mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg ${
              insight.severity === 'positive'
                ? 'bg-positive-soft text-positive'
                : insight.severity === 'attention'
                  ? 'bg-warning-soft text-warning'
                  : 'bg-brand-soft text-brand'
            }`}
            aria-hidden="true"
          >
            <Icon
              name={insight.severity === 'attention' ? 'alert' : 'insights'}
              size={14}
            />
          </span>
          <div>
            <div className="flex flex-wrap items-center gap-1.5">
              <Badge tone={SEVERITY_TONE[insight.severity]}>
                {CATEGORY_LABELS[insight.category]}
              </Badge>
              <Badge tone="neutral">{insight.severity}</Badge>
            </div>
            <h2 className="mt-1 text-[0.95rem] font-semibold leading-snug text-ink">
              {insight.title}
            </h2>
          </div>
        </div>
      </header>

      <div className="flex flex-1 flex-col gap-3 p-5">
        <div>
          <p className="mb-1 flex items-center gap-1.5 text-[0.62rem] font-semibold uppercase tracking-[0.08em] text-positive">
            <Icon name="check" size={11} />
            Measured
          </p>
          <p className="rounded-md border border-line bg-surface-2 p-3 text-xs leading-relaxed text-ink-2">
            {insight.statement}
          </p>
        </div>

        <div>
          <p className="mb-1 text-[0.62rem] font-semibold uppercase tracking-[0.08em] text-muted">
            Interpretation
          </p>
          <p className="text-xs leading-relaxed text-ink-2">{insight.interpretation}</p>
        </div>

        {insight.suggestedAction && (
          <div className="rounded-md border border-dashed border-line-strong bg-surface-2 p-3">
            <p className="text-[0.62rem] font-semibold uppercase tracking-[0.08em] text-warning">
              Suggested action · not tested
            </p>
            <p className="mt-1 text-xs leading-relaxed text-ink-2">{insight.suggestedAction}</p>
          </div>
        )}
      </div>

      <footer className="border-t border-line bg-surface-2 px-5 py-3">
        <p className="text-[0.62rem] font-semibold uppercase tracking-[0.08em] text-muted">
          Evidence
        </p>
        <ul className="mt-1.5 space-y-1.5">
          {insight.evidence.map((evidence) => (
            <li key={`${insight.id}-${evidence.source}`} className="text-[0.68rem] text-muted">
              <span className="block text-ink-2">{evidence.label}</span>
              <code className="block break-words font-mono text-[0.63rem] text-muted">
                {evidence.source}
              </code>
            </li>
          ))}
        </ul>
      </footer>
    </article>
  );
}
