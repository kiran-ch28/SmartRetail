interface RangeRow {
  label: string;
  low: number;
  high: number;
  median?: number;
  note?: string;
}

interface RangeBarProps {
  rows: RangeRow[];
  /** Domain shown on the track; the caption states the truncated axis explicitly. */
  domain: [number, number];
  formatValue: (value: number) => string;
  lowLabel: string;
  highLabel: string;
  caption: string;
}

/**
 * Horizontal range plot (for example 5th–95th percentile of ARI). Plain CSS rather than an
 * SVG chart library, because a truncated domain must be stated in text rather than intuited
 * from an axis.
 */
export function RangeBar({
  rows,
  domain,
  formatValue,
  lowLabel,
  highLabel,
  caption,
}: RangeBarProps) {
  const [min, max] = domain;
  const span = Math.max(max - min, 0.0001);
  const position = (value: number) =>
    Math.min(100, Math.max(0, ((value - min) / span) * 100));

  return (
    <div>
      <div className="mb-2 flex items-center justify-between text-[0.65rem] uppercase tracking-[0.06em] text-muted">
        <span>{lowLabel}</span>
        <span>{highLabel}</span>
      </div>
      <ul className="space-y-2.5">
        {rows.map((row) => (
          <li key={row.label} className="grid grid-cols-[8.5rem_1fr_3.4rem] items-center gap-2">
            <span className="truncate text-xs text-ink-2" title={row.label}>
              {row.label}
              {row.note && <span className="ml-1 text-[0.65rem] text-muted">({row.note})</span>}
            </span>
            <span
              className="relative h-3 rounded-full bg-surface-3"
              role="img"
              aria-label={`${row.label}: ${formatValue(row.low)} to ${formatValue(
                row.high,
              )}${row.median === undefined ? '' : `, median ${formatValue(row.median)}`}`}
            >
              <span
                className="absolute inset-y-0 rounded-full bg-brand/25"
                style={{
                  left: `${position(row.low)}%`,
                  width: `${Math.max(position(row.high) - position(row.low), 0.8)}%`,
                }}
              />
              {row.median !== undefined && (
                <span
                  className="absolute top-1/2 h-3 w-[2px] -translate-y-1/2 rounded bg-brand"
                  style={{ left: `${position(row.median)}%` }}
                />
              )}
            </span>
            <span className="text-right text-[0.68rem] font-medium tabular-nums text-ink-2">
              {formatValue(row.high)}
            </span>
          </li>
        ))}
      </ul>
      <p className="mt-2 text-[0.65rem] leading-relaxed text-muted">{caption}</p>
    </div>
  );
}
