import { InfoTip } from '../ui/InfoTip';

const METRICS = [
  {
    name: 'Adjusted Rand Index (ARI)',
    plain:
      'How closely the new partition matches the reference partition, corrected for agreement expected by chance. 1 means identical groupings; 0 means no better than chance.',
    caveat: 'Label-invariant: segment numbers may swap between runs without affecting the score.',
  },
  {
    name: 'Normalised Mutual Information (NMI)',
    plain:
      'How much information the two partitions share, scaled to 0–1. It is a second view of agreement that responds differently to unequally sized clusters.',
    caveat: 'A high NMI alone does not prove the segments are useful; it only describes similarity.',
  },
  {
    name: 'Per-cluster Jaccard',
    plain:
      'After matching reference clusters to fitted clusters, the overlap of each pair divided by their union. 1 means the same customers; 0 means no overlap.',
    caveat:
      'A cluster absent from a repetition is reported as not evaluated rather than scored as zero.',
  },
];

export function MetricGlossary() {
  return (
    <div className="grid gap-3 sm:grid-cols-3">
      {METRICS.map((metric) => (
        <div key={metric.name} className="rounded-lg border border-line bg-surface-2 p-3.5">
          <div className="flex items-start justify-between gap-2">
            <h3 className="text-xs font-semibold text-ink">{metric.name}</h3>
            <InfoTip label={metric.name} align="right">
              {metric.caveat}
            </InfoTip>
          </div>
          <p className="mt-1.5 text-[0.72rem] leading-relaxed text-ink-2">{metric.plain}</p>
        </div>
      ))}
    </div>
  );
}
