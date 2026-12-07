import { Link, useParams } from 'react-router-dom';
import { ChartFrame } from '../components/charts/ChartFrame';
import { RfmComparisonChart } from '../components/charts/RfmComparisonChart';
import { Badge } from '../components/ui/Badge';
import { EmptyState, ErrorState, PageLoadingState } from '../components/ui/AsyncStates';
import { Icon } from '../components/ui/Icon';
import { PageHeader } from '../components/ui/PageHeader';
import { dataProvider } from '../data/provider';
import type { Segment, StabilityBundle } from '../data/types';
import { useAsync } from '../hooks/useAsync';
import { clusterColor } from '../lib/clusters';
import {
  formatCurrency,
  formatDecimal,
  formatInteger,
  formatPercent,
} from '../lib/format';

interface DetailData {
  segment: Segment | null;
  segments: Segment[];
  stability: StabilityBundle;
}

export function SegmentDetailPage() {
  const { cluster } = useParams();
  const clusterId = Number(cluster);
  const valid = cluster === '0' || cluster === '1' || cluster === '2';

  const { data, status, error, reload } = useAsync<DetailData>(async () => {
    const [segment, segments, stability] = await Promise.all([
      valid ? dataProvider.getSegment(clusterId) : Promise.resolve(null),
      dataProvider.getSegments(),
      dataProvider.getStability(),
    ]);
    return { segment, segments, stability };
  }, `segment:${cluster ?? 'none'}`);

  if (status === 'loading' && !data) return <PageLoadingState label="Loading segment…" />;
  if (status === 'error') {
    return (
      <ErrorState
        title="Segment unavailable"
        message={error?.message ?? 'The segment profile could not be loaded.'}
        onRetry={reload}
      />
    );
  }
  if (!data) return null;

  const { segment, segments, stability } = data;

  if (!valid || !segment) {
    return (
      <>
        <PageHeader
          title="Segment not found"
          description="The requested cluster does not exist in this build. The selected model has three segments (0, 1 and 2)."
        />
        <div className="card">
          <EmptyState
            title="Unknown segment"
            description="Return to the segment list to choose one of the three measured clusters."
            action={
              <Link to="/segments" className="btn btn-primary">
                Back to segments
              </Link>
            }
          />
        </div>
      </>
    );
  }

  const clusterBands = stability.bands.map((band) => {
    const composition = stability.bandComposition.find((entry) => entry.band === band.name);
    const count = composition?.counts[segment.cluster] ?? 0;
    return { ...band, count };
  });

  const clusterStability = stability.clusterStability
    .filter((row) => row.cluster === segment.cluster)
    .map((row) => ({
      ...row,
      label:
        stability.summary.find((entry) => entry.experimentType === row.experimentType)?.label ??
        row.experimentType,
    }));

  return (
    <>
      <Link
        to="/segments"
        className="mb-3 inline-flex items-center gap-1 text-xs font-medium text-muted transition-colors hover:text-ink"
      >
        <Icon name="chevron-left" size={14} />
        All segments
      </Link>

      <PageHeader
        title={segment.name}
        description={segment.description}
        meta={
          <>
            <Badge tone="brand">Cluster {segment.cluster}</Badge>
            <Badge tone="neutral">{formatInteger(segment.customers)} customers</Badge>
            <Badge tone="neutral">{formatPercent(segment.sharePct)} of base</Badge>
          </>
        }
        actions={
          <Link to={`/customers?cluster=${segment.cluster}`} className="btn btn-primary">
            <Icon name="customers" size={15} />
            View customers
          </Link>
        }
      />

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <div className="card p-4">
          <p className="text-[0.65rem] font-semibold uppercase tracking-[0.07em] text-muted">
            Customers
          </p>
          <p className="kpi-value mt-2">{formatInteger(segment.customers)}</p>
          <p className="mt-1 text-xs text-muted">{formatPercent(segment.sharePct)} of the base</p>
        </div>
        <div className="card p-4">
          <p className="text-[0.65rem] font-semibold uppercase tracking-[0.07em] text-muted">
            Customer revenue
          </p>
          <p className="kpi-value mt-2">{formatCurrency(segment.revenue)}</p>
          <p className="mt-1 text-xs text-muted">
            {formatPercent(segment.revenueSharePct)} of total revenue
          </p>
        </div>
        <div className="card p-4">
          <p className="text-[0.65rem] font-semibold uppercase tracking-[0.07em] text-muted">
            Mean monetary
          </p>
          <p className="kpi-value mt-2">{formatCurrency(segment.monetary.mean)}</p>
          <p className="mt-1 text-xs text-muted">
            Median {formatCurrency(segment.monetary.median)}
          </p>
        </div>
        <div className="card p-4">
          <p className="text-[0.65rem] font-semibold uppercase tracking-[0.07em] text-muted">
            Mean per-cluster Jaccard
          </p>
          <p className="kpi-value mt-2">{formatDecimal(segment.stability.meanJaccard, 4)}</p>
          <p className="mt-1 text-xs text-muted">
            Minimum {formatDecimal(segment.stability.minJaccard, 4)} across resamples
          </p>
        </div>
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-[1.15fr_1fr]">
        <section className="card overflow-hidden">
          <header className="border-b border-line px-5 py-4">
            <h2 className="text-[0.9rem] font-semibold text-ink">Measured profile</h2>
            <p className="mt-0.5 text-xs text-muted">
              Original units; mean, median and interquartile range.
            </p>
          </header>
          <div className="overflow-x-auto">
            <table className="table-base">
              <thead>
                <tr>
                  <th scope="col">Dimension</th>
                  <th scope="col" className="numeric">
                    Mean
                  </th>
                  <th scope="col" className="numeric">
                    Median
                  </th>
                  <th scope="col" className="numeric">
                    P25
                  </th>
                  <th scope="col" className="numeric">
                    P75
                  </th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td className="font-medium text-ink">Recency (days)</td>
                  <td className="numeric">{formatInteger(segment.recency.mean)}</td>
                  <td className="numeric">{formatInteger(segment.recency.median)}</td>
                  <td className="numeric">{formatInteger(segment.recency.p25)}</td>
                  <td className="numeric">{formatInteger(segment.recency.p75)}</td>
                </tr>
                <tr>
                  <td className="font-medium text-ink">Frequency (invoices)</td>
                  <td className="numeric">{formatDecimal(segment.frequency.mean, 2)}</td>
                  <td className="numeric">{formatDecimal(segment.frequency.median, 2)}</td>
                  <td className="numeric">{formatDecimal(segment.frequency.p25, 2)}</td>
                  <td className="numeric">{formatDecimal(segment.frequency.p75, 2)}</td>
                </tr>
                <tr>
                  <td className="font-medium text-ink">Monetary (£)</td>
                  <td className="numeric">{formatCurrency(segment.monetary.mean, true)}</td>
                  <td className="numeric">{formatCurrency(segment.monetary.median, true)}</td>
                  <td className="numeric">{formatCurrency(segment.monetary.p25, true)}</td>
                  <td className="numeric">{formatCurrency(segment.monetary.p75, true)}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <section className="card p-5">
          <h2 className="text-[0.9rem] font-semibold text-ink">
            Distinguishing measured characteristics
          </h2>
          <p className="mt-0.5 text-xs text-muted">
            Each statement compares this segment with the whole customer population.
          </p>
          <ul className="mt-3 space-y-2.5">
            {segment.characteristics.map((characteristic) => (
              <li key={characteristic} className="flex gap-2 text-xs leading-relaxed text-ink-2">
                <span
                  className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full"
                  style={{ backgroundColor: clusterColor(segment.cluster) }}
                  aria-hidden="true"
                />
                {characteristic}
              </li>
            ))}
          </ul>
          <p className="mt-4 rounded-md border border-line bg-surface-2 p-2.5 text-[0.68rem] leading-relaxed text-muted">
            The label “{segment.name}” is a Phase 6 heuristic summarising these measurements. It is
            not a validated business category, and no outcome has been tested on it.
          </p>
        </section>
      </div>

      <div className="mt-5 grid gap-4 lg:grid-cols-3">
        <ChartFrame
          title="Recency across segments"
          description="This segment highlighted by colour; all three shown for context."
          ariaLabel={`Recency comparison. Cluster ${segment.cluster} mean ${formatInteger(
            segment.recency.mean,
          )} days.`}
        >
          <RfmComparisonChart segments={segments} metric="recency" />
        </ChartFrame>
        <ChartFrame
          title="Frequency across segments"
          description="Mean invoices per customer."
          ariaLabel={`Frequency comparison. Cluster ${segment.cluster} mean ${formatDecimal(
            segment.frequency.mean,
            2,
          )} invoices.`}
        >
          <RfmComparisonChart segments={segments} metric="frequency" />
        </ChartFrame>
        <ChartFrame
          title="Monetary across segments"
          description="Mean revenue per customer."
          ariaLabel={`Monetary comparison. Cluster ${segment.cluster} mean ${formatCurrency(
            segment.monetary.mean,
          )}.`}
        >
          <RfmComparisonChart segments={segments} metric="monetary" />
        </ChartFrame>
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-2">
        <section className="card overflow-hidden">
          <header className="border-b border-line px-5 py-4">
            <h2 className="text-[0.9rem] font-semibold text-ink">Stability of this cluster</h2>
            <p className="mt-0.5 text-xs text-muted">
              Jaccard overlap with the matched reference cluster, per experiment family.
            </p>
          </header>
          <div className="overflow-x-auto">
            <table className="table-base">
              <thead>
                <tr>
                  <th scope="col">Experiment</th>
                  <th scope="col" className="numeric">
                    Mean
                  </th>
                  <th scope="col" className="numeric">
                    Min
                  </th>
                  <th scope="col" className="numeric">
                    Not evaluated
                  </th>
                </tr>
              </thead>
              <tbody>
                {clusterStability.map((row) => (
                  <tr key={row.experimentType}>
                    <td className="text-ink">{row.label}</td>
                    <td className="numeric">
                      {row.meanJaccard === null ? (
                        <Badge tone="neutral">Not evaluated</Badge>
                      ) : (
                        formatDecimal(row.meanJaccard, 4)
                      )}
                    </td>
                    <td className="numeric">{formatDecimal(row.minJaccard, 4)}</td>
                    <td className="numeric">
                      {formatInteger(row.notEvaluatedRepetitions)}/{formatInteger(row.repetitions)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <footer className="border-t border-line bg-surface-2 px-5 py-2.5 text-[0.68rem] text-muted">
            A dash or “not evaluated” means the cluster had no members in that band or repetition;
            it is never scored as zero.
          </footer>
        </section>

        <section className="card overflow-hidden">
          <header className="border-b border-line px-5 py-4">
            <h2 className="text-[0.9rem] font-semibold text-ink">
              Representation across activity bands
            </h2>
            <p className="mt-0.5 text-xs text-muted">
              How many reference customers from this cluster sit in each frequency band.
            </p>
          </header>
          <div className="overflow-x-auto">
            <table className="table-base">
              <thead>
                <tr>
                  <th scope="col">Band</th>
                  <th scope="col" className="numeric">
                    Band size
                  </th>
                  <th scope="col" className="numeric">
                    This cluster
                  </th>
                  <th scope="col" className="numeric">
                    Share of band
                  </th>
                </tr>
              </thead>
              <tbody>
                {clusterBands.map((band) => (
                  <tr key={band.name}>
                    <td className="font-medium text-ink">{band.label}</td>
                    <td className="numeric">{formatInteger(band.customers)}</td>
                    <td className="numeric">
                      {band.count === 0 ? (
                        <Badge tone="attention">0</Badge>
                      ) : (
                        formatInteger(band.count)
                      )}
                    </td>
                    <td className="numeric">
                      {band.customers === 0
                        ? '—'
                        : formatPercent((band.count / band.customers) * 100)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <footer className="border-t border-line bg-surface-2 px-5 py-2.5 text-[0.68rem] text-muted">
            Band-level agreement is only informative where several clusters are represented inside
            the band.
          </footer>
        </section>
      </div>
    </>
  );
}
