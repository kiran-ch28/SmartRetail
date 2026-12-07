import { Link } from 'react-router-dom';
import { ClusterDistributionChart } from '../components/charts/ClusterDistributionChart';
import { ChartFrame } from '../components/charts/ChartFrame';
import { RevenueByClusterChart } from '../components/charts/RevenueByClusterChart';
import { RfmComparisonChart } from '../components/charts/RfmComparisonChart';
import { StabilitySnapshot } from '../components/stability/StabilitySnapshot';
import { Badge } from '../components/ui/Badge';
import { KpiCard } from '../components/ui/KpiCard';
import { PageHeader } from '../components/ui/PageHeader';
import { PageLoadingState, ErrorState } from '../components/ui/AsyncStates';
import { dataProvider, isLocalDemo } from '../data/provider';
import type { DashboardSummary, Segment, StabilityBundle } from '../data/types';
import { useAsync } from '../hooks/useAsync';
import {
  formatCompactCurrency,
  formatCurrency,
  formatDate,
  formatDecimal,
  formatInteger,
  formatPercent,
  formatTimestamp,
} from '../lib/format';
import { clusterColor } from '../lib/clusters';
import { Icon } from '../components/ui/Icon';

interface OverviewData {
  summary: DashboardSummary;
  segments: Segment[];
  stability: StabilityBundle;
}

