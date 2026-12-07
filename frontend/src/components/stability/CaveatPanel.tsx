import { Icon } from '../ui/Icon';

const CAVEATS = [
  'Stability is reproducibility of the partition, not business usefulness. No campaign response, revenue lift or churn outcome was measured in this project.',
  'The 15+ invoice band contains only cluster-2 customers. Its ARI of 1.000 is therefore degenerate and is not evidence that a boundary reproduces there.',
  'The 5–14 invoice band holds just 31 cluster-0 and 10 cluster-1 reference customers. Its lower agreement reflects thin within-band support as well as any model variation.',
  'Thresholds are project-defined acceptance criteria fixed before the experiment, not external standards or benchmarks.',
  'The analysis is cross-sectional at a single reference date. It does not establish that customers move between segments over time.',
];

export function CaveatPanel() {
  return (
    <section className="card border-warning/30 bg-warning-soft/40 p-5 sm:p-6">
      <div className="flex items-start gap-3">
        <span className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-warning-soft text-warning">
          <Icon name="alert" size={16} />
        </span>
        <div>
          <h2 className="text-sm font-semibold text-ink">Limits of this evidence</h2>
          <ul className="mt-2 space-y-1.5">
            {CAVEATS.map((caveat) => (
              <li key={caveat} className="flex gap-2 text-xs leading-relaxed text-ink-2">
                <span className="mt-[0.45rem] h-1 w-1 shrink-0 rounded-full bg-warning" aria-hidden="true" />
                {caveat}
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}
