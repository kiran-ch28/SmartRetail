import { Badge } from '../components/ui/Badge';
import { ErrorState, PageLoadingState } from '../components/ui/AsyncStates';
import { PageHeader } from '../components/ui/PageHeader';
import { SectionCard } from '../components/ui/Card';
import { dataProvider } from '../data/provider';
import type { DashboardSummary, DatasetMeta, MethodologyData } from '../data/types';
import { useAsync } from '../hooks/useAsync';
import { formatCurrency, formatDate, formatInteger } from '../lib/format';

const STATUS = [
  { phase: 'Phase 5 — Data pipeline and RFM', status: 'Implemented', tone: 'positive' as const },
  { phase: 'Phase 6 — Clustering and model selection', status: 'Implemented', tone: 'positive' as const },
  { phase: 'Phase 7 — Stability verification', status: 'Implemented and executed', tone: 'positive' as const },
  {
    phase: 'Phase 8 — Backend and API',
    status: 'Implemented, tested and connected',
    tone: 'positive' as const,
  },
  {
    phase: 'Phase 9 — Frontend dashboard',
    status: 'Implemented and API-integrated',
    tone: 'positive' as const,
  },
  {
    phase: 'Database persistence',
    status: 'Not used — file artifacts',
    tone: 'neutral' as const,
  },
  { phase: 'Final integration and end-to-end testing', status: 'Pending', tone: 'attention' as const },
];

const STACK = [
  {
    group: 'Analytics',
    items: ['Python 3.12', 'pandas', 'NumPy', 'scikit-learn', 'SciPy', 'pytest', 'ruff'],
  },
  {
    group: 'Frontend',
    items: ['React 19', 'TypeScript', 'Vite', 'Tailwind CSS', 'Recharts', 'React Router'],
  },
];

interface AboutData {
  meta: DatasetMeta;
  methodology: MethodologyData;
  summary: DashboardSummary;
}