export function OverviewPage() {
  const { data, status, error, reload } = useAsync<OverviewData>(async () => {
    const [summary, segments, stability] = await Promise.all([
      dataProvider.getDashboardSummary(),
      dataProvider.getSegments(),
      dataProvider.getStability(),
    ]);
    return { summary, segments, stability };
  }, 'overview');

  if (status === 'loading' && !data) return <PageLoadingState label="Loading overview…" />;
  if (status === 'error') {
    return (
      <ErrorState
        title="Overview unavailable"
        message={error?.message ?? 'The dashboard data could not be loaded.'}
        onRetry={reload}
      />
    );
  }
  if (!data) return null;

  const { summary, segments, stability } = data;

  return (
    <>
      <PageHeader
        title="Customer portfolio overview"
        description={`Measured RFM segmentation of ${formatInteger(
          summary.customers,
        )} customers, with the stability evidence that qualifies it. Every figure below is produced by the Phase 5–7 pipeline.`}
        meta={
          <>
            <Badge tone="brand">K-Means · k=3</Badge>
            <Badge tone="neutral">Reference {formatDate(summary.referenceDate)}</Badge>
            <Badge tone={summary.stability.verdict === 'stable' ? 'positive' : 'attention'} dot>
              {summary.stability.verdictLabel}
            </Badge>
          </>
        }
      />

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          label="Total customers"
          value={formatInteger(summary.customers)}
          hint="Distinct customers with at least one retained transaction"
          icon="customers"
        />
        <KpiCard
          label="Total customer revenue"
          value={formatCurrency(summary.totalRevenue)}
          hint="Sum of per-customer Monetary values"
          icon="segments"
          tone="positive"
        />
        <KpiCard
          label="Average revenue / customer"
          value={formatCurrency(summary.averageRevenue)}
          hint={`Median ${formatCurrency(summary.medianRevenue)}`}
          icon="overview"
          tone="neutral"
        />
        <KpiCard
          label="Median revenue / customer"
          value={formatCurrency(summary.medianRevenue)}
          hint="Robust to the high-value tail"
          icon="overview"
          tone="neutral"
        />
        <KpiCard
          label="Segments"
          value={formatInteger(summary.segments)}
          hint="k=3 selected from 14 candidate configurations"
          icon="segments"
          tone="brand"
        />
        <KpiCard
          label="Selected algorithm"
          value={summary.algorithm}
          hint="k-means++ · n_init 10 · seed 42"
          icon="sparkle"
          tone="brand"
        />
        <KpiCard
          label="Stability status"
          value={summary.stability.verdictLabel}
          hint={`${formatInteger(summary.stability.recorded)} / ${formatInteger(
            summary.stability.expected,
          )} repetitions completed`}
          icon="stability"
          tone={summary.stability.verdict === 'stable' ? 'positive' : 'attention'}
        />
        <KpiCard
          label="Pooled mean ARI"
          value={formatDecimal(summary.stability.pooledMeanAri, 4)}
          hint={`Worst p05 ${formatDecimal(summary.stability.worstP05Ari, 4)}`}
          icon="check"
          tone="positive"
        />
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-2">
        <ChartFrame
          title="Customer distribution by segment"
          description="Share of the 4,338-customer base in each reference cluster."
          ariaLabel={`Donut chart of customer counts by cluster: ${segments
            .map(
              (segment) =>
                `${segment.name}, ${formatInteger(segment.customers)} customers, ${formatPercent(
                  segment.sharePct,
                )}`,
            )
            .join('; ')}.`}
          footnote="Segment names are descriptive interpretations of measured RFM profiles, not validated business categories."
        >
          <ClusterDistributionChart
            clusters={summary.clusterSizes}
            totalCustomers={summary.customers}
          />
        </ChartFrame>

        <ChartFrame
          title="Revenue contribution by segment"
          description="Total customer revenue attributed to each segment."
          ariaLabel={`Bar chart of revenue by cluster: ${summary.clusterSizes
            .map(
              (cluster) =>
                `cluster ${cluster.cluster} ${formatCurrency(cluster.revenue)}, ${formatPercent(
                  cluster.revenueSharePct,
                )} of revenue`,
            )
            .join('; ')}.`}
          footnote={`Total customer revenue ${formatCurrency(
            summary.totalRevenue,
          )}. A small number of very large baskets can dominate a segment total.`}
        >
          <RevenueByClusterChart clusters={summary.clusterSizes} />
        </ChartFrame>
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-3">
        <ChartFrame
          title="Recency comparison"
          description="Mean days since last purchase."
          ariaLabel={`Bar chart of mean recency by cluster: ${segments
            .map((segment) => `cluster ${segment.cluster}, ${formatInteger(segment.recency.mean)} days`)
            .join('; ')}.`}
        >
          <RfmComparisonChart segments={segments} metric="recency" />
        </ChartFrame>
        <ChartFrame
          title="Frequency comparison"
          description="Mean invoices per customer."
          ariaLabel={`Bar chart of mean frequency by cluster: ${segments
            .map(
              (segment) =>
                `cluster ${segment.cluster}, ${formatDecimal(segment.frequency.mean, 2)} invoices`,
            )
            .join('; ')}.`}
        >
          <RfmComparisonChart segments={segments} metric="frequency" />
        </ChartFrame>
        <ChartFrame
          title="Monetary comparison"
          description="Mean revenue per customer."
          ariaLabel={`Bar chart of mean monetary value by cluster: ${segments
            .map((segment) => `cluster ${segment.cluster}, ${formatCurrency(segment.monetary.mean)}`)
            .join('; ')}.`}
        >
          <RfmComparisonChart segments={segments} metric="monetary" />
        </ChartFrame>
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-[1.55fr_1fr]">
        <StabilitySnapshot rows={stability.summary} headline={summary.stability} />

        <section className="card overflow-hidden">
          <header className="border-b border-line px-5 py-4">
            <h2 className="text-[0.9rem] font-semibold text-ink">What this overview does not say</h2>
          </header>
          <ul className="space-y-2.5 p-5 text-xs leading-relaxed text-ink-2">
            <li className="flex gap-2">
              <Icon name="check" size={13} className="mt-0.5 shrink-0 text-positive" />
              Stability means the partition reproduces across seeds, bootstrap samples and
              subsamples. It does not mean the segments predict revenue or churn.
            </li>
            <li className="flex gap-2">
              <Icon name="check" size={13} className="mt-0.5 shrink-0 text-positive" />
              Segment labels describe measured RFM profiles. They are heuristics, not validated
              market segments.
            </li>
            <li className="flex gap-2">
              <Icon name="check" size={13} className="mt-0.5 shrink-0 text-positive" />
              No campaign, treatment or outcome was tested, so no revenue lift is claimed.
            </li>
          </ul>
        </section>
      </div>

      <section className="card mt-5 overflow-hidden">
        <header className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-5 py-4 sm:px-6">
          <div>
            <h2 className="text-[0.9rem] font-semibold text-ink">Segment summary</h2>
            <p className="mt-0.5 text-xs text-muted">
              Measured means and revenue shares; open a segment for distributions and stability.
            </p>
          </div>
          <Link to="/segments" className="btn btn-ghost">
            All segments
            <Icon name="arrow-right" size={14} />
          </Link>
        </header>
        <div className="overflow-x-auto">
          <table className="table-base">
            <caption className="sr-only">
              Segment sizes, revenue shares and mean RFM values.
            </caption>
            <thead>
              <tr>
                <th scope="col">Segment</th>
                <th scope="col" className="numeric">
                  Customers
                </th>
                <th scope="col" className="numeric">
                  Share
                </th>
                <th scope="col" className="numeric">
                  Revenue
                </th>
                <th scope="col" className="numeric">
                  Revenue share
                </th>
                <th scope="col" className="numeric">
                  Recency
                </th>
                <th scope="col" className="numeric">
                  Frequency
                </th>
                <th scope="col" className="numeric">
                  Monetary
                </th>
              </tr>
            </thead>
            <tbody>
              {segments.map((segment) => (
                <tr key={segment.cluster}>
                  <td>
                    <Link
                      to={`/segments/${segment.cluster}`}
                      className="inline-flex items-center gap-2 font-medium text-ink hover:text-brand"
                    >
                      <span
                        className="h-2.5 w-2.5 rounded-sm"
                        style={{ backgroundColor: clusterColor(segment.cluster) }}
                        aria-hidden="true"
                      />
                      {segment.name}
                    </Link>
                    <p className="mt-0.5 text-[0.65rem] text-muted">Cluster {segment.cluster}</p>
                  </td>
                  <td className="numeric">{formatInteger(segment.customers)}</td>
                  <td className="numeric">{formatPercent(segment.sharePct)}</td>
                  <td className="numeric">
                    {formatCompactCurrency(segment.revenue)}
                    <span className="sr-only"> {formatCurrency(segment.revenue)}</span>
                  </td>
                  <td className="numeric">{formatPercent(segment.revenueSharePct)}</td>
                  <td className="numeric">{formatInteger(segment.recency.mean)} d</td>
                  <td className="numeric">{formatDecimal(segment.frequency.mean, 2)}</td>
                  <td className="numeric">{formatCurrency(segment.monetary.mean)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <footer className="border-t border-line bg-surface-2 px-5 py-2.5 text-[0.68rem] text-muted sm:px-6">
          {isLocalDemo
            ? 'Local demo data generated from Phase 5–7 outputs'
            : 'Served by the Phase 8 API from Phase 5–7 outputs'}{' '}
          · stability run{' '}
          {formatTimestamp(stability.report.generatedAt)} · protocol{' '}
          <code className="font-mono">{stability.report.protocolFingerprint.slice(0, 12)}</code>
        </footer>
      </section>
    </>
  );
}
