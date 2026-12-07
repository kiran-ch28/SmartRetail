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
import type { Segment } from '../../data/types';
import { clusterColor } from '../../lib/clusters';
import { formatCurrency, formatDecimal, formatInteger } from '../../lib/format';
import {
  AXIS_LINE,
  AXIS_TICK,
  CURSOR_FILL,
  GRID_STROKE,
  TOOLTIP_ITEM_STYLE,
  TOOLTIP_LABEL_STYLE,
  TOOLTIP_STYLE,
} from './chartTheme';

export type RfmMetric = 'recency' | 'frequency' | 'monetary';

const METRIC_CONFIG: Record<
  RfmMetric,
  { label: string; axis: string; format: (value: number) => string }
> = {
  recency: {
    label: 'Recency (mean days)',
    axis: 'Days since last purchase',
    format: (value) => formatInteger(value),
  },
  frequency: {
    label: 'Frequency (mean invoices)',
    axis: 'Invoices per customer',
    format: (value) => formatDecimal(value, 2),
  },
  monetary: {
    label: 'Monetary (mean revenue)',
    axis: 'Revenue per customer',
    format: (value) => formatCurrency(value),
  },
};

export function RfmComparisonChart({
  segments,
  metric,
}: {
  segments: Segment[];
  metric: RfmMetric;
}) {
  const config = METRIC_CONFIG[metric];
  const data = segments.map((segment) => ({
    cluster: segment.cluster,
    short: `Cluster ${segment.cluster}`,
    value: segment[metric].mean ?? 0,
    name: segment.name,
  }));

  return (
    <div className="h-[190px]">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 18, right: 6, bottom: 0, left: -12 }}>
          <CartesianGrid stroke={GRID_STROKE} strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="short" tick={AXIS_TICK} axisLine={AXIS_LINE} tickLine={false} />
          <YAxis
            tick={AXIS_TICK}
            axisLine={false}
            tickLine={false}
            width={44}
            tickFormatter={(value) =>
              metric === 'monetary'
                ? `${Math.round(Number(value) / 1000)}k`
                : String(Math.round(Number(value)))
            }
          />
          <Tooltip
            cursor={CURSOR_FILL}
            contentStyle={TOOLTIP_STYLE}
            labelStyle={TOOLTIP_LABEL_STYLE}
            itemStyle={TOOLTIP_ITEM_STYLE}
            formatter={(value) => [config.format(Number(value)), config.label]}
          />
          <Bar dataKey="value" radius={[4, 4, 0, 0]} isAnimationActive={false}>
            {data.map((entry) => (
              <Cell key={entry.cluster} fill={clusterColor(entry.cluster)} />
            ))}
            <LabelList
              dataKey="value"
              position="top"
              formatter={(value: unknown) =>
                metric === 'monetary'
                  ? formatCurrency(Number(value))
                  : config.format(Number(value))
              }
              style={{ fill: 'var(--ink-2)', fontSize: 9.5 }}
            />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
