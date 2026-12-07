import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  LabelList,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { ClusterSummary } from '../../data/types';
import { clusterColor } from '../../lib/clusters';
import { formatCompactCurrency, formatCurrency, formatPercent } from '../../lib/format';
import {
  AXIS_LINE,
  AXIS_TICK,
  CURSOR_FILL,
  GRID_STROKE,
  TOOLTIP_ITEM_STYLE,
  TOOLTIP_LABEL_STYLE,
  TOOLTIP_STYLE,
} from './chartTheme';

export function RevenueByClusterChart({ clusters }: { clusters: ClusterSummary[] }) {
  const data = clusters.map((cluster) => ({
    ...cluster,
    short: `Cluster ${cluster.cluster}`,
  }));

  return (
    <div className="h-[230px]">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={data}
          layout="vertical"
          margin={{ top: 4, right: 64, bottom: 4, left: 0 }}
          barCategoryGap="28%"
        >
          <CartesianGrid stroke={GRID_STROKE} strokeDasharray="3 3" horizontal={false} />
          <XAxis
            type="number"
            tick={AXIS_TICK}
            axisLine={AXIS_LINE}
            tickLine={false}
            tickFormatter={(value) => formatCompactCurrency(Number(value))}
          />
          <YAxis
            type="category"
            dataKey="short"
            tick={AXIS_TICK}
            axisLine={false}
            tickLine={false}
            width={70}
          />
          <Tooltip
            cursor={CURSOR_FILL}
            contentStyle={TOOLTIP_STYLE}
            labelStyle={TOOLTIP_LABEL_STYLE}
            itemStyle={TOOLTIP_ITEM_STYLE}
            formatter={(value) => [formatCurrency(Number(value)), 'Customer revenue']}
          />
          <Bar dataKey="revenue" radius={[0, 5, 5, 0]} isAnimationActive={false}>
            {data.map((cluster) => (
              <Cell key={cluster.cluster} fill={clusterColor(cluster.cluster)} />
            ))}
            <LabelList
              dataKey="revenue"
              position="right"
              formatter={(value: unknown) => formatCompactCurrency(Number(value))}
              style={{ fill: 'var(--ink-2)', fontSize: 10 }}
            />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
      <ul className="mt-1 flex flex-wrap gap-x-4 gap-y-1 px-1 text-[0.68rem] text-muted">
        {clusters.map((cluster) => (
          <li key={cluster.cluster}>
            Cluster {cluster.cluster}: {formatPercent(cluster.revenueSharePct)} of revenue
          </li>
        ))}
      </ul>
    </div>
  );
}
