import { describe, expect, it } from 'vitest';
import stabilityJson from '../data/fixtures/stability.json';
import type { StabilityBundle } from '../data/types';
import { buildChecks, checkExplanation } from './stability';

const stability = stabilityJson as unknown as StabilityBundle;
const report = stability.report;

describe('buildChecks', () => {
  it('labels every recorded assessment check', () => {
    const checks = buildChecks(report);
    expect(checks).toHaveLength(Object.keys(report.assessment.checks).length);
    expect(checks.map((check) => check.id)).toContain('pooled_mean_ari');
    expect(checks.map((check) => check.id)).toContain('minimum_cluster_jaccard');
    expect(checks.map((check) => check.id)).toContain('no_failed_repetitions');
  });

  it('carries the recorded values and thresholds without recomputation', () => {
    const checks = buildChecks(report);
    const pooled = checks.find((check) => check.id === 'pooled_mean_ari');
    expect(pooled?.value).toBe(report.assessment.checks.pooled_mean_ari?.value);
    expect(pooled?.threshold).toBe(report.assessment.checks.pooled_mean_ari?.threshold);
    expect(pooled?.passed).toBe(true);
  });

  it('marks the failure-count check as inverted', () => {
    const failed = buildChecks(report).find((check) => check.id === 'no_failed_repetitions');
    expect(failed?.inverted).toBe(true);
    expect(failed?.value).toBe(0);
  });

  it('provides an explanation for each check and none for unknown ids', () => {
    for (const check of buildChecks(report)) {
      expect(checkExplanation(check.id).length).toBeGreaterThan(20);
    }
    expect(checkExplanation('not_a_check')).toBe('');
  });
});
