import { describe, expect, it } from 'vitest';
import customersJson from './fixtures/customers.json';
import dashboardJson from './fixtures/dashboard.json';
import insightsJson from './fixtures/insights.json';
import metaJson from './fixtures/meta.json';
import methodologyJson from './fixtures/methodology.json';
import segmentsJson from './fixtures/segments.json';
import stabilityJson from './fixtures/stability.json';
import { localProvider } from './localProvider';
import type {
  Customer,
  DashboardSummary,
  DatasetMeta,
  Insight,
  MethodologyData,
  Segment,
  StabilityBundle,
} from './types';

const customers = customersJson as unknown as Customer[];
const dashboard = dashboardJson as unknown as DashboardSummary;
const insights = insightsJson as unknown as Insight[];
const meta = metaJson as unknown as DatasetMeta;
const methodology = methodologyJson as unknown as MethodologyData;
const segments = segmentsJson as unknown as Segment[];
const stability = stabilityJson as unknown as StabilityBundle;

const median = (values: number[]): number => {
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  if (sorted.length % 2 === 0) {
    return ((sorted[middle - 1] ?? 0) + (sorted[middle] ?? 0)) / 2;
  }
  return sorted[middle] ?? 0;
};

describe('dashboard fixtures', () => {
  it('match the recorded customer count and revenue', () => {
    expect(customers).toHaveLength(4_338);
    expect(dashboard.customers).toBe(customers.length);
    expect(meta.dataset.customers).toBe(customers.length);
    const revenue = customers.reduce((sum, row) => sum + row.monetary, 0);
    expect(dashboard.totalRevenue).toBeCloseTo(revenue, 2);
  });

  it('derive average and median revenue from the customer records', () => {
    const revenue = customers.map((row) => row.monetary);
    expect(dashboard.averageRevenue).toBeCloseTo(
      revenue.reduce((sum, value) => sum + value, 0) / revenue.length,
      2,
    );
    expect(dashboard.medianRevenue).toBeCloseTo(median(revenue), 2);
  });

  it('have three segments whose sizes and shares reconcile', () => {
    expect(dashboard.segments).toBe(3);
    expect(segments.map((segment) => segment.cluster)).toEqual([0, 1, 2]);
    expect(segments.reduce((sum, segment) => sum + segment.customers, 0)).toBe(4_338);
    expect(segments.reduce((sum, segment) => sum + segment.sharePct, 0)).toBeCloseTo(100, 1);
    expect(dashboard.clusterSizes.map((cluster) => cluster.customers)).toEqual(
      segments.map((segment) => segment.customers),
    );
  });

  it('reconcile segment revenue with total customer revenue', () => {
    const segmentRevenue = segments.reduce((sum, segment) => sum + segment.revenue, 0);
    expect(segmentRevenue).toBeCloseTo(dashboard.totalRevenue, 2);
    expect(segments.reduce((sum, segment) => sum + segment.revenueSharePct, 0)).toBeCloseTo(
      100,
      1,
    );
  });

  it('carry the measured stability headline', () => {
    expect(dashboard.stability.verdict).toBe('stable');
    expect(dashboard.stability.recorded).toBe(280);
    expect(dashboard.stability.expected).toBe(280);
    expect(dashboard.stability.failed).toBe(0);
    expect(dashboard.stability.pooledMeanAri).toBeGreaterThan(0.9);
  });
});

describe('stability fixtures', () => {
  it('contain every recorded repetition and group', () => {
    expect(stability.experiments).toHaveLength(280);
    expect(stability.summary).toHaveLength(8);
    expect(stability.clusterStability).toHaveLength(24);
    expect(stability.summary.reduce((sum, row) => sum + row.recorded, 0)).toBe(280);
    expect(stability.summary.reduce((sum, row) => sum + row.expected, 0)).toBe(280);
    expect(stability.experiments.every((row) => row.status === 'ok')).toBe(true);
  });

  it('pass every pre-registered check under the recorded verdict', () => {
    expect(stability.report.assessment.verdict).toBe('stable');
    expect(stability.report.assessment.failedChecks).toEqual([]);
    const checks = Object.values(stability.report.assessment.checks);
    expect(checks.length).toBeGreaterThanOrEqual(5);
    expect(checks.every((check) => check.passed)).toBe(true);
  });

  it('report the measured agreement values, not rounded-up ones', () => {
    expect(stability.report.assessment.pooled.meanAri).toBeGreaterThan(0.95);
    expect(stability.report.assessment.pooled.meanAri).toBeLessThan(1);
    expect(stability.report.assessment.pooled.minimumClusterMeanJaccard).toBeGreaterThan(0.9);
    expect(stability.report.assessment.pooled.worstBandMeanAri).toBeGreaterThan(0.9);
  });

  it('record absent clusters as not evaluated rather than as zero overlap', () => {
    const absent = stability.clusterStability.filter((row) => row.meanJaccard === null);
    expect(absent.length).toBeGreaterThan(0);
    for (const row of absent) {
      expect(row.notEvaluatedRepetitions).toBe(row.repetitions);
    }
  });

  it('match the band × cluster composition to the customer records', () => {
    for (const band of stability.bandComposition) {
      const bandMeta = stability.bands.find((entry) => entry.name === band.band);
      expect(bandMeta).toBeDefined();
      if (!bandMeta) continue;
      const matching = customers.filter(
        (row) =>
          row.frequency >= bandMeta.minFrequency &&
          (bandMeta.maxFrequency === null || row.frequency <= bandMeta.maxFrequency),
      );
      expect(band.counts.reduce((sum, count) => sum + count, 0)).toBe(matching.length);
      expect(bandMeta.customers).toBe(matching.length);
      band.counts.forEach((count, cluster) => {
        expect(count).toBe(matching.filter((row) => row.cluster === cluster).length);
      });
    }
    expect(stability.bandComposition.reduce((sum, band) => sum + band.counts.reduce((a, b) => a + b, 0), 0)).toBe(
      4_338,
    );
  });

  it('use a 15+ band that contains only one cluster, as documented', () => {
    const frequent = stability.bandComposition.find((band) => band.band === 'frequent_15_plus');
    expect(frequent).toBeDefined();
    expect(frequent?.counts).toEqual([0, 0, 190]);
  });
});

