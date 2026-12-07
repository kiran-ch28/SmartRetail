import type { StabilitySummaryRow } from '../../data/types';
import { formatDecimal, formatInteger, formatSeconds } from '../../lib/format';
import { Badge } from '../ui/Badge';

const GROUP_TONE = {
  seed: 'brand',
  bootstrap: 'neutral',
  subsample: 'neutral',
  band: 'attention',
} as const;

export function ExperimentTable({ rows }: { rows: StabilitySummaryRow[] }) {
  return (
    <div className="overflow-x-auto">
      <table className="table-base">
        <caption className="sr-only">
          Agreement statistics for each experiment family. ARI and NMI compare partitions;
          Jaccard compares matched clusters.
        </caption>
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
              Median ARI
            </th>
            <th scope="col" className="numeric">
              Min ARI
            </th>
            <th scope="col" className="numeric">
              P05 ARI
            </th>
            <th scope="col" className="numeric">
              Mean NMI
            </th>
            <th scope="col" className="numeric">
              Mean Jaccard
            </th>
            <th scope="col" className="numeric">
              Min Jaccard
            </th>
            <th scope="col" className="numeric">
              Runtime
            </th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.experimentType}>
              <td>
                <div className="flex flex-col gap-1">
                  <span className="font-medium text-ink">{row.label}</span>
                  <span>
                    <Badge tone={GROUP_TONE[row.group]}>{row.group}</Badge>
                    {row.failed > 0 && (
                      <Badge tone="danger" className="ml-1">
                        {formatInteger(row.failed)} failed
                      </Badge>
                    )}
                  </span>
                </div>
              </td>
              <td className="numeric">
                {formatInteger(row.recorded)}
                <span className="text-muted">/{formatInteger(row.expected)}</span>
              </td>
              <td className="numeric text-ink">{formatDecimal(row.meanAri, 4)}</td>
              <td className="numeric">{formatDecimal(row.medianAri, 4)}</td>
              <td className="numeric">{formatDecimal(row.minAri, 4)}</td>
              <td className="numeric">{formatDecimal(row.p05Ari, 4)}</td>
              <td className="numeric">{formatDecimal(row.meanNmi, 4)}</td>
              <td className="numeric">{formatDecimal(row.meanJaccard, 4)}</td>
              <td className="numeric">{formatDecimal(row.minJaccard, 4)}</td>
              <td className="numeric">{formatSeconds(row.totalRuntimeSeconds)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="px-4 py-3 text-[0.68rem] leading-relaxed text-muted">
        Seed repetitions refit on the full population with a different random seed. Bootstrap and
        subsample repetitions refit transform and scaler on their own sample before scoring
        agreement with the reference partition. Band rows score agreement only within the band,
        so their evaluated customer count is smaller than the band’s full size. Bootstrap and
        subsample rows report the number of unique customers drawn, which is always below the
        nominal sample size when sampling with replacement.
      </p>
    </div>
  );
}
