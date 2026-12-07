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
import { formatDecimal } from '../../lib/format';
import {
  AXIS_LINE,
  AXIS_TICK,
  CURSOR_FILL,
  GRID_STROKE,
  TOOLTIP_ITEM_STYLE,
  TOOLTIP_LABEL_STYLE,
  TOOLTIP_STYLE,
} from './chartTheme';

export function ClusterJaccardChart({ segments }: { segments: Segment[] }) {
  const data = segments.map((segment) => ({
    cluster: segment.cluster,
    short: `Cluster ${segment.cluster}`,
    jaccard: segment.stability.meanJaccard ?? 0,
    min: segment.stability.minJaccard,
  }));

  return (
    <div className="h-[210px]">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 20, right: 8, bottom: 0, left: -16 }}>
          <CartesianGrid stroke={GRID_STROKE} strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="short" tick={AXIS_TICK} axisLine={AXIS_LINE} tickLine={false} />
          <YAxis
            domain={[0.8, 1]}
            tick={AXIS_TICK}
            axisLine={false}
            tickLine={false}
            width={44}
            tickFormatter={(value) => Number(value).toFixed(2)}
          />
          <Tooltip
            cursor={CURSOR_FILL}
            contentStyle={TOOLTIP_STYLE}
            labelStyle={TOOLTIP_LABEL_STYLE}
            itemStyle={TOOLTIP_ITEM_STYLE}
            formatter={(value) => [formatDecimal(Number(value), 4), 'Mean Jaccard']}
          />
          <Bar dataKey="jaccard" radius={[4, 4, 0, 0]} isAnimationActive={false}>
            {data.map((row) => (
              <Cell key={row.cluster} fill={clusterColor(row.cluster)} />
            ))}
            <LabelList
              dataKey="jaccard"
              position="top"
              formatter={(value: unknown) => formatDecimal(Number(value), 3)}
              style={{ fill: 'var(--ink-2)', fontSize: 10 }}
            />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
