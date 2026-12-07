import { ChartFrame } from '../components/charts/ChartFrame';
import { RfmComparisonChart } from '../components/charts/RfmComparisonChart';
import { SegmentCard } from '../components/segments/SegmentCard';
import { Badge } from '../components/ui/Badge';
import { PageHeader } from '../components/ui/PageHeader';
import { ErrorState, PageLoadingState } from '../components/ui/AsyncStates';
import { dataProvider } from '../data/provider';
import type { DatasetMeta, Segment } from '../data/types';
import { useAsync } from '../hooks/useAsync';
import {
  formatCurrency,
  formatDate,
  formatDecimal,
  formatInteger,
  formatPercent,
} from '../lib/format';

interface SegmentsData {
  segments: Segment[];
  meta: DatasetMeta;
}

export function SegmentsPage() {
  const { data, status, error, reload } = useAsync<SegmentsData>(async () => {
    const [segments, meta] = await Promise.all([
      dataProvider.getSegments(),
      dataProvider.getMeta(),
    ]);
    return { segments, meta };
  }, 'segments');

  if (status === 'loading' && !data) return <PageLoadingState label="Loading segments…" />;
  if (status === 'error') {
    return (
      <ErrorState
        title="Segments unavailable"
        message={error?.message ?? 'Segment profiles could not be loaded.'}
        onRetry={reload}
      />
    );
  }
  if (!data) return null;

  const { segments, meta } = data;
  const totalCustomers = segments.reduce((sum, segment) => sum + segment.customers, 0);

  return (
    <>
      <PageHeader
        title="Customer segments"
        description="The three segments selected in Phase 6, described from untransformed RFM values. Labels are descriptive readings of measured profiles, not validated business categories."
        meta={
          <>
            <Badge tone="brand">K-Means · k=3</Badge>
            <Badge tone="neutral">{formatInteger(totalCustomers)} customers</Badge>
            <Badge tone="neutral">Reference {formatDate(meta.dataset.referenceDate)}</Badge>
          </>
        }
      />

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {segments.map((segment) => (
          <SegmentCard key={segment.cluster} segment={segment} />
        ))}
      </div>

      <div className="mt-6">
        <h2 className="text-[0.95rem] font-semibold text-ink">Compare the three profiles</h2>
        <p className="mt-0.5 text-xs text-muted">
          Mean values in original units. Bars show cluster means; distributions and medians are in
          the table below.
        </p>
        <div className="mt-3 grid gap-4 lg:grid-cols-3">
          <ChartFrame
            title="Recency"
            description="Days since last purchase."
            ariaLabel={`Mean recency by cluster: ${segments
              .map((segment) => `cluster ${segment.cluster}, ${formatInteger(segment.recency.mean)} days`)
              .join('; ')}.`}
          >
            <RfmComparisonChart segments={segments} metric="recency" />
          </ChartFrame>
          <ChartFrame
            title="Frequency"
            description="Invoices per customer."
            ariaLabel={`Mean frequency by cluster: ${segments
              .map(
                (segment) =>
                  `cluster ${segment.cluster}, ${formatDecimal(segment.frequency.mean, 2)} invoices`,
              )
              .join('; ')}.`}
          >
            <RfmComparisonChart segments={segments} metric="frequency" />
          </ChartFrame>
          <ChartFrame
            title="Monetary"
            description="Revenue per customer."
            ariaLabel={`Mean monetary value by cluster: ${segments
              .map(
                (segment) =>
                  `cluster ${segment.cluster}, ${formatCurrency(segment.monetary.mean)}`,
              )
              .join('; ')}.`}
          >
            <RfmComparisonChart segments={segments} metric="monetary" />
          </ChartFrame>
        </div>
      </div>

      <section className="card mt-5 overflow-hidden">
        <header className="border-b border-line px-5 py-4 sm:px-6">
          <h2 className="text-[0.9rem] font-semibold text-ink">Distribution detail</h2>
          <p className="mt-0.5 text-xs text-muted">
            Mean, median and interquartile range of original RFM values per segment.
          </p>
        </header>
        <div className="overflow-x-auto">
          <table className="table-base min-w-[1120px]">
            <caption className="sr-only">
              Mean, median, 25th and 75th percentile RFM values by segment.
            </caption>
            <thead>
              <tr>
                <th scope="col">Segment</th>
                <th scope="col" className="numeric">
                  Customers
                </th>
                <th scope="col" className="numeric">
                  Recency mean
                </th>
                <th scope="col" className="numeric">
                  Recency median
                </th>
                <th scope="col" className="numeric">
                  Recency P25–P75
                </th>
                <th scope="col" className="numeric">
                  Frequency mean
                </th>
                <th scope="col" className="numeric">
                  Frequency median
                </th>
                <th scope="col" className="numeric">
                  Frequency P25–P75
                </th>
                <th scope="col" className="numeric">
                  Monetary mean
                </th>
                <th scope="col" className="numeric">
                  Monetary median
                </th>
                <th scope="col" className="numeric">
                  Monetary P25–P75
                </th>
              </tr>
            </thead>
            <tbody>
              {segments.map((segment) => (
                <tr key={segment.cluster}>
                  <td>
                    <span className="whitespace-nowrap font-medium text-ink">
                      {segment.name}
                    </span>
                    <p className="whitespace-nowrap text-[0.65rem] text-muted">
                      Cluster {segment.cluster} · {formatPercent(segment.sharePct)}
                    </p>
                  </td>
                  <td className="numeric">{formatInteger(segment.customers)}</td>
                  <td className="numeric">{formatInteger(segment.recency.mean)} d</td>
                  <td className="numeric">{formatInteger(segment.recency.median)} d</td>
                  <td className="numeric">
                    {formatInteger(segment.recency.p25)}–{formatInteger(segment.recency.p75)} d
                  </td>
                  <td className="numeric">{formatDecimal(segment.frequency.mean, 2)}</td>
                  <td className="numeric">{formatDecimal(segment.frequency.median, 2)}</td>
                  <td className="numeric">
                    {formatDecimal(segment.frequency.p25, 1)}–{formatDecimal(segment.frequency.p75, 1)}
                  </td>
                  <td className="numeric">{formatCurrency(segment.monetary.mean)}</td>
                  <td className="numeric">{formatCurrency(segment.monetary.median)}</td>
                  <td className="numeric">
                    {formatCurrency(segment.monetary.p25)}–{formatCurrency(segment.monetary.p75)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <footer className="border-t border-line bg-surface-2 px-5 py-2.5 text-[0.68rem] text-muted sm:px-6">
          Revenue is the sum of per-customer Monetary values. Median and quartiles are reported
          because segment means are sensitive to a small number of very large baskets.
        </footer>
      </section>
    </>
  );
}
