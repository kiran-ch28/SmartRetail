import { Link } from 'react-router-dom';
import type { StabilityHeadline, StabilitySummaryRow } from '../../data/types';
import { formatDecimal, formatInteger } from '../../lib/format';
import { Badge } from '../ui/Badge';
import { Icon } from '../ui/Icon';

export function StabilitySnapshot({
  rows,
  headline,
}: {
  rows: StabilitySummaryRow[];
  headline: StabilityHeadline;
}) {
  const groups = rows.filter((row) => row.group !== 'band');

  return (
    <section className="card overflow-hidden">
      <header className="flex flex-wrap items-start justify-between gap-3 border-b border-line px-5 py-4 sm:px-6">
        <div>
          <h2 className="text-[0.9rem] font-semibold text-ink">Stability snapshot</h2>
          <p className="mt-0.5 text-xs text-muted">
            Agreement with the reference partition, by experiment family.
          </p>
        </div>
        <Badge tone={headline.verdict === 'stable' ? 'positive' : 'attention'} dot>
          {headline.verdictLabel}
        </Badge>
      </header>

      <div className="overflow-x-auto">
        <table className="table-base">
          <thead>
            <tr>
              <th scope="col">Experiment</th>
              <th scope="col" className="numeric">
                Reps
              </th>
              <th scope="col" className="numeric">
                Mean ARI
              </th>
              <th scope="col" className="numeric">
                P05 ARI
              </th>
              <th scope="col" className="numeric">
                Mean NMI
              </th>
            </tr>
          </thead>
          <tbody>
            {groups.map((row) => (
              <tr key={row.experimentType}>
                <td className="font-medium text-ink">{row.label}</td>
                <td className="numeric">{formatInteger(row.recorded)}</td>
                <td className="numeric text-ink">{formatDecimal(row.meanAri, 4)}</td>
                <td className="numeric">{formatDecimal(row.p05Ari, 4)}</td>
                <td className="numeric">{formatDecimal(row.meanNmi, 4)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-line bg-surface-2 px-5 py-3 text-xs text-muted sm:px-6">
        <span>
          {formatInteger(headline.recorded)} / {formatInteger(headline.expected)} repetitions ·{' '}
          {formatInteger(headline.failed)} failed
        </span>
        <Link
          to="/stability"
          className="inline-flex items-center gap-1 font-medium text-brand hover:underline"
        >
          Full stability analysis
          <Icon name="arrow-right" size={13} />
        </Link>
      </div>
    </section>
  );
}
