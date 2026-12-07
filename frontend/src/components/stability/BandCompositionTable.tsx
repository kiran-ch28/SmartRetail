import type { BandComposition, Segment } from '../../data/types';
import { clusterColor } from '../../lib/clusters';
import { formatInteger, formatPercent } from '../../lib/format';

interface BandCompositionTableProps {
  composition: BandComposition[];
  segments: Segment[];
}

/**
 * Band × cluster composition. This is the context needed to read band agreement scores
 * honestly: small within-band cluster counts make agreement noisy, and empty cells make a
 * band's ARI degenerate.
 */
export function BandCompositionTable({ composition, segments }: BandCompositionTableProps) {
  return (
    <div className="overflow-x-auto">
      <table className="table-base">
        <caption className="sr-only">
          Number of reference customers in each activity band and cluster.
        </caption>
        <thead>
          <tr>
            <th scope="col">Activity band</th>
            <th scope="col" className="numeric">
              Customers
            </th>
            {segments.map((segment) => (
              <th key={segment.cluster} scope="col" className="numeric">
                <span className="inline-flex items-center gap-1.5">
                  <span
                    className="h-2 w-2 rounded-full"
                    style={{ backgroundColor: clusterColor(segment.cluster) }}
                    aria-hidden="true"
                  />
                  C{segment.cluster}
                </span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {composition.map((band) => {
            const total = band.counts.reduce((sum, count) => sum + count, 0);
            return (
              <tr key={band.band}>
                <td className="font-medium text-ink">{band.label}</td>
                <td className="numeric">{formatInteger(total)}</td>
                {band.counts.map((count, cluster) => (
                  <td key={`${band.band}-${cluster}`} className="numeric">
                    <span
                      className={
                        count === 0 ? 'font-medium text-warning' : count < 20 ? 'text-ink-2' : ''
                      }
                      title={
                        count === 0
                          ? 'No reference customers in this band for this cluster'
                          : `${formatPercent((count / Math.max(total, 1)) * 100, 1)} of the band`
                      }
                    >
                      {formatInteger(count)}
                    </span>
                  </td>
                ))}
              </tr>
            );
          })}
        </tbody>
      </table>
      <p className="px-4 py-3 text-[0.68rem] leading-relaxed text-muted">
        Counts are reference customers in each band. Where a cluster has very few customers in a
        band, its band-level Jaccard is based on a small overlap and is correspondingly noisy.
        Where a band contains only one cluster, no cluster boundary exists to reproduce.
      </p>
    </div>
  );
}
