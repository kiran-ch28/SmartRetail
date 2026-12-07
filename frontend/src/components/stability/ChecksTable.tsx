import type { StabilityReport } from '../../data/types';
import { buildChecks, checkExplanation } from '../../lib/stability';
import { formatDecimal, formatInteger } from '../../lib/format';
import { Badge } from '../ui/Badge';
import { InfoTip } from '../ui/InfoTip';

export function ChecksTable({ report }: { report: StabilityReport }) {
  const checks = buildChecks(report);

  return (
    <div className="overflow-x-auto">
      <table className="table-base">
        <caption className="sr-only">
          Pre-registered stability acceptance checks with measured values and thresholds.
        </caption>
        <thead>
          <tr>
            <th scope="col">Acceptance check</th>
            <th scope="col" className="numeric">
              Measured
            </th>
            <th scope="col" className="numeric">
              Threshold
            </th>
            <th scope="col" className="numeric">
              Result
            </th>
          </tr>
        </thead>
        <tbody>
          {checks.map((check) => (
            <tr key={check.id}>
              <td>
                <span className="inline-flex items-center gap-1.5">
                  <span className="font-medium text-ink">{check.label}</span>
                  <InfoTip label={check.label}>{checkExplanation(check.id)}</InfoTip>
                </span>
              </td>
              <td className="numeric text-ink">
                {check.id === 'no_failed_repetitions'
                  ? formatInteger(check.value)
                  : formatDecimal(check.value, 4)}
              </td>
              <td className="numeric">
                {check.id === 'no_failed_repetitions'
                  ? `= ${formatInteger(check.threshold)}`
                  : check.inverted
                    ? `≤ ${formatDecimal(check.threshold, 2)}`
                    : `≥ ${formatDecimal(check.threshold, 2)}`}
              </td>
              <td className="numeric">
                <Badge tone={check.passed ? 'positive' : 'danger'} dot>
                  {check.passed ? 'Pass' : 'Fail'}
                </Badge>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="px-4 py-3 text-[0.68rem] leading-relaxed text-muted">
        Thresholds were fixed before the experiment was executed and are recorded in{' '}
        <code className="rounded bg-surface-3 px-1 py-0.5 text-[0.65rem]">
          docs/STABILITY_VERIFICATION.md
        </code>
        . They are project-defined acceptance criteria, not industry standards.
      </p>
    </div>
  );
}
