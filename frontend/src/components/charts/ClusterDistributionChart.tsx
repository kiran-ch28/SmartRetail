import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts';
import type { ClusterSummary } from '../../data/types';
import { clusterColor } from '../../lib/clusters';
import { formatInteger, formatPercent } from '../../lib/format';
import { TOOLTIP_ITEM_STYLE, TOOLTIP_LABEL_STYLE, TOOLTIP_STYLE } from './chartTheme';

interface ClusterDistributionChartProps {
  clusters: ClusterSummary[];
  totalCustomers: number;
}

export function ClusterDistributionChart({
  clusters,
  totalCustomers,
}: ClusterDistributionChartProps) {
  return (
    <div className="grid gap-4 sm:grid-cols-[1fr_1.05fr] sm:items-center">
      <div className="relative h-[190px]">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={clusters}
              dataKey="customers"
              nameKey="name"
              innerRadius="62%"
              outerRadius="92%"
              paddingAngle={2}
              stroke="var(--surface)"
              strokeWidth={2}
              isAnimationActive={false}
            >
              {clusters.map((cluster) => (
                <Cell key={cluster.cluster} fill={clusterColor(cluster.cluster)} />
              ))}
            </Pie>
            <Tooltip
              contentStyle={TOOLTIP_STYLE}
              labelStyle={TOOLTIP_LABEL_STYLE}
              itemStyle={TOOLTIP_ITEM_STYLE}
              formatter={(value) => [formatInteger(Number(value)), 'Customers']}
            />
          </PieChart>
        </ResponsiveContainer>
        <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-lg font-semibold tabular-nums text-ink">
            {formatInteger(totalCustomers)}
          </span>
          <span className="text-[0.62rem] uppercase tracking-[0.08em] text-muted">customers</span>
        </div>
      </div>

      <ul className="space-y-2.5">
        {clusters.map((cluster) => (
          <li key={cluster.cluster} className="flex items-start gap-2.5">
            <span
              className="mt-1 h-2.5 w-2.5 shrink-0 rounded-sm"
              style={{ backgroundColor: clusterColor(cluster.cluster) }}
              aria-hidden="true"
            />
            <div className="min-w-0 flex-1">
              <div className="flex items-baseline justify-between gap-2">
                <p className="truncate text-xs font-medium text-ink" title={cluster.name}>
                  {cluster.name}
                </p>
                <p className="text-xs tabular-nums text-ink-2">
                  {formatInteger(cluster.customers)}
                </p>
              </div>
              <p className="text-[0.68rem] text-muted">
                Cluster {cluster.cluster} · {formatPercent(cluster.sharePct)} of customers
              </p>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
