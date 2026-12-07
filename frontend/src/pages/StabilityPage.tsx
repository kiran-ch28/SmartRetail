import { useState } from 'react';
import { BandAgreementChart } from '../components/charts/BandAgreementChart';
import { ChartFrame } from '../components/charts/ChartFrame';
import { ClusterJaccardChart } from '../components/charts/ClusterJaccardChart';
import { RangeBar } from '../components/charts/RangeBar';
import { StabilityGroupsChart } from '../components/charts/StabilityGroupsChart';
import { BandCompositionTable } from '../components/stability/BandCompositionTable';
import { CaveatPanel } from '../components/stability/CaveatPanel';
import { ChecksTable } from '../components/stability/ChecksTable';
import { ClusterStabilityTable } from '../components/stability/ClusterStabilityTable';
import { ExperimentTable } from '../components/stability/ExperimentTable';
import { MetricGlossary } from '../components/stability/MetricGlossary';
import { ProtocolPanel } from '../components/stability/ProtocolPanel';
import { StabilityVerdict } from '../components/stability/StabilityVerdict';
import { Badge } from '../components/ui/Badge';
import { ErrorState, PageLoadingState } from '../components/ui/AsyncStates';
import { PageHeader } from '../components/ui/PageHeader';
import { SectionCard } from '../components/ui/Card';
import { InfoTip } from '../components/ui/InfoTip';
import { dataProvider } from '../data/provider';
import type { Segment, StabilityBundle } from '../data/types';
import { useAsync } from '../hooks/useAsync';
import { formatDecimal, formatInteger, formatSeconds } from '../lib/format';

interface StabilityData {
  stability: StabilityBundle;
  segments: Segment[];
}