export function AboutPage() {
  const { data, status, error, reload } = useAsync<AboutData>(async () => {
    const [meta, methodology, summary] = await Promise.all([
      dataProvider.getMeta(),
      dataProvider.getMethodology(),
      dataProvider.getDashboardSummary(),
    ]);
    return { meta, methodology, summary };
  }, 'about');

  if (status === 'loading' && !data) return <PageLoadingState label="Loading project information…" />;
  if (status === 'error') {
    return (
      <ErrorState
        title="Project information unavailable"
        message={error?.message ?? 'The project record could not be loaded.'}
        onRetry={reload}
      />
    );
  }
  if (!data) return null;

  const { meta, methodology, summary } = data;
  const { selectedModel } = methodology;

  return (
    <>
      <PageHeader
        title="About the project"
        description="Objective, dataset, methods and the current implementation status of this build."
        meta={
          <>
            <Badge tone="brand">Analytics dashboard</Badge>
            <Badge tone="neutral">UCI Online Retail · 352</Badge>
            <Badge tone="positive">Phase 8 complete</Badge>
          </>
        }
      />

      <div className="grid gap-5 lg:grid-cols-[1.35fr_1fr]">
        <SectionCard title="Project">
          <h2 className="text-lg font-semibold leading-snug text-ink">
            Stability-Verified Customer Segmentation for Retail Using Machine Learning
          </h2>
          <p className="mt-2 text-sm leading-relaxed text-ink-2">
            The project segments retail customers with RFM features and machine-learning
            clustering, then verifies that the resulting segments are stable rather than artefacts
            of one random seed, sample or activity level.
          </p>
          <div className="mt-4 space-y-3">
            <div>
              <h3 className="text-[0.65rem] font-semibold uppercase tracking-[0.07em] text-muted">
                Problem addressed
              </h3>
              <p className="mt-1 text-xs leading-relaxed text-ink-2">
                A customer segmentation is only useful if the same structure reappears when the
                analysis is repeated. Reporting a single clustering run without evidence of
                reproducibility invites decisions based on noise.
              </p>
            </div>
            <div>
              <h3 className="text-[0.65rem] font-semibold uppercase tracking-[0.07em] text-muted">
                Objective
              </h3>
              <p className="mt-1 text-xs leading-relaxed text-ink-2">
                Produce segments that are both meaningful from measured RFM profiles and
                statistically stable under re-running, resampling and activity-band restriction,
                then present them with that evidence attached.
              </p>
            </div>
            <div>
              <h3 className="text-[0.65rem] font-semibold uppercase tracking-[0.07em] text-muted">
                What is deliberately out of scope
              </h3>
              <p className="mt-1 text-xs leading-relaxed text-ink-2">
                Demand forecasting, inventory optimisation, campaign execution and predictive
                modelling of customer outcomes are not part of this project.
              </p>
            </div>
          </div>
        </SectionCard>

        <div className="space-y-5">
          <SectionCard title="Dataset">
            <dl className="space-y-2 text-xs">
              <div className="flex justify-between gap-3 border-b border-line pb-2">
                <dt className="text-muted">Name</dt>
                <dd className="text-right font-medium text-ink">UCI Online Retail</dd>
              </div>
              <div className="flex justify-between gap-3 border-b border-line pb-2">
                <dt className="text-muted">Repository ID</dt>
                <dd className="font-medium tabular-nums text-ink">352</dd>
              </div>
              <div className="flex justify-between gap-3 border-b border-line pb-2">
                <dt className="text-muted">Licence</dt>
                <dd className="font-medium text-ink">CC BY 4.0</dd>
              </div>
              <div className="flex justify-between gap-3 border-b border-line pb-2">
                <dt className="text-muted">Transaction lines</dt>
                <dd className="font-medium tabular-nums text-ink">
                  {formatInteger(meta.dataset.transactionsKept)} retained
                </dd>
              </div>
              <div className="flex justify-between gap-3 border-b border-line pb-2">
                <dt className="text-muted">Customers</dt>
                <dd className="font-medium tabular-nums text-ink">
                  {formatInteger(meta.dataset.customers)}
                </dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt className="text-muted">Reference date</dt>
                <dd className="font-medium text-ink">{formatDate(meta.dataset.referenceDate)}</dd>
              </div>
            </dl>
            <p className="mt-3 text-[0.68rem] leading-relaxed text-muted">
              Chen, D. (2015). <em>Online Retail</em> [Dataset]. UCI Machine Learning Repository.{' '}
              <a
                href="https://doi.org/10.24432/C5BW33"
                className="text-brand underline"
                target="_blank"
                rel="noreferrer"
              >
                doi:10.24432/C5BW33
              </a>
              .
            </p>
          </SectionCard>

          <SectionCard title="Selected algorithm">
            <p className="text-sm font-semibold text-ink">
              K-Means · k={selectedModel.nClusters} · seed {selectedModel.randomState}
            </p>
            <p className="mt-1 text-xs leading-relaxed text-ink-2">
              Features: Recency, Frequency and Monetary. Frequency and Monetary are log1p
              transformed, then all three are standardised. Selection compared K-Means and Ward
              agglomerative clustering across k=2…8 (14 candidates) using silhouette,
              Davies–Bouldin and Calinski–Harabasz.
            </p>
            <dl className="mt-3 grid grid-cols-2 gap-2 text-xs">
              <div className="rounded-md border border-line bg-surface-2 p-2.5">
                <dt className="text-[0.6rem] uppercase tracking-[0.05em] text-muted">Silhouette</dt>
                <dd className="font-semibold tabular-nums text-ink">
                  {selectedModel.metrics.silhouette.toFixed(4)}
                </dd>
              </div>
              <div className="rounded-md border border-line bg-surface-2 p-2.5">
                <dt className="text-[0.6rem] uppercase tracking-[0.05em] text-muted">
                  Cluster sizes
                </dt>
                <dd className="font-semibold tabular-nums text-ink">
                  {summary.clusterSizes
                    .map((cluster) => formatInteger(cluster.customers))
                    .join(' / ')}
                </dd>
              </div>
            </dl>
            <p className="mt-3 text-[0.68rem] leading-relaxed text-muted">
              Total customer revenue represented: {formatCurrency(summary.totalRevenue)}. Segment
              labels are descriptive heuristics, not validated business categories.
            </p>
          </SectionCard>
        </div>
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-[1fr_1.3fr]">
        <SectionCard title="Technology actually used">
          <div className="space-y-3">
            {STACK.map((group) => (
              <div key={group.group}>
                <h3 className="text-[0.65rem] font-semibold uppercase tracking-[0.07em] text-muted">
                  {group.group}
                </h3>
                <ul className="mt-1.5 flex flex-wrap gap-1.5">
                  {group.items.map((item) => (
                    <li key={item} className="chip bg-surface-3 text-ink-2">
                      {item}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
          <p className="mt-4 text-[0.68rem] leading-relaxed text-muted">
            No chart or component library beyond Recharts is used. The dashboard performs no
            clustering, metric computation or stability calculation in the browser.
          </p>
        </SectionCard>

        <SectionCard
          title="Implementation status"
          description="Phase 9 was implemented first, then connected to the Phase 8 API."
        >
          <div className="overflow-x-auto">
            <table className="table-base">
              <thead>
                <tr>
                  <th scope="col">Stage</th>
                  <th scope="col" className="numeric">
                    Status
                  </th>
                </tr>
              </thead>
              <tbody>
                {STATUS.map((row) => (
                  <tr key={row.phase}>
                    <td className="text-ink">{row.phase}</td>
                    <td className="numeric">
                      <Badge tone={row.tone}>{row.status}</Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="border-t border-line px-4 py-2.5 text-[0.68rem] leading-relaxed text-muted">
            The Phase 8 API serves every frontend data operation from the processed artifacts and
            validates the saved model at startup. Local demo mode remains a fallback. No database
            was required; final end-to-end sign-off remains outstanding.
          </p>
        </SectionCard>
      </div>

      <div className="mt-5 rounded-lg border border-line bg-surface p-4 text-[0.7rem] leading-relaxed text-muted">
        <p className="font-medium text-ink-2">Project metadata</p>
        <p className="mt-1">
          Team members, supervisors and institutional affiliations are not recorded in this
          repository and are therefore not displayed. No certification, accreditation or
          third-party endorsement is claimed. Detailed methodology, dataset research,
          architecture, development rules and the stability report live in{' '}
          <code className="rounded bg-surface-3 px-1 py-0.5 font-mono text-[0.65rem]">docs/</code>.
        </p>
      </div>
    </>
  );
}
