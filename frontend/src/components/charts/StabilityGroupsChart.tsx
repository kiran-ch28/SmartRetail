import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  LabelList,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { StabilitySummaryRow, StabilityThresholds } from '../../data/types';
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

const SHORT_LABELS: Record<string, string> = {
  seed: 'Seed',
  bootstrap: 'Bootstrap',
  subsample_80: '80% sample',
  subsample_50: '50% sample',
};

export function StabilityGroupsChart({
  rows,
  thresholds,
}: {
  rows: StabilitySummaryRow[];
  thresholds: StabilityThresholds;
}) {
  const data = rows
    .filter((row) => row.group !== 'band')
    .map((row) => ({
      key: row.experimentType,
      short: SHORT_LABELS[row.experimentType] ?? row.label,
      meanAri: row.meanAri,
      meanNmi: row.meanNmi,
      recorded: row.recorded,
    }));

  return (
    <div className="h-[250px]">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 22, right: 8, bottom: 0, left: -14 }}>
          <CartesianGrid stroke={GRID_STROKE} strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="short" tick={AXIS_TICK} axisLine={AXIS_LINE} tickLine={false} />
          <YAxis
            domain={[0.5, 1.02]}
            tick={AXIS_TICK}
            axisLine={false}
            tickLine={false}
            width={46}
            tickFormatter={(value) => Number(value).toFixed(2)}
          />
          <Tooltip
            cursor={CURSOR_FILL}
            contentStyle={TOOLTIP_STYLE}
            labelStyle={TOOLTIP_LABEL_STYLE}
            itemStyle={TOOLTIP_ITEM_STYLE}
            formatter={(value, name) => [
              formatDecimal(Number(value), 4),
              name === 'meanAri' ? 'Mean ARI' : 'Mean NMI',
            ]}
          />
          <ReferenceLine
            y={thresholds.strongMeanAri}
            stroke="var(--positive)"
            strokeDasharray="4 4"
            label={{
              value: `Strong ${thresholds.strongMeanAri.toFixed(2)}`,
              position: 'insideTopLeft',
              fill: 'var(--positive)',
              fontSize: 10,
            }}
          />
          <ReferenceLine
            y={thresholds.acceptableMeanAri}
            stroke="var(--warning)"
            strokeDasharray="4 4"
            label={{
              value: `Acceptable ${thresholds.acceptableMeanAri.toFixed(2)}`,
              position: 'insideBottomLeft',
              fill: 'var(--warning)',
              fontSize: 10,
            }}
          />
          <Bar dataKey="meanAri" radius={[4, 4, 0, 0]} isAnimationActive={false}>
            {data.map((row) => (
              <Cell
                key={row.key}
                fill={row.key === 'seed' ? 'var(--brand)' : 'rgb(99 102 241 / 0.72)'}
              />
            ))}
            <LabelList
              dataKey="meanAri"
              position="top"
              formatter={(value: unknown) => formatDecimal(Number(value), 4)}
              style={{ fill: 'var(--ink-2)', fontSize: 10 }}
            />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
