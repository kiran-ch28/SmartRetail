import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import segmentsJson from '../../data/fixtures/segments.json';
import type { Segment } from '../../data/types';
import { Badge } from './Badge';
import { KpiCard } from './KpiCard';
import { SegmentCard } from '../segments/SegmentCard';

const segments = segmentsJson as unknown as Segment[];

describe('shared UI rendering', () => {
  it('renders a KPI label, value and hint', () => {
    const markup = renderToStaticMarkup(
      <KpiCard label="Total customers" value="4,338" hint="Retained customers" />,
    );
    expect(markup).toContain('Total customers');
    expect(markup).toContain('4,338');
    expect(markup).toContain('Retained customers');
  });

  it('renders badge content with its semantic text', () => {
    const markup = renderToStaticMarkup(<Badge tone="positive">Stable</Badge>);
    expect(markup).toContain('Stable');
    expect(markup).toContain('bg-positive-soft');
  });

  it('renders a segment card from measured fixture values', () => {
    const segment = segments[2];
    expect(segment).toBeDefined();
    if (!segment) return;
    const markup = renderToStaticMarkup(
      <MemoryRouter>
        <SegmentCard segment={segment} />
      </MemoryRouter>,
    );
    expect(markup).toContain(segment.name);
    expect(markup).toContain('1,320');
    expect(markup).toContain('View segment detail');
    expect(markup).toContain(`/segments/${segment.cluster}`);
  });
});