describe('methodology fixtures', () => {
  it('retain all candidate configurations and the selected model', () => {
    expect(methodology.experiments).toHaveLength(14);
    const selected = methodology.experiments.filter(
      (row) => row.algorithm === 'kmeans' && row.nClusters === 3,
    );
    expect(selected).toHaveLength(1);
    expect(selected[0]?.eligible).toBe(true);
  });

  it('reconcile the exclusion counts', () => {
    expect(methodology.quality.rowsIn - methodology.quality.rowsOut).toBe(
      methodology.quality.rowsRemoved,
    );
    expect(methodology.quality.reconciled).toBe(true);
    expect(methodology.quality.rowsIn).toBe(541_909);
    expect(methodology.quality.rowsOut).toBe(392_692);
  });

  it('carry the same stability protocol as the report', () => {
    expect(methodology.protocol.nClusters).toBe(3);
    expect(methodology.protocol.seedRepetitions).toBe(10);
    expect(methodology.protocol.bootstrapRepetitions).toBe(50);
    expect(methodology.protocol.subsampleFractions).toEqual([0.8, 0.5]);
    expect(methodology.protocol.bandRepetitions).toBe(30);
  });
});

describe('insight fixtures', () => {
  it('cite evidence and numeric measurements for every insight', () => {
    expect(insights.length).toBeGreaterThanOrEqual(6);
    for (const insight of insights) {
      expect(insight.evidence.length).toBeGreaterThan(0);
      expect(insight.statement).toMatch(/\d/);
      expect(insight.interpretation.length).toBeGreaterThan(40);
      for (const evidence of insight.evidence) {
        expect(evidence.source).toMatch(/^(data\/processed\/|docs\/)/);
      }
    }
  });

  it('label suggested actions separately from measured statements', () => {
    const withAction = insights.filter((insight) => insight.suggestedAction);
    expect(withAction.length).toBeGreaterThan(0);
    expect(insights.every((insight) => !insight.statement.toLowerCase().includes('recommend'))).toBe(
      true,
    );
  });
});

describe('local provider contract', () => {
  it('serves the dashboard headline', async () => {
    const summary = await localProvider.getDashboardSummary();
    expect(summary.customers).toBe(4_338);
    expect(summary.segments).toBe(3);
  });

  it('paginates and filters customer records', async () => {
    const page = await localProvider.getCustomers({ page: 1, pageSize: 25 });
    expect(page.items).toHaveLength(25);
    expect(page.total).toBe(4_338);
    expect(page.pageCount).toBe(Math.ceil(4_338 / 25));

    const filtered = await localProvider.getCustomers({ search: '12346', page: 1, pageSize: 25 });
    expect(filtered.total).toBe(1);
    expect(filtered.items[0]?.customerId).toBe(12346);

    const clusterTwo = await localProvider.getCustomers({ cluster: 2, page: 1, pageSize: 5000 });
    expect(clusterTwo.total).toBe(1_320);
    expect(clusterTwo.items.every((row) => row.cluster === 2)).toBe(true);
  });

  it('returns a single segment and a single customer', async () => {
    const segment = await localProvider.getSegment(2);
    expect(segment?.name).toBe('recent frequent high-value');
    expect(await localProvider.getSegment(9)).toBeNull();

    const customer = await localProvider.getCustomer(12346);
    expect(customer?.monetary).toBeCloseTo(77183.6, 1);
    expect(await localProvider.getCustomer(1)).toBeNull();
  });

  it('serves the complete stability bundle and insights', async () => {
    const bundle = await localProvider.getStability();
    expect(bundle.experiments).toHaveLength(280);
    expect(bundle.report.protocolFingerprint).toMatch(/^[a-f0-9]{16}$/);
    expect((await localProvider.getInsights()).length).toBe(insights.length);
    expect((await localProvider.getMeta()).dataset.customers).toBe(4_338);
    expect((await localProvider.getMethodology()).experiments).toHaveLength(14);
  });
});
