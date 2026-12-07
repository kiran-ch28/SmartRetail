import type { StabilityCheck, StabilityReport } from '../data/types';

/**
 * Turns the recorded assessment into display rows. Thresholds are never recalculated in the
 * browser: values come from stability_report.json and are only labelled here.
 */

interface CheckDefinition {
  id: string;
  label: string;
  explanation: string;
  inverted?: boolean;
}

const DEFINITIONS: CheckDefinition[] = [
  {
    id: 'seed_mean_ari',
    label: 'Seed mean ARI',
    explanation:
      'Average agreement between the reference partition and ten K-Means fits started from different random seeds.',
  },
  {
    id: 'pooled_mean_ari',
    label: 'Pooled mean ARI',
    explanation:
      'Average agreement across the 150 bootstrap and subsample repetitions, against the reference partition.',
  },
  {
    id: 'pooled_p05_ari',
    label: 'Worst 5th-percentile ARI',
    explanation:
      'The 5th percentile of ARI across pooled resampling repetitions; guards against a good mean hiding weak runs.',
  },
  {
    id: 'minimum_cluster_jaccard',
    label: 'Minimum mean per-cluster Jaccard',
    explanation:
      'The weakest segment’s average overlap with its matched reference segment across resampling repetitions.',
  },
  {
    id: 'worst_activity_band_mean_ari',
    label: 'Worst activity-band mean ARI',
    explanation:
      'The lowest mean agreement among the four activity bands, so a pooled result cannot hide an unstable band.',
  },
  {
    id: 'no_failed_repetitions',
    label: 'Failed repetitions',
    explanation:
      'Repetitions that raised an error. Failures are defects to explain, not results to average away.',
    inverted: true,
  },
];

export function buildChecks(report: StabilityReport): StabilityCheck[] {
  return DEFINITIONS.flatMap((definition) => {
    const recorded = report.assessment.checks[definition.id];
    if (!recorded) return [];
    return [
      {
        id: definition.id,
        label: definition.label,
        value: recorded.value,
        threshold: recorded.threshold,
        passed: recorded.passed,
        inverted: definition.inverted,
      },
    ];
  });
}

export function checkExplanation(id: string): string {
  return DEFINITIONS.find((definition) => definition.id === id)?.explanation ?? '';
}

export function withinBandNote(): string {
  return 'Bands are scored by refitting the pipeline on bootstrap samples of the full population, then measuring agreement only among the band’s customers.';
}