export function StabilityPage() {
  const [clusterGroup, setClusterGroup] = useState('bootstrap');
  const { data, status, error, reload } = useAsync<StabilityData>(async () => {
    const [stability, segments] = await Promise.all([
      dataProvider.getStability(),
      dataProvider.getSegments(),
    ]);
    return { stability, segments };
  }, 'stability');

  if (status === 'loading' && !data) {
    return <PageLoadingState label="Loading stability results…" />;
  }
  if (status === 'error') {
    return (
      <ErrorState
        title="Stability results unavailable"
        message={error?.message ?? 'The Phase 7 outputs could not be loaded.'}
        onRetry={reload}
      />
    );
  }
  if (!data) return null;

  const { stability, segments } = data;
  const { report, summary, clusterStability, bands, bandComposition } = stability;
  const headline = {
    verdict: report.assessment.verdict,
    verdictLabel:
      report.assessment.verdict === 'stable'
        ? 'Stable'
        : report.assessment.verdict.replaceAll('_', ' '),
    recorded: report.assessment.repetitionHealth.recorded,
    expected: report.assessment.repetitionHealth.expected,
    failed: report.assessment.repetitionHealth.failed,
    degraded: report.assessment.repetitionHealth.degraded,
    pooledMeanAri: report.assessment.pooled.meanAri,
    worstP05Ari: report.assessment.pooled.worstP05Ari,
    worstBandMeanAri: report.assessment.pooled.worstBandMeanAri,
    minClusterMeanJaccard: report.assessment.pooled.minimumClusterMeanJaccard,
  };

  const wholePopulationRows = summary.filter((row) => row.group !== 'band');
  const rangeRows = wholePopulationRows.map((row) => ({
    label: row.label,
    low: row.p05Ari,
    high: row.maxAri,
    median: row.medianAri,
  }));
  const passedChecks = Object.values(report.assessment.checks).filter((check) => check.passed)
    .length;
  const totalChecks = Object.values(report.assessment.checks).length;

  const bootstrapCoverage = summary.find((row) => row.experimentType === 'bootstrap');

  return (
    <>
      <PageHeader
        title="Stability analysis"
        description="Phase 7 re-ran the selected segmentation across random seeds, bootstrap resamples, 80% and 50% subsamples, and four purchase-frequency bands. Every repetition refitted its own transform and scaler."
        meta={
          <>
            <Badge tone={report.assessment.verdict === 'stable' ? 'positive' : 'attention'} dot>
              {headline.verdictLabel}
            </Badge>
            <Badge tone="neutral">
              {formatInteger(headline.recorded)}/{formatInteger(headline.expected)} repetitions
            </Badge>
            <Badge tone="neutral">
              {formatInteger(headline.failed)} failed · {formatInteger(headline.degraded)} degraded
            </Badge>
            <Badge tone="neutral">{passedChecks}/{totalChecks} checks passed</Badge>
          </>
        }
      />

      <StabilityVerdict headline={headline} />

      <div className="mt-5">
        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-[0.95rem] font-semibold text-ink">
            Acceptance checks
            <span className="ml-1.5 align-middle">
              <InfoTip label="acceptance checks">
                These thresholds were recorded before the 280 repetitions ran. Changing them after
                seeing results would invalidate the verdict.
              </InfoTip>
            </span>
          </h2>
          <span className="text-xs text-muted">
            Measured values versus project-defined thresholds
          </span>
        </div>
        <div className="card overflow-hidden">
          <ChecksTable report={report} />
        </div>
      </div>

      <div className="mt-5">
        <h2 className="mb-2 text-[0.95rem] font-semibold text-ink">How to read the agreement metrics</h2>
        <MetricGlossary />
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-2">
        <ChartFrame
          title="Mean ARI by experiment family"
          description="Label-invariant agreement with the reference partition. Higher is better; 1.00 means identical groupings."
          ariaLabel={`Bar chart of mean ARI: ${wholePopulationRows
            .map((row) => `${row.label} ${formatDecimal(row.meanAri, 4)}`)
            .join('; ')}.`}
          footnote={`Strong threshold ${report.thresholds.strongMeanAri.toFixed(
            2,
          )}, acceptable threshold ${report.thresholds.acceptableMeanAri.toFixed(
            2,
          )}. The y-axis starts at 0.50 so the thresholds remain visible.`}
        >
          <StabilityGroupsChart rows={summary} thresholds={report.thresholds} />
        </ChartFrame>

        <ChartFrame
          title="Agreement within activity bands"
          description="Mean ARI scored only among customers in each purchase-frequency band."
          ariaLabel={`Bar chart of band mean ARI: ${summary
            .filter((row) => row.group === 'band')
            .map((row) => `${row.label} ${formatDecimal(row.meanAri, 4)}`)
            .join('; ')}.`}
          footnote="Bands are scored by refitting on bootstrap samples of the full population, then comparing partitions only inside the band. The 15+ band contains only cluster 2, so its 1.000 is degenerate rather than reassuring."
        >
          <BandAgreementChart rows={summary} bands={bands} thresholds={report.thresholds} />
        </ChartFrame>
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-[1.25fr_1fr]">
        <SectionCard
          title="Agreement spread"
          description="5th percentile to maximum ARI per experiment family, with the median marked."
        >
          <RangeBar
            rows={rangeRows}
            domain={[0.9, 1]}
            formatValue={(value) => formatDecimal(value, 3)}
            lowLabel="Minimum shown 0.90"
            highLabel="1.00"
            caption="The track is truncated to 0.90–1.00 for resolution; the minimum ARI actually reached in each family is in the experiment table. A shorter bar means a tighter, more consistent distribution."
          />
          {bootstrapCoverage && (
            <p className="mt-4 border-t border-line pt-3 text-[0.68rem] leading-relaxed text-muted">
              Bootstrap repetitions draw{' '}
              {formatInteger(bootstrapCoverage.meanSampleSize)} records with replacement, yielding
              a mean of {formatInteger(bootstrapCoverage.meanUniqueCustomers)} unique customers
              from a base of {formatInteger(report.dataset.referenceCustomers)}. Sum of recorded
              group runtimes:{' '}
              {formatSeconds(
                Object.values(report.runtimesSeconds).reduce((sum, value) => sum + value, 0),
              )}
              .
            </p>
          )}
        </SectionCard>

        <SectionCard
          title="Per-cluster overlap"
          description="Mean Jaccard across seed, bootstrap and subsample repetitions."
        >
          <ClusterJaccardChart segments={segments} />
          <p className="mt-1 text-[0.68rem] leading-relaxed text-muted">
            The axis starts at 0.80 to make differences visible; the pre-registered minimum is{' '}
            {report.thresholds.minimumClusterJaccard.toFixed(2)}. Exact values are labelled on the
            bars and listed in the table below.
          </p>
        </SectionCard>
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-2">
        <SectionCard
          title="Experiment summary"
          description="Every family of repetitions, including activity bands."
          bodyClassName=""
        >
          <ExperimentTable rows={summary} />
        </SectionCard>

        <SectionCard
          title="Band × cluster composition"
          description="Reference customers per band, the context needed to interpret band agreement."
          bodyClassName=""
        >
          <BandCompositionTable composition={bandComposition} segments={segments} />
        </SectionCard>
      </div>

      <div className="mt-5">
        <SectionCard
          title="Per-cluster Jaccard by experiment group"
          description="Choose a group to inspect each reference cluster’s overlap with its matched cluster."
          bodyClassName=""
        >
          <ClusterStabilityTable
            rows={clusterStability}
            selected={clusterGroup}
            onChange={setClusterGroup}
          />
        </SectionCard>
      </div>

      <div className="mt-5">
        <SectionCard
          title="Protocol and reproducibility"
          description="The configuration and seed scheme behind these results."
          bodyClassName=""
        >
          <ProtocolPanel report={report} />
        </SectionCard>
      </div>

      <div className="mt-5">
        <CaveatPanel />
      </div>
    </>
  );
}
