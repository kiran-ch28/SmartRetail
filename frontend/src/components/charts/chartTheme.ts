/** Shared chart styling. Colours resolve from CSS variables, so charts follow the theme. */

export const AXIS_TICK = { fill: 'var(--muted)', fontSize: 11 } as const;
export const AXIS_LINE = { stroke: 'var(--line)' } as const;
export const GRID_STROKE = 'var(--line)';

export const TOOLTIP_STYLE = {
  backgroundColor: 'var(--surface)',
  border: '1px solid var(--line)',
  borderRadius: 8,
  boxShadow: 'var(--shadow-pop)',
  fontSize: 12,
  padding: '8px 10px',
  color: 'var(--ink)',
} as const;

export const TOOLTIP_LABEL_STYLE = {
  color: 'var(--ink)',
  fontWeight: 600,
  marginBottom: 2,
} as const;

export const TOOLTIP_ITEM_STYLE = { color: 'var(--ink-2)' } as const;

export const CURSOR_FILL = { fill: 'var(--surface-2)' } as const;
