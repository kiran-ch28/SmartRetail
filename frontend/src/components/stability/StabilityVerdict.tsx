import type { StabilityHeadline } from '../../data/types';
import { verdictTone } from '../../lib/clusters';
import { formatDecimal, formatInteger } from '../../lib/format';
import { Badge } from '../ui/Badge';
import { Icon } from '../ui/Icon';

export function StabilityVerdict({ headline }: { headline: StabilityHeadline }) {
  const tone = verdictTone(headline.verdict);
  const toneClass =
    tone === 'positive'
      ? 'bg-positive-soft text-positive'
      : tone === 'danger'
        ? 'bg-danger-soft text-danger'
        : 'bg-warning-soft text-warning';

  return (
    <section className="card overflow-hidden">
      <div className="grid gap-5 p-5 sm:p-6 lg:grid-cols-[1.15fr_1.6fr] lg:items-center">
        <div className="flex items-start gap-3.5">
          <span
            className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl ${toneClass}`}
            aria-hidden="true"
          >
            <Icon name="stability" size={22} />
          </span>
          <div>
            <p className="text-[0.65rem] font-semibold uppercase tracking-[0.09em] text-muted">
              Recorded stability verdict
            </p>
            <div className="mt-1 flex flex-wrap items-center gap-2">
              <h2 className="text-xl font-semibold tracking-tight text-ink">
                {headline.verdictLabel}
              </h2>
              <Badge tone={tone}>{headline.verdict.replaceAll('_', ' ')}</Badge>
            </div>
            <p className="mt-1.5 max-w-md text-xs leading-relaxed text-muted">
              {formatInteger(headline.recorded)} of {formatInteger(headline.expected)}{' '}
              repetitions recorded, {formatInteger(headline.failed)} failed and{' '}
              {formatInteger(headline.degraded)} degraded. The verdict is produced by the
              pipeline against thresholds fixed before the experiment.
            </p>
          </div>
        </div>

        <dl className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
          <div className="rounded-lg border border-line bg-surface-2 px-3 py-2.5">
            <dt className="text-[0.62rem] uppercase tracking-[0.05em] text-muted">Pooled ARI</dt>
            <dd className="mt-0.5 text-base font-semibold tabular-nums text-ink">
              {formatDecimal(headline.pooledMeanAri, 4)}
            </dd>
            <dd className="text-[0.62rem] text-muted">mean agreement</dd>
          </div>
          <div className="rounded-lg border border-line bg-surface-2 px-3 py-2.5">
            <dt className="text-[0.62rem] uppercase tracking-[0.05em] text-muted">Worst p05</dt>
            <dd className="mt-0.5 text-base font-semibold tabular-nums text-ink">
              {formatDecimal(headline.worstP05Ari, 4)}
            </dd>
            <dd className="text-[0.62rem] text-muted">tail agreement</dd>
          </div>
          <div className="rounded-lg border border-line bg-surface-2 px-3 py-2.5">
            <dt className="text-[0.62rem] uppercase tracking-[0.05em] text-muted">
              Min cluster Jaccard
            </dt>
            <dd className="mt-0.5 text-base font-semibold tabular-nums text-ink">
              {formatDecimal(headline.minClusterMeanJaccard, 4)}
            </dd>
            <dd className="text-[0.62rem] text-muted">weakest segment</dd>
          </div>
          <div className="rounded-lg border border-line bg-surface-2 px-3 py-2.5">
            <dt className="text-[0.62rem] uppercase tracking-[0.05em] text-muted">Worst band</dt>
            <dd className="mt-0.5 text-base font-semibold tabular-nums text-ink">
              {formatDecimal(headline.worstBandMeanAri, 4)}
            </dd>
            <dd className="text-[0.62rem] text-muted">mean ARI</dd>
          </div>
        </dl>
      </div>
    </section>
  );
}
