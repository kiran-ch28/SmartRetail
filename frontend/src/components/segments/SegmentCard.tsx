import { Link } from 'react-router-dom';
import type { Segment } from '../../data/types';
import { CLUSTER_SOFT_COLORS, clusterColor } from '../../lib/clusters';
import {
  formatCurrency,
  formatDecimal,
  formatInteger,
  formatPercent,
} from '../../lib/format';
import { Badge } from '../ui/Badge';
import { Icon } from '../ui/Icon';

export function SegmentCard({ segment }: { segment: Segment }) {
  const color = clusterColor(segment.cluster);
  return (
    <article className="card flex flex-col overflow-hidden">
      <div className="h-1 w-full" style={{ backgroundColor: color }} aria-hidden="true" />
      <div className="flex flex-1 flex-col gap-4 p-5">
        <div className="flex items-start justify-between gap-3">
          <div>
            <p className="text-[0.65rem] font-semibold uppercase tracking-[0.09em] text-muted">
              Cluster {segment.cluster}
            </p>
            <h2 className="mt-0.5 text-[1.02rem] font-semibold leading-snug text-ink">
              {segment.name}
            </h2>
          </div>
          <span
            className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-xs font-semibold"
            style={{ backgroundColor: CLUSTER_SOFT_COLORS[segment.cluster], color }}
            aria-hidden="true"
          >
            {segment.cluster}
          </span>
        </div>

        <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
          <span className="text-xl font-semibold tabular-nums text-ink">
            {formatInteger(segment.customers)}
          </span>
          <span className="text-xs text-muted">customers</span>
          <Badge tone="neutral">{formatPercent(segment.sharePct)} of base</Badge>
        </div>

        <dl className="grid grid-cols-3 gap-2 border-y border-line py-3">
          <div>
            <dt className="text-[0.62rem] uppercase tracking-[0.05em] text-muted">Recency</dt>
            <dd className="text-sm font-semibold tabular-nums text-ink">
              {formatInteger(segment.recency.mean)}
              <span className="ml-0.5 text-[0.65rem] font-normal text-muted">d</span>
            </dd>
          </div>
          <div>
            <dt className="text-[0.62rem] uppercase tracking-[0.05em] text-muted">Frequency</dt>
            <dd className="text-sm font-semibold tabular-nums text-ink">
              {formatDecimal(segment.frequency.mean, 2)}
              <span className="ml-0.5 text-[0.65rem] font-normal text-muted">inv</span>
            </dd>
          </div>
          <div>
            <dt className="text-[0.62rem] uppercase tracking-[0.05em] text-muted">Monetary</dt>
            <dd className="text-sm font-semibold tabular-nums text-ink">
              {formatCurrency(segment.monetary.mean)}
            </dd>
          </div>
        </dl>

        <div className="flex items-end justify-between gap-3">
          <div>
            <p className="text-[0.62rem] uppercase tracking-[0.05em] text-muted">
              Revenue contribution
            </p>
            <p className="text-sm font-semibold tabular-nums text-ink">
              {formatCurrency(segment.revenue)}{' '}
              <span className="text-[0.68rem] font-normal text-muted">
                ({formatPercent(segment.revenueSharePct)})
              </span>
            </p>
          </div>
          <div className="text-right">
            <p className="text-[0.62rem] uppercase tracking-[0.05em] text-muted">Stability</p>
            <p className="text-xs font-medium tabular-nums text-ink-2">
              Jaccard {formatDecimal(segment.stability.meanJaccard, 3)}
            </p>
          </div>
        </div>

        <Link
          to={`/segments/${segment.cluster}`}
          className="btn btn-ghost mt-auto w-full justify-between"
          aria-label={`View detail for ${segment.name}`}
        >
          View segment detail
          <Icon name="arrow-right" size={14} />
        </Link>
      </div>
    </article>
  );
}
