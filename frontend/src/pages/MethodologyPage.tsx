import { Badge } from '../components/ui/Badge';
import { ErrorState, PageLoadingState } from '../components/ui/AsyncStates';
import { InfoTip } from '../components/ui/InfoTip';
import { PageHeader } from '../components/ui/PageHeader';
import { SectionCard } from '../components/ui/Card';
import { dataProvider, isLocalDemo } from '../data/provider';
import type { DatasetMeta, MethodologyData } from '../data/types';
import { useAsync } from '../hooks/useAsync';
import { formatDecimal, formatInteger, formatPercent, formatDate } from '../lib/format';

interface MethodologyPageData {
  methodology: MethodologyData;
  meta: DatasetMeta;
}

function formatParameters(raw: string): string {
  try {
    const parsed = JSON.parse(raw) as Record<string, unknown>;
    return Object.entries(parsed)
      .map(([key, value]) => `${key}=${String(value)}`)
      .join(', ');
  } catch {
    return raw;
  }
}

const PIPELINE_STEPS = [
  {
    title: 'Data source',
    body: 'The official UCI Online Retail file (ID 352) is downloaded once, its SHA-256 recorded, and the raw file kept unmodified in the git-ignored data/raw directory.',
  },
  {
    title: 'Ingestion and structural validation',
    body: 'The loader checks required columns, coerces types, parses invoice dates and verifies the expected row count before any cleaning decision is applied.',
  },
  {
    title: 'Cleaning and counted exclusions',
    body: 'Every exclusion rule is applied separately and counted. No row is dropped silently; the retained row count is reconciled against the input.',
  },
  {
    title: 'RFM feature engineering',
    body: 'One row per customer: Recency in days from the reference date, Frequency as distinct invoices, Monetary as the sum of retained line amounts.',
  },
  {
    title: 'Transformation and scaling',
    body: 'Frequency and Monetary are log1p-transformed to reduce skew; Recency is left on its natural scale. A StandardScaler is fitted on the analysed customers.',
  },
  {
    title: 'Clustering',
    body: 'K-Means (k-means++, n_init=10, seed 42) and Ward agglomerative clustering are fitted for k=2…8 on the scaled features, producing 14 candidate configurations.',
  },
  {
    title: 'Model selection',
    body: 'Candidates with a smallest cluster share below 5% are ineligible. The remainder are ranked by mean rank over silhouette, Davies–Bouldin and Calinski–Harabasz.',
  },
  {
    title: 'Stability verification',
    body: 'The selected configuration is refitted across seeds, bootstrap resamples, 80% and 50% subsamples, and four activity bands. Agreement is measured with ARI, NMI and Hungarian-matched Jaccard against a fixed reference partition.',
  },
  {
    title: 'Business interpretation',
    body: 'Segment names and descriptions are derived from untransformed RFM profiles. They are descriptive heuristics, not validated business categories, and no outcome is measured.',
  },
];

