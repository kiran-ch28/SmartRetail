export function BrandMark({ size = 34 }: { size?: number }) {
  return (
    <span
      className="flex shrink-0 items-center justify-center rounded-[10px] bg-brand text-on-brand"
      style={{ width: size, height: size }}
      aria-hidden="true"
    >
      <svg width={size * 0.56} height={size * 0.56} viewBox="0 0 20 20" fill="none">
        <rect x="1.5" y="11" width="4" height="7" rx="1.2" fill="currentColor" opacity="0.55" />
        <rect x="8" y="6.5" width="4" height="11.5" rx="1.2" fill="currentColor" opacity="0.8" />
        <rect x="14.5" y="2" width="4" height="16" rx="1.2" fill="currentColor" />
      </svg>
    </span>
  );
}

export function Brand({
  compact = false,
  showTagline = true,
}: {
  compact?: boolean;
  showTagline?: boolean;
}) {
  return (
    <div className="flex items-center gap-2.5 overflow-hidden">
      <BrandMark />
      {!compact && (
        <div className="min-w-0">
          <p className="truncate text-[0.95rem] font-semibold leading-tight tracking-tight text-ink">
            SmartRetail
          </p>
          {showTagline && (
            <p className="truncate text-[0.62rem] font-medium uppercase tracking-[0.13em] text-muted">
              Segmentation intelligence
            </p>
          )}
        </div>
      )}
    </div>
  );
}
