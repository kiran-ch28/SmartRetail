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
import type { ActivityBand, StabilitySummaryRow, StabilityThresholds } from '../../data/types';
import { formatDecimal, formatInteger } from '../../lib/format';
import {
  AXIS_LINE,
  AXIS_TICK,
  CURSOR_FILL,
  GRID_STROKE,
  TOOLTIP_ITEM_STYLE,
  TOOLTIP_LABEL_STYLE,
  TOOLTIP_STYLE,
} from './chartTheme';

export function BandAgreementChart({
  rows,
  bands,
  thresholds,
}: {
  rows: StabilitySummaryRow[];
  bands: ActivityBand[];
  thresholds: StabilityThresholds;
}) {
  const data = bands.map((band) => {
    const row = rows.find(
      (candidate) => candidate.experimentType === `activity_band:${band.name}`,
    );
    return {
      name: band.label,
      short: band.label.replace(' invoices', ''),
      meanAri: row?.meanAri ?? 0,
      minAri: row?.minAri ?? 0,
      customers: band.customers,
    };
  });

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
            formatter={(value, name, entry) => [
              `${formatDecimal(Number(value), 4)} · ${formatInteger(
                Number((entry?.payload as { customers?: number } | undefined)?.customers ?? 0),
              )} customers`,
              name === 'meanAri' ? 'Mean ARI' : String(name),
            ]}
          />
          <ReferenceLine
            y={thresholds.acceptableMeanAri}
            stroke="var(--warning)"
            strokeDasharray="4 4"
            label={{
              value: `Band threshold ${thresholds.acceptableMeanAri.toFixed(2)}`,
              position: 'insideTopLeft',
              fill: 'var(--warning)',
              fontSize: 10,
            }}
          />
          <Bar dataKey="meanAri" radius={[4, 4, 0, 0]} isAnimationActive={false}>
            {data.map((row) => (
              <Cell
                key={row.name}
                fill={row.meanAri < thresholds.acceptableMeanAri ? '#F59E0B' : '#10B981'}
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