export function MethodologyPage() {
  const { data, status, error, reload } = useAsync<MethodologyPageData>(async () => {
    const [methodology, meta] = await Promise.all([
      dataProvider.getMethodology(),
      dataProvider.getMeta(),
    ]);
    return { methodology, meta };
  }, 'methodology');

  if (status === 'loading' && !data) return <PageLoadingState label="Loading methodology…" />;
  if (status === 'error') {
    return (
      <ErrorState
        title="Methodology unavailable"
        message={error?.message ?? 'The methodology record could not be loaded.'}
        onRetry={reload}
      />
    );
  }
  if (!data) return null;

  const { methodology, meta } = data;
  const { selectedModel, experiments, quality, protocol, thresholds } = methodology;
  const selectedExperiment = experiments.find(
    (experiment) =>
      experiment.algorithm === selectedModel.algorithm &&
      experiment.nClusters === selectedModel.nClusters,
  );

  return (
    <>
      <PageHeader
        title="Methodology"
        description="The workflow that was actually implemented and executed. Figures shown are the recorded Phase 5–7 results, not illustrative values."
        meta={
          <>
            <Badge tone="brand">Python 3.12 · scikit-learn</Badge>
            <Badge tone="neutral">Reference {formatDate(meta.dataset.referenceDate)}</Badge>
            <Badge tone="positive">Phase 7 executed</Badge>
          </>
        }
      />

      <div className="grid gap-5 lg:grid-cols-[1.35fr_1fr]">
        <SectionCard
          title="Implemented workflow"
          description="Nine stages, in the order the pipeline runs them."
        >
          <ol className="relative ml-2 space-y-4 border-l border-line pl-5">
            {PIPELINE_STEPS.map((step, index) => (
              <li key={step.title} className="relative">
                <span
                  className="absolute -left-[1.95rem] flex h-6 w-6 items-center justify-center rounded-full border border-line bg-surface text-[0.65rem] font-semibold text-ink-2"
                  aria-hidden="true"
                >
                  {index + 1}
                </span>
                <h3 className="text-xs font-semibold text-ink">{step.title}</h3>
                <p className="mt-0.5 text-[0.75rem] leading-relaxed text-ink-2">{step.body}</p>
              </li>
            ))}
          </ol>
        </SectionCard>

        <div className="space-y-5">
          <SectionCard title="Dataset" description="Primary source and measured scale.">
            <dl className="space-y-2 text-xs">
              <div className="flex justify-between gap-3 border-b border-line pb-2">
                <dt className="text-muted">Dataset</dt>
                <dd className="text-right font-medium text-ink">UCI Online Retail (ID 352)</dd>
              </div>
              <div className="flex justify-between gap-3 border-b border-line pb-2">
                <dt className="text-muted">Licence</dt>
                <dd className="font-medium text-ink">{meta.dataset.licence}</dd>
              </div>
              <div className="flex justify-between gap-3 border-b border-line pb-2">
                <dt className="text-muted">Raw transaction lines</dt>
                <dd className="font-medium tabular-nums text-ink">
                  {formatInteger(quality.rowsIn)}
                </dd>
              </div>
              <div className="flex justify-between gap-3 border-b border-line pb-2">
                <dt className="text-muted">Retained lines</dt>
                <dd className="font-medium tabular-nums text-ink">
                  {formatInteger(quality.rowsOut)} ({formatPercent(quality.retainedSharePct)})
                </dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt className="text-muted">Customers (RFM rows)</dt>
                <dd className="font-medium tabular-nums text-ink">
                  {formatInteger(meta.dataset.customers)}
                </dd>
              </div>
            </dl>
            <p className="mt-3 text-[0.68rem] leading-relaxed text-muted">
              Analysis window ends at the reference date used for Recency. The dataset contains no
              names, addresses, emails or payment details.
            </p>
          </SectionCard>

          <SectionCard
            title="Selected model"
            description="Chosen from 14 candidates; all candidates are retained in the comparison table."
          >
            <dl className="grid grid-cols-2 gap-2 text-xs">
              <div className="rounded-md border border-line bg-surface-2 p-2.5">
                <dt className="text-[0.6rem] uppercase tracking-[0.05em] text-muted">Algorithm</dt>
                <dd className="mt-0.5 font-semibold text-ink">
                  K-Means · k={selectedModel.nClusters}
                </dd>
              </div>
              <div className="rounded-md border border-line bg-surface-2 p-2.5">
                <dt className="text-[0.6rem] uppercase tracking-[0.05em] text-muted">Silhouette</dt>
                <dd className="mt-0.5 font-semibold tabular-nums text-ink">
                  {formatDecimal(selectedExperiment?.silhouette ?? selectedModel.metrics.silhouette, 4)}
                </dd>
              </div>
              <div className="rounded-md border border-line bg-surface-2 p-2.5">
                <dt className="text-[0.6rem] uppercase tracking-[0.05em] text-muted">
                  Davies–Bouldin
                </dt>
                <dd className="mt-0.5 font-semibold tabular-nums text-ink">
                  {formatDecimal(
                    selectedExperiment?.daviesBouldin ?? selectedModel.metrics.daviesBouldin,
                    4,
                  )}
                </dd>
              </div>
              <div className="rounded-md border border-line bg-surface-2 p-2.5">
                <dt className="text-[0.6rem] uppercase tracking-[0.05em] text-muted">
                  Calinski–Harabasz
                </dt>
                <dd className="mt-0.5 font-semibold tabular-nums text-ink">
                  {formatDecimal(
                    selectedExperiment?.calinskiHarabasz ?? selectedModel.metrics.calinskiHarabasz,
                    1,
                  )}
                </dd>
              </div>
            </dl>
            <p className="mt-3 text-[0.68rem] leading-relaxed text-muted">
              Seed {selectedModel.randomState} · n_init {String(selectedModel.parameters.n_init)} ·
              init {String(selectedModel.parameters.init)}. Selection criteria: smallest cluster
              share ≥ 5%, then mean rank across the three internal metrics; ties break on silhouette,
              fewer clusters, then K-Means.
            </p>
          </SectionCard>
        </div>
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-[1.4fr_1fr]">
        <SectionCard
          title="Exclusions by rule"
          description="Counted removals, reconciled against the input row count."
        >
          <div className="overflow-x-auto">
            <table className="table-base min-w-[560px]">
              <thead>
                <tr>
                  <th scope="col">Rule</th>
                  <th scope="col">Action</th>
                  <th scope="col" className="numeric">
                    Violating
                  </th>
                  <th scope="col" className="numeric">
                    Removed
                  </th>
                  <th scope="col" className="numeric">
                    Remaining
                  </th>
                </tr>
              </thead>
              <tbody>
                {quality.rules.map((rule) => (
                  <tr key={rule.name}>
                    <td>
                      <span className="font-medium text-ink">{rule.name.replaceAll('_', ' ')}</span>
                      <p className="mt-0.5 max-w-[17rem] text-[0.65rem] leading-snug text-muted">
                        {rule.description}
                      </p>
                    </td>
                    <td>
                      <Badge tone={rule.action === 'exclude' ? 'attention' : 'neutral'}>
                        {rule.action}
                      </Badge>
                    </td>
                    <td className="numeric">{formatInteger(rule.rowsViolating)}</td>
                    <td className="numeric">{formatInteger(rule.rowsRemoved)}</td>
                    <td className="numeric">{formatInteger(rule.rowsRemaining)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="border-t border-line px-4 py-2.5 text-[0.68rem] text-muted">
            {formatInteger(quality.rowsRemoved)} of {formatInteger(quality.rowsIn)} lines excluded;{' '}
            {formatInteger(quality.rowsOut)} retained. Reconciliation{' '}
            {quality.reconciled ? 'passed' : 'failed'}.
          </p>
        </SectionCard>

        <SectionCard
          title="Feature transformation"
          description="Skewness before and after the recorded transform."
        >
          <div className="overflow-x-auto">
            <table className="table-base">
              <thead>
                <tr>
                  <th scope="col">Feature</th>
                  <th scope="col">Transform</th>
                  <th scope="col" className="numeric">
                    Skewness before
                  </th>
                  <th scope="col" className="numeric">
                    Skewness after
                  </th>
                </tr>
              </thead>
              <tbody>
                {(['recency_days', 'frequency', 'monetary'] as const).map((feature) => (
                  <tr key={feature}>
                    <td className="font-medium capitalize text-ink">
                      {feature.replace('_days', '')}
                    </td>
                    <td>
                      <code className="rounded bg-surface-3 px-1 py-0.5 text-[0.68rem]">
                        {selectedModel.preprocessing.transform[feature] ?? '—'}
                      </code>
                    </td>
                    <td className="numeric">
                      {formatDecimal(selectedModel.preprocessing.skewnessBefore[feature], 3)}
                    </td>
                    <td className="numeric">
                      {formatDecimal(selectedModel.preprocessing.skewnessAfter[feature], 3)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="border-t border-line px-4 py-2.5 text-[0.68rem] leading-relaxed text-muted">
            Recency keeps its natural scale. Scaling: {selectedModel.preprocessing.scaling}. The
            scaler is refitted inside every stability repetition and never reused from Phase 6.
          </p>
        </SectionCard>
      </div>

      <div className="mt-5">
        <SectionCard
          title="Candidate comparison"
          description="All 14 configurations fitted by the Phase 6 selection run. Lower Davies–Bouldin is better; higher silhouette and Calinski–Harabasz are better."
          bodyClassName=""
        >
          <div className="overflow-x-auto">
            <table className="table-base">
              <thead>
                <tr>
                  <th scope="col">Algorithm</th>
                  <th scope="col" className="numeric">
                    k
                  </th>
                  <th scope="col" className="numeric">
                    <span className="inline-flex items-center gap-1">
                      Silhouette
                      <InfoTip label="silhouette">
                        Mean silhouette coefficient across all customers. Higher means clusters are
                        dense and well separated.
                      </InfoTip>
                    </span>
                  </th>
                  <th scope="col" className="numeric">
                    Davies–Bouldin
                  </th>
                  <th scope="col" className="numeric">
                    Calinski–Harabasz
                  </th>
                  <th scope="col" className="numeric">
                    Smallest share
                  </th>
                  <th scope="col">Eligible</th>
                  <th scope="col" className="numeric">
                    Mean rank
                  </th>
                </tr>
              </thead>
              <tbody>
                {experiments.map((experiment) => {
                  const selected =
                    experiment.algorithm === selectedModel.algorithm &&
                    experiment.nClusters === selectedModel.nClusters;
                  return (
                    <tr
                      key={`${experiment.algorithm}-${experiment.nClusters}-${experiment.parameters}`}
                      className={selected ? 'bg-positive-soft/60' : undefined}
                    >
                      <td>
                        <span className="font-medium text-ink">
                          {experiment.algorithm === 'kmeans' ? 'K-Means' : 'Agglomerative'}
                        </span>
                        {selected && (
                          <Badge tone="positive" className="ml-2">
                            Selected
                          </Badge>
                        )}
                        <p className="mt-0.5 max-w-[22rem] truncate font-mono text-[0.63rem] text-muted">
                          {formatParameters(experiment.parameters)}
                        </p>
                      </td>
                      <td className="numeric">{experiment.nClusters}</td>
                      <td className="numeric text-ink">
                        {formatDecimal(experiment.silhouette, 4)}
                      </td>
                      <td className="numeric">{formatDecimal(experiment.daviesBouldin, 4)}</td>
                      <td className="numeric">
                        {formatDecimal(experiment.calinskiHarabasz, 1)}
                      </td>
                      <td className="numeric">{formatPercent(experiment.smallestShare * 100)}</td>
                      <td>
                        <Badge tone={experiment.eligible ? 'neutral' : 'attention'}>
                          {experiment.eligible ? 'Yes' : 'No'}
                        </Badge>
                      </td>
                      <td className="numeric">
                        {experiment.meanRank === null
                          ? '—'
                          : formatDecimal(experiment.meanRank, 2)}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </SectionCard>
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-2">
        <SectionCard
          title="Stability protocol"
          description="Executed in Phase 7; the frontend displays these recorded results and recomputes nothing."
        >
          <dl className="grid grid-cols-2 gap-2 text-xs">
            <div className="rounded-md border border-line bg-surface-2 p-2.5">
              <dt className="text-[0.6rem] uppercase tracking-[0.05em] text-muted">Seed reps</dt>
              <dd className="font-semibold tabular-nums text-ink">{protocol.seedRepetitions}</dd>
            </div>
            <div className="rounded-md border border-line bg-surface-2 p-2.5">
              <dt className="text-[0.6rem] uppercase tracking-[0.05em] text-muted">Bootstrap reps</dt>
              <dd className="font-semibold tabular-nums text-ink">
                {protocol.bootstrapRepetitions}
              </dd>
            </div>
            <div className="rounded-md border border-line bg-surface-2 p-2.5">
              <dt className="text-[0.6rem] uppercase tracking-[0.05em] text-muted">Subsample reps</dt>
              <dd className="font-semibold tabular-nums text-ink">
                {protocol.subsampleRepetitions} per fraction
              </dd>
            </div>
            <div className="rounded-md border border-line bg-surface-2 p-2.5">
              <dt className="text-[0.6rem] uppercase tracking-[0.05em] text-muted">Band reps</dt>
              <dd className="font-semibold tabular-nums text-ink">
                {protocol.bandRepetitions} per band
              </dd>
            </div>
            <div className="col-span-2 rounded-md border border-line bg-surface-2 p-2.5">
              <dt className="text-[0.6rem] uppercase tracking-[0.05em] text-muted">
                Subsample fractions
              </dt>
              <dd className="font-semibold tabular-nums text-ink">
                {protocol.subsampleFractions.map((fraction) => `${fraction * 100}%`).join(' and ')}
              </dd>
            </div>
            <div className="col-span-2 rounded-md border border-line bg-surface-2 p-2.5">
              <dt className="text-[0.6rem] uppercase tracking-[0.05em] text-muted">Seed scheme</dt>
              <dd className="mt-0.5 text-[0.68rem] leading-relaxed text-ink-2">
                {protocol.seedScheme}
              </dd>
            </div>
          </dl>
          <p className="mt-3 text-[0.68rem] leading-relaxed text-muted">
            Activity bands: {protocol.activityBands.map((band) => band.name.replaceAll('_', ' ')).join(' · ')}.
            A band compares partitions only among its own customers after a full-population refit.
          </p>
        </SectionCard>

        <SectionCard
          title="Acceptance thresholds"
          description="Fixed before the stability experiment ran."
        >
          <dl className="space-y-2 text-xs">
            <div className="flex items-center justify-between gap-3 border-b border-line pb-2">
              <dt className="text-muted">Strong mean ARI</dt>
              <dd className="font-semibold tabular-nums text-ink">
                ≥ {thresholds.strongMeanAri.toFixed(2)}
              </dd>
            </div>
            <div className="flex items-center justify-between gap-3 border-b border-line pb-2">
              <dt className="text-muted">Acceptable mean ARI</dt>
              <dd className="font-semibold tabular-nums text-ink">
                ≥ {thresholds.acceptableMeanAri.toFixed(2)}
              </dd>
            </div>
            <div className="flex items-center justify-between gap-3 border-b border-line pb-2">
              <dt className="text-muted">Seed mean ARI</dt>
              <dd className="font-semibold tabular-nums text-ink">
                ≥ {thresholds.seedMeanAri.toFixed(2)}
              </dd>
            </div>
            <div className="flex items-center justify-between gap-3 border-b border-line pb-2">
              <dt className="text-muted">Worst 5th-percentile ARI</dt>
              <dd className="font-semibold tabular-nums text-ink">
                ≥ {thresholds.minimumP05Ari.toFixed(2)}
              </dd>
            </div>
            <div className="flex items-center justify-between gap-3 border-b border-line pb-2">
              <dt className="text-muted">Minimum mean per-cluster Jaccard</dt>
              <dd className="font-semibold tabular-nums text-ink">
                ≥ {thresholds.minimumClusterJaccard.toFixed(2)}
              </dd>
            </div>
            <div className="flex items-center justify-between gap-3">
              <dt className="text-muted">Failed repetitions</dt>
              <dd className="font-semibold tabular-nums text-ink">= 0</dd>
            </div>
          </dl>
          <p className="mt-3 text-[0.68rem] leading-relaxed text-muted">
            These are project-defined acceptance criteria, not industry benchmarks. The verdict and
            the individual check results are on the Stability Analysis page.
          </p>
        </SectionCard>
      </div>

      <div className="mt-5" id="data-mode">
        <SectionCard
          title="Data mode and provenance"
          description={
            isLocalDemo
              ? 'How this dashboard is supplied with local demo data.'
              : 'How this dashboard is connected to the Phase 8 API.'
          }
        >
          {isLocalDemo ? (
            <div className="rounded-lg border border-warning/30 bg-warning-soft/50 p-3.5">
              <p className="text-xs font-semibold text-ink">This build runs in local demo mode.</p>
              <p className="mt-1 text-[0.75rem] leading-relaxed text-ink-2">
                The browser serves generated JSON fixtures derived from the Phase 5–7 outputs in{' '}
                <code className="rounded bg-surface-3 px-1 py-0.5 font-mono text-[0.68rem]">
                  data/processed/
                </code>
                . No HTTP API is contacted in this mode. Components never parse CSV.
              </p>
            </div>
          ) : (
            <div className="rounded-lg border border-positive/30 bg-positive-soft/50 p-3.5">
              <p className="text-xs font-semibold text-ink">
                This build is connected to the live Phase 8 API.
              </p>
              <p className="mt-1 text-[0.75rem] leading-relaxed text-ink-2">
                The browser fetches read-only JSON from{' '}
                <code className="rounded bg-surface-3 px-1 py-0.5 font-mono text-[0.68rem]">
                  /api/v1
                </code>
                . FastAPI reads the Phase 5–7 artifacts in{' '}
                <code className="rounded bg-surface-3 px-1 py-0.5 font-mono text-[0.68rem]">
                  data/processed/
                </code>
                , validates the saved model, and never writes, retrains or exposes a prediction
                endpoint. The local provider remains available as a demo fallback.
              </p>
            </div>
          )}

          <div className="mt-3 overflow-x-auto">
            <table className="table-base">
              <caption className="sr-only">Source files and their recorded SHA-256 hashes.</caption>
              <thead>
                <tr>
                  <th scope="col">Source file</th>
                  <th scope="col" className="numeric">
                    Rows
                  </th>
                  <th scope="col">SHA-256</th>
                </tr>
              </thead>
              <tbody>
                {meta.sources.map((source) => (
                  <tr key={source.file}>
                    <td className="font-mono text-[0.68rem] text-ink">{source.file}</td>
                    <td className="numeric">{source.rows === null ? '—' : formatInteger(source.rows)}</td>
                    <td>
                      <code
                        className="font-mono text-[0.65rem] text-muted"
                        title={source.sha256}
                      >
                        {source.sha256.slice(0, 16)}…
                      </code>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="mt-3 grid gap-3 text-[0.72rem] leading-relaxed text-ink-2 lg:grid-cols-2">
            {isLocalDemo ? (
              <>
                <div className="rounded-md border border-line bg-surface-2 p-3">
                  <p className="font-semibold text-ink">Regenerate fixtures</p>
                  <pre className="mt-1 overflow-x-auto font-mono text-[0.68rem] text-muted">
                    <code>npm run fixtures</code>
                  </pre>
                  <p className="mt-1 text-muted">
                    Reads data/processed/*.csv and *.json, recomputes presentation aggregates,
                    and writes src/data/fixtures/*.json. It is not part of the browser bundle.
                  </p>
                </div>
                <div className="rounded-md border border-line bg-surface-2 p-3">
                  <p className="font-semibold text-ink">Switch to the Phase 8 API</p>
                  <pre className="mt-1 overflow-x-auto font-mono text-[0.68rem] text-muted">
                    <code>{'VITE_DATA_SOURCE=api\nVITE_API_BASE_URL=/api/v1'}</code>
                  </pre>
                  <p className="mt-1 text-muted">
                    The API provider implements the same TypeScript interface. Start the
                    FastAPI process before switching, or request errors will replace the demo
                    data.
                  </p>
                </div>
              </>
            ) : (
              <>
                <div className="rounded-md border border-line bg-surface-2 p-3">
                  <p className="font-semibold text-ink">Run the read-only API</p>
                  <pre className="mt-1 overflow-x-auto font-mono text-[0.68rem] text-muted">
                    <code>uvicorn app.main:app --app-dir backend --port 8000</code>
                  </pre>
                  <p className="mt-1 text-muted">
                    Health and artifact status are available at{' '}
                    <code>/api/v1/health</code>. The Vite dev server proxies <code>/api</code>{' '}
                    to port 8000.
                  </p>
                </div>
                <div className="rounded-md border border-line bg-surface-2 p-3">
                  <p className="font-semibold text-ink">Fallback demo mode</p>
                  <pre className="mt-1 overflow-x-auto font-mono text-[0.68rem] text-muted">
                    <code>VITE_DATA_SOURCE=local</code>
                  </pre>
                  <p className="mt-1 text-muted">
                    The local provider and generated fixtures are retained. They serve the same
                    contract without a running API, and are selected with this environment
                    variable.
                  </p>
                </div>
              </>
            )}
          </div>
        </SectionCard>
      </div>

      <div className="mt-5">
        <SectionCard title="Limitations" description="Known constraints, stated rather than hidden.">
          <ul className="grid gap-2 text-xs leading-relaxed text-ink-2 md:grid-cols-2">
            {[
              'Stability is reproducibility, not predictive accuracy or business value.',
              'No train/test split: clustering is unsupervised and no outcome is modelled.',
              'The dataset covers one UK online retailer over roughly one year; generalisation is untested.',
              'Frequency and Monetary are log-transformed for modelling; original units are shown in the UI.',
              'The 15+ invoice band contains one cluster, so its band-level ARI is degenerate.',
              'Segment labels are descriptive heuristics produced in Phase 6.',
              'Phase 8 is a read-only, file-backed API; no database is used or required.',
              'Live data needs the FastAPI process; local demo mode remains available as a fallback.',
              'Charts use a truncated y-axis in some views; the caption states the domain.',
            ].map((limitation) => (
              <li key={limitation} className="flex gap-2 rounded-md border border-line bg-surface-2 p-2.5">
                <span className="mt-1 h-1 w-1 shrink-0 rounded-full bg-muted" aria-hidden="true" />
                {limitation}
              </li>
            ))}
          </ul>
        </SectionCard>
      </div>

      <div className="mt-5 rounded-lg border border-line bg-surface p-4 text-[0.68rem] leading-relaxed text-muted">
        <p className="font-medium text-ink-2">Dataset attribution</p>
        <p className="mt-1">
          Chen, D. (2015). <em>Online Retail</em> [Dataset]. UCI Machine Learning Repository.{' '}
          <a
            className="text-brand underline"
            href="https://doi.org/10.24432/C5BW33"
            target="_blank"
            rel="noreferrer"
          >
            https://doi.org/10.24432/C5BW33
          </a>{' '}
          — licensed CC BY 4.0.
        </p>
      </div>
    </>
  );
}
