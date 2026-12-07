import type { ClusterStabilityRow } from '../../data/types';
import { clusterColor } from '../../lib/clusters';
import { formatDecimal, formatInteger, formatPercent } from '../../lib/format';
import { Badge } from '../ui/Badge';

const GROUP_OPTIONS = [
  { value: 'bootstrap', label: 'Bootstrap' },
  { value: 'subsample_80', label: 'Subsample 80%' },
  { value: 'subsample_50', label: 'Subsample 50%' },
  { value: 'seed', label: 'Random seed' },
];

interface ClusterStabilityTableProps {
  rows: ClusterStabilityRow[];
  selected: string;
  onChange: (value: string) => void;
}

export function ClusterStabilityTable({ rows, selected, onChange }: ClusterStabilityTableProps) {
  const visible = rows
    .filter((row) => row.experimentType === selected)
    .sort((left, right) => left.cluster - right.cluster);

  return (
    <div>
      <div className="flex flex-wrap items-end justify-between gap-3 px-4 pt-4">
        <div>
          <label htmlFor="cluster-stability-group" className="label">
            Experiment group
          </label>
          <select
            id="cluster-stability-group"
            className="select w-auto min-w-[13rem]"
            value={selected}
            onChange={(event) => onChange(event.target.value)}
          >
            {GROUP_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>
        <p className="max-w-sm text-[0.68rem] leading-relaxed text-muted">
          Each reference cluster is matched to a fitted cluster (Hungarian assignment) before
          Jaccard overlap is computed. A cluster absent from a repetition is recorded as not
          evaluated, never scored as zero.
        </p>
      </div>

      <div className="mt-3 overflow-x-auto">
        <table className="table-base">
          <caption className="sr-only">
            Per-cluster Jaccard overlap for the selected experiment group.
          </caption>
          <thead>
            <tr>
              <th scope="col">Reference cluster</th>
              <th scope="col" className="numeric">
                Mean Jaccard
              </th>
              <th scope="col" className="numeric">
                Median
              </th>
              <th scope="col" className="numeric">
                Min
              </th>
              <th scope="col" className="numeric">
                Reference size
              </th>
              <th scope="col" className="numeric">
                Mean overlap
              </th>
              <th scope="col" className="numeric">
                Not evaluated
              </th>
            </tr>
          </thead>
          <tbody>
            {visible.map((row) => (
              <tr key={row.cluster}>
                <td>
                  <span className="inline-flex items-center gap-2">
                    <span
                      className="h-2.5 w-2.5 rounded-sm"
                      style={{ backgroundColor: clusterColor(row.cluster) }}
                      aria-hidden="true"
                    />
                    <span className="font-medium text-ink">Cluster {row.cluster}</span>
                  </span>
                </td>
                <td className="numeric text-ink">
                  {row.meanJaccard === null ? (
                    <Badge tone="neutral">Not evaluated</Badge>
                  ) : (
                    formatDecimal(row.meanJaccard, 4)
                  )}
                </td>
                <td className="numeric">{formatDecimal(row.medianJaccard, 4)}</td>
                <td className="numeric">{formatDecimal(row.minJaccard, 4)}</td>
                <td className="numeric">{formatInteger(row.referenceSize)}</td>
                <td className="numeric">
                  {row.meanOverlapShare === null ? '—' : formatPercent(row.meanOverlapShare * 100)}
                </td>
                <td className="numeric">
                  {formatInteger(row.notEvaluatedRepetitions)}
                  <span className="text-muted">/{formatInteger(row.repetitions)}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
