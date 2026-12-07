import { useState } from 'react';
import type { StabilityReport } from '../../data/types';
import { formatSeconds } from '../../lib/format';
import { Icon } from '../ui/Icon';

export function ProtocolPanel({ report }: { report: StabilityReport }) {
  const [copied, setCopied] = useState(false);

  const copyFingerprint = async () => {
    try {
      await navigator.clipboard.writeText(report.protocolFingerprint);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  const totalRuntime = Object.values(report.runtimesSeconds).reduce(
    (sum, value) => sum + value,
    0,
  );

  return (
    <div className="grid gap-4 p-5 sm:p-6 lg:grid-cols-2">
      <div>
        <h3 className="text-xs font-semibold uppercase tracking-[0.07em] text-muted">
          Protocol fingerprint
        </h3>
        <div className="mt-2 flex items-center gap-2">
          <code className="min-w-0 flex-1 overflow-x-auto rounded-md border border-line bg-surface-2 px-2.5 py-2 font-mono text-[0.72rem] text-ink-2">
            {report.protocolFingerprint}
          </code>
          <button
            type="button"
            className="btn btn-ghost h-8 shrink-0 px-2"
            onClick={copyFingerprint}
            aria-label="Copy protocol fingerprint"
          >
            <Icon name={copied ? 'check' : 'copy'} size={13} />
            <span className="text-[0.7rem]">{copied ? 'Copied' : 'Copy'}</span>
          </button>
        </div>
        <p className="mt-2 text-[0.68rem] leading-relaxed text-muted">
          Identifies the exact configuration, seeds and sampling scheme used to produce these
          results. A run with a different fingerprint is not comparable without re-running the
          protocol.
        </p>
      </div>

      <dl className="grid grid-cols-2 gap-2.5 text-xs">
        <div className="rounded-lg border border-line bg-surface-2 px-3 py-2">
          <dt className="text-[0.62rem] uppercase tracking-[0.05em] text-muted">Base seed</dt>
          <dd className="font-semibold tabular-nums text-ink">{report.protocol.baseSeed}</dd>
        </div>
        <div className="rounded-lg border border-line bg-surface-2 px-3 py-2">
          <dt className="text-[0.62rem] uppercase tracking-[0.05em] text-muted">Algorithm</dt>
          <dd className="font-semibold text-ink">
            {report.protocol.algorithm} · k={report.protocol.nClusters}
          </dd>
        </div>
        <div className="rounded-lg border border-line bg-surface-2 px-3 py-2">
          <dt className="text-[0.62rem] uppercase tracking-[0.05em] text-muted">
            Repetitions
          </dt>
          <dd className="font-semibold tabular-nums text-ink">
            {report.assessment.repetitionHealth.recorded} /{' '}
            {report.assessment.repetitionHealth.expected}
          </dd>
        </div>
        <div className="rounded-lg border border-line bg-surface-2 px-3 py-2">
          <dt className="text-[0.62rem] uppercase tracking-[0.05em] text-muted">
            Sum of group runtimes
          </dt>
          <dd className="font-semibold tabular-nums text-ink">{formatSeconds(totalRuntime)}</dd>
        </div>
        <div className="col-span-2 rounded-lg border border-line bg-surface-2 px-3 py-2">
          <dt className="text-[0.62rem] uppercase tracking-[0.05em] text-muted">Seed scheme</dt>
          <dd className="mt-0.5 text-[0.7rem] leading-relaxed text-ink-2">
            {report.protocol.seedScheme}
          </dd>
        </div>
      </dl>
    </div>
  );
}
