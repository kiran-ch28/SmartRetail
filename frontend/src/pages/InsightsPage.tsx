import { useState } from 'react';
import { InsightCard } from '../components/insights/InsightCard';
import { Badge } from '../components/ui/Badge';
import { ErrorState, PageLoadingState } from '../components/ui/AsyncStates';
import { PageHeader } from '../components/ui/PageHeader';
import { dataProvider, isLocalDemo } from '../data/provider';
import type { DatasetMeta, Insight } from '../data/types';
import { useAsync } from '../hooks/useAsync';
import { formatTimestamp } from '../lib/format';

type CategoryFilter = 'all' | Insight['category'];

const CATEGORY_OPTIONS: Array<{ value: CategoryFilter; label: string }> = [
  { value: 'all', label: 'All insights' },
  { value: 'revenue', label: 'Revenue' },
  { value: 'retention', label: 'Retention' },
  { value: 'frequency', label: 'Frequency' },
  { value: 'stability', label: 'Stability' },
  { value: 'caveat', label: 'Caveats' },
];

interface InsightsData {
  insights: Insight[];
  meta: DatasetMeta;
}

export function InsightsPage() {
  const [filter, setFilter] = useState<CategoryFilter>('all');
  const { data, status, error, reload } = useAsync<InsightsData>(async () => {
    const [insights, meta] = await Promise.all([
      dataProvider.getInsights(),
      dataProvider.getMeta(),
    ]);
    return { insights, meta };
  }, 'insights');

  if (status === 'loading' && !data) return <PageLoadingState label="Loading insights…" />;
  if (status === 'error') {
    return (
      <ErrorState
        title="Insights unavailable"
        message={error?.message ?? 'Insights could not be loaded.'}
        onRetry={reload}
      />
    );
  }
  if (!data) return null;

  const visible =
    filter === 'all' ? data.insights : data.insights.filter((insight) => insight.category === filter);

  return (
    <>
      <PageHeader
        title="Business insights"
        description="Readings of the measured segment profiles and stability evidence. Every statement marked “Measured” comes from a recorded pipeline output; interpretations and suggested actions are labelled separately."
        meta={
          <>
            <Badge tone="positive">Measured values cited</Badge>
            <Badge tone="attention">Actions untested</Badge>
            <Badge tone="neutral">
              {isLocalDemo ? 'Fixtures generated' : 'API payload from'}{' '}
              {formatTimestamp(data.meta.generatedAt)}
            </Badge>
          </>
        }
      />

      <div className="mb-4 flex flex-wrap gap-1.5" role="group" aria-label="Filter insights by category">
        {CATEGORY_OPTIONS.map((option) => {
          const active = filter === option.value;
          const count =
            option.value === 'all'
              ? data.insights.length
              : data.insights.filter((insight) => insight.category === option.value).length;
          return (
            <button
              key={option.value}
              type="button"
              aria-pressed={active}
              onClick={() => setFilter(option.value)}
              className={`chip border transition-colors ${
                active
                  ? 'border-brand/30 bg-brand-soft text-brand'
                  : 'border-line bg-surface text-muted hover:text-ink'
              }`}
            >
              {option.label}
              <span className="tabular-nums opacity-70">{count}</span>
            </button>
          );
        })}
      </div>

      {visible.length === 0 ? (
        <div className="card p-8 text-center text-sm text-muted">
          No insights are recorded in this category.
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {visible.map((insight) => (
            <InsightCard key={insight.id} insight={insight} />
          ))}
        </div>
      )}

      <section className="card mt-5 p-4 text-[0.7rem] leading-relaxed text-muted">
        <p className="font-medium text-ink-2">How to read this page</p>
        <p className="mt-1">
          “Measured” statements contain only values produced by the Phase 5–7 pipeline and name the
          files they come from. “Interpretation” is an analyst’s reading of those values.
          “Suggested action” is a hypothesis about what a retailer might do; it has not been tested
          in this project, and no uplift, response rate or causal effect is claimed.
        </p>
      </section>
    </>
  );
}
