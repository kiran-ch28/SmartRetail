#!/usr/bin/env node
/**
 * Generates the frontend's local data fixtures from the real Phase 5–7 outputs.
 *
 * This script is build tooling, not application code: it reads the generated analytical
 * files under data/processed/, derives presentation-level aggregates (shares, cross-tabs,
 * insight statements), and writes typed JSON into src/data/fixtures/. Components never
 * parse CSV and never compute analytics; they only render what this provider serves.
 *
 * Run with: npm run fixtures
 */

import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const frontendRoot = path.resolve(here, '..');
const repoRoot = path.resolve(frontendRoot, '..');
const processed = path.join(repoRoot, 'data', 'processed');
const outDir = path.join(frontendRoot, 'src', 'data', 'fixtures');

const money = (value) =>
  `£${Number(value).toLocaleString('en-GB', { maximumFractionDigits: 0 })}`;
const amount = (value, digits = 2) =>
  Number(value).toLocaleString('en-GB', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
const pct = (value, digits = 1) => `${Number(value).toFixed(digits)}%`;

/** Minimal RFC-4180-ish parser: the project's CSVs quote free-text descriptions. */
function parseCsv(text) {
  const input = text.replace(/^\uFEFF/, '');
  const rows = [];
  let row = [];
  let field = '';
  let quoted = false;
  for (let index = 0; index < input.length; index += 1) {
    const char = input[index];
    if (quoted) {
      if (char === '"') {
        if (input[index + 1] === '"') {
          field += '"';
          index += 1;
        } else {
          quoted = false;
        }
      } else {
        field += char;
      }
    } else if (char === '"') {
      quoted = true;
    } else if (char === ',') {
      row.push(field);
      field = '';
    } else if (char === '\n') {
      row.push(field);
      field = '';
      rows.push(row);
      row = [];
    } else if (char !== '\r') {
      field += char;
    }
  }
  if (field.length > 0 || row.length > 0) {
    row.push(field);
    rows.push(row);
  }
  const nonEmpty = rows.filter((candidate) => candidate.some((cell) => cell !== ''));
  const [header, ...data] = nonEmpty;
  return data
    .filter((candidate) => candidate.length === header.length)
    .map((candidate) =>
      Object.fromEntries(header.map((name, index) => [name.trim(), candidate[index]])),
    );
}

const readCsv = async (name) => parseCsv(await readFile(path.join(processed, name), 'utf8'));
const readJson = async (name) =>
  JSON.parse(await readFile(path.join(processed, name), 'utf8'));
const sha256 = async (absolutePath) =>
  createHash('sha256').update(await readFile(absolutePath)).digest('hex');
const toNumber = (value) => {
  if (value === undefined || value === null || value === '') return null;
  const parsed = Number(value);
  return Number.isNaN(parsed) ? null : parsed;
};

const mean = (values) => values.reduce((sum, value) => sum + value, 0) / values.length;
const median = (values) => {
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 === 0
    ? (sorted[middle - 1] + sorted[middle]) / 2
    : sorted[middle];
};
const percentile = (values, fraction) => {
  const sorted = [...values].sort((a, b) => a - b);
  const position = (sorted.length - 1) * fraction;
  const lower = Math.floor(position);
  const upper = Math.ceil(position);
  if (lower === upper) return sorted[lower];
  return sorted[lower] + (sorted[upper] - sorted[lower]) * (position - lower);
};

const GROUP_LABELS = {
  seed: 'Random seed',
  bootstrap: 'Bootstrap',
  subsample_80: 'Subsample 80%',
  subsample_50: 'Subsample 50%',
  'activity_band:single_invoice': 'Band: 1 invoice',
  'activity_band:occasional_2_4': 'Band: 2–4 invoices',
  'activity_band:regular_5_14': 'Band: 5–14 invoices',
  'activity_band:frequent_15_plus': 'Band: 15+ invoices',
};

const groupOf = (experimentType) => {
  if (experimentType === 'seed' || experimentType === 'bootstrap') return experimentType;
  if (experimentType.startsWith('subsample_')) return 'subsample';
  return 'band';
};

const BAND_META = [
  {
    name: 'single_invoice',
    label: '1 invoice',
    minFrequency: 1,
    maxFrequency: 1,
    short: '1',
  },
  {
    name: 'occasional_2_4',
    label: '2–4 invoices',
    minFrequency: 2,
    maxFrequency: 4,
    short: '2–4',
  },
  {
    name: 'regular_5_14',
    label: '5–14 invoices',
    minFrequency: 5,
    maxFrequency: 14,
    short: '5–14',
  },
  {
    name: 'frequent_15_plus',
    label: '15+ invoices',
    minFrequency: 15,
    maxFrequency: null,
    short: '15+',
  },
];

const VERDICT_LABELS = {
  stable: 'Stable',
  stable_with_failed_repetitions: 'Stable, with failed repetitions',
  partially_stable: 'Partially stable',
  unstable: 'Unstable',
};

async function main() {
  const [
    rfmRows,
    clusteredRows,
    profileRows,
    experimentRows,
    summaryRows,
    clusterStabilityRows,
    stabilityExperimentRows,
    stabilityReport,
    selectedModel,
    qualityReport,
    manifest,
  ] = await Promise.all([
    readCsv('customer_rfm.csv'),
    readCsv('clustered_customers.csv'),
    readCsv('cluster_profiles.csv'),
    readCsv('clustering_experiments.csv'),
    readCsv('stability_summary.csv'),
    readCsv('cluster_stability.csv'),
    readCsv('stability_experiments.csv'),
    readJson('stability_report.json'),
    readJson('selected_model.json'),
    readJson('data_quality_report.json'),
    readJson('run_manifest.json'),
  ]);

  const sourceFiles = [
    'customer_rfm.csv',
    'clustered_customers.csv',
    'cluster_profiles.csv',
    'clustering_experiments.csv',
    'stability_summary.csv',
    'stability_experiments.csv',
    'cluster_stability.csv',
    'stability_cluster_details.csv',
  ];
  const rowCounts = {
    'customer_rfm.csv': rfmRows.length,
    'clustered_customers.csv': clusteredRows.length,
    'cluster_profiles.csv': profileRows.length,
    'clustering_experiments.csv': experimentRows.length,
    'stability_summary.csv': summaryRows.length,
    'stability_experiments.csv': stabilityExperimentRows.length,
    'cluster_stability.csv': clusterStabilityRows.length,
    'stability_cluster_details.csv': 840,
  };
  const sources = [];
  for (const file of sourceFiles) {
    sources.push({
      file: `data/processed/${file}`,
      rows: rowCounts[file] ?? null,
      sha256: await sha256(path.join(processed, file)),
    });
  }

  const clusterAssignments = new Map(
    clusteredRows.map((row) => [
      Number(row.CustomerID),
      {
        cluster: Number(row.cluster),
        segment: row.segment,
      },
    ]),
  );

  const customers = rfmRows.map((row) => {
    const customerId = Number(row.CustomerID);
    const assignment = clusterAssignments.get(customerId);
    if (!assignment) {
      throw new Error(`Customer ${customerId} has no Phase 6 cluster assignment.`);
    }
    return {
      customerId,
      recencyDays: Number(row.recency_days),
      frequency: Number(row.frequency),
      monetary: Number(row.monetary),
      lineItems: Number(row.line_items),
      firstPurchaseDate: row.first_purchase_date.slice(0, 10),
      lastPurchaseDate: row.last_purchase_date.slice(0, 10),
      cluster: assignment.cluster,
      segment: assignment.segment,
    };
  });

  const populations = {
    recency: customers.map((customer) => customer.recencyDays),
    frequency: customers.map((customer) => customer.frequency),
    monetary: customers.map((customer) => customer.monetary),
  };
  const totalRevenue = populations.monetary.reduce((sum, value) => sum + value, 0);
  const populationStats = Object.fromEntries(
    Object.entries(populations).map(([key, values]) => [
      key,
      {
        mean: Number(mean(values).toFixed(2)),
        median: Number(median(values).toFixed(2)),
        p25: Number(percentile(values, 0.25).toFixed(2)),
        p75: Number(percentile(values, 0.75).toFixed(2)),
      },
    ]),
  );

  const clusterStabilityFor = (cluster) => {
    const rows = clusterStabilityRows.filter(
      (row) =>
        Number(row.cluster) === cluster &&
        ['seed', 'bootstrap', 'subsample_80', 'subsample_50'].includes(row.experiment_type) &&
        toNumber(row.mean_jaccard) !== null,
    );
    const means = rows.map((row) => toNumber(row.mean_jaccard));
    const minima = rows.map((row) => toNumber(row.min_jaccard)).filter((value) => value !== null);
    return {
      meanJaccard: Number(mean(means).toFixed(4)),
      minJaccard: Number(Math.min(...minima).toFixed(4)),
    };
  };

  const segments = profileRows
    .map((row) => {
      const cluster = Number(row.cluster);
      const recencyMean = Number(row.recency_mean);
      const frequencyMean = Number(row.frequency_mean);
      const monetaryMean = Number(row.monetary_mean);
      const recencyDelta = recencyMean - populationStats.recency.mean;
      const characteristics = [
        `Recency averages ${amount(recencyMean, 1)} days, ${
          recencyDelta <= 0
            ? `${amount(Math.abs(recencyDelta), 1)} days more recent`
            : `${amount(recencyDelta, 1)} days less recent`
        } than the population average of ${amount(populationStats.recency.mean, 1)} days.`,
        `Frequency averages ${amount(frequencyMean)} invoices per customer, ${amount(
          frequencyMean / populationStats.frequency.mean,
        )}× the population average of ${amount(populationStats.frequency.mean)}.`,
        `Monetary averages ${money(monetaryMean)} per customer, ${amount(
          monetaryMean / populationStats.monetary.mean,
        )}× the population average of ${money(populationStats.monetary.mean)}.`,
      ];
      return {
        cluster,
        name: row.proposed_label,
        description: row.description,
        customers: Number(row.customers),
        sharePct: Number(row.share_pct),
        revenue: Number(row.monetary_total),
        revenueSharePct: Number(row.monetary_share_pct),
        recency: {
          mean: Number(row.recency_mean),
          median: Number(row.recency_median),
          p25: Number(row.recency_p25),
          p75: Number(row.recency_p75),
        },
        frequency: {
          mean: Number(row.frequency_mean),
          median: Number(row.frequency_median),
          p25: Number(row.frequency_p25),
          p75: Number(row.frequency_p75),
        },
        monetary: {
          mean: Number(row.monetary_mean),
          median: Number(row.monetary_median),
          p25: Number(row.monetary_p25),
          p75: Number(row.monetary_p75),
        },
        characteristics,
        stability: clusterStabilityFor(cluster),
      };
    })
    .sort((left, right) => left.cluster - right.cluster);

  const bands = BAND_META.map((band) => ({
    name: band.name,
    label: band.label,
    minFrequency: band.minFrequency,
    maxFrequency: band.maxFrequency,
    customers: customers.filter(
      (customer) =>
        customer.frequency >= band.minFrequency &&
        (band.maxFrequency === null || customer.frequency <= band.maxFrequency),
    ).length,
  }));

  const bandClusterCounts = Object.fromEntries(
    BAND_META.map((band) => [
      band.name,
      segments.map(
        (segment) =>
          customers.filter(
            (customer) =>
              customer.cluster === segment.cluster &&
              customer.frequency >= band.minFrequency &&
              (band.maxFrequency === null || customer.frequency <= band.maxFrequency),
          ).length,
      ),
    ]),
  );

  const summary = summaryRows.map((row) => {
    const experimentType = row.experiment_type;
    return {
      experimentType,
      label: GROUP_LABELS[experimentType] ?? experimentType,
      group: groupOf(experimentType),
      expected: Number(row.repetitions_expected),
      recorded: Number(row.repetitions_recorded),
      successful: Number(row.successful),
      degraded: Number(row.degraded),
      failed: Number(row.failed),
      meanAri: Number(row.mean_ari),
      medianAri: Number(row.median_ari),
      stdAri: Number(row.std_ari),
      minAri: Number(row.min_ari),
      maxAri: Number(row.max_ari),
      p05Ari: Number(row.p05_ari),
      p95Ari: Number(row.p95_ari),
      meanNmi: Number(row.mean_nmi),
      medianNmi: Number(row.median_nmi),
      meanJaccard: Number(row.mean_jaccard),
      minJaccard: Number(row.min_jaccard),
      meanSampleSize: Number(row.mean_sample_size),
      meanUniqueCustomers: Number(row.mean_unique_customers),
      meanEvaluatedCustomers: Number(row.mean_evaluated_customers),
      totalRuntimeSeconds: Number(row.total_runtime_seconds),
    };
  });

  const experiments = stabilityExperimentRows.map((row) => ({
    experimentType: row.experiment_type,
    repetition: Number(row.repetition),
    seed: Number(row.seed),
    sampleSize: Number(row.sample_size),
    uniqueCustomers: Number(row.unique_customers),
    evaluatedCustomers: Number(row.evaluated_customers),
    status: row.status,
    fittedClusters: toNumber(row.fitted_clusters),
    ari: toNumber(row.ari),
    nmi: toNumber(row.nmi),
    meanJaccard: toNumber(row.mean_jaccard),
    minJaccard: toNumber(row.min_jaccard),
  }));

  const clusterStability = clusterStabilityRows.map((row) => ({
    experimentType: row.experiment_type,
    cluster: Number(row.cluster),
    repetitions: Number(row.repetitions),
    meanJaccard: toNumber(row.mean_jaccard),
    medianJaccard: toNumber(row.median_jaccard),
    minJaccard: toNumber(row.min_jaccard),
    meanOverlapShare: toNumber(row.mean_overlap_share),
    referenceSize: Number(row.reference_size),
    missingMatchRepetitions: Number(row.missing_match_repetitions),
    notEvaluatedRepetitions: Number(row.not_evaluated_repetitions),
  }));

  const assessment = stabilityReport.assessment;
  const protocol = {
    algorithm: stabilityReport.protocol.algorithm,
    nClusters: stabilityReport.protocol.n_clusters,
    init: stabilityReport.protocol.init,
    nInit: stabilityReport.protocol.n_init,
    baseSeed: stabilityReport.protocol.base_seed,
    features: stabilityReport.protocol.features,
    transform: stabilityReport.protocol.transform,
    scaling: stabilityReport.protocol.scaling,
    seedRepetitions: stabilityReport.protocol.seed_repetitions,
    bootstrapRepetitions: stabilityReport.protocol.bootstrap_repetitions,
    subsampleRepetitions: stabilityReport.protocol.subsample_repetitions,
    subsampleFractions: stabilityReport.protocol.subsample_fractions,
    bandRepetitions: stabilityReport.protocol.band_repetitions,
    activityBands: stabilityReport.protocol.activity_bands.map((band) => ({
      name: band.name,
      minFrequency: band.min_frequency,
      maxFrequency: band.max_frequency,
    })),
    seedScheme: stabilityReport.protocol.seed_scheme,
  };
  const thresholds = {
    strongMeanAri: stabilityReport.thresholds.strong_mean_ari,
    acceptableMeanAri: stabilityReport.thresholds.acceptable_mean_ari,
    seedMeanAri: stabilityReport.thresholds.seed_mean_ari,
    minimumP05Ari: stabilityReport.thresholds.minimum_p05_ari,
    minimumClusterJaccard: stabilityReport.thresholds.minimum_cluster_jaccard,
  };
  const report = {
    generatedAt: stabilityReport.generated_at,
    protocolFingerprint: stabilityReport.protocol_fingerprint,
    dataset: {
      referenceCustomers: stabilityReport.dataset.reference_customers,
      activityBandSizes: stabilityReport.dataset.activity_band_sizes,
    },
    protocol,
    thresholds,
    assessment: {
      verdict: assessment.verdict,
      failedChecks: assessment.failed_checks,
      checks: assessment.checks,
      pooled: {
        experimentTypes: assessment.pooled.experiment_types,
        meanAri: assessment.pooled.mean_ari,
        worstP05Ari: assessment.pooled.worst_p05_ari,
        minimumClusterMeanJaccard: assessment.pooled.minimum_cluster_mean_jaccard,
        worstBandMeanAri: assessment.pooled.worst_band_mean_ari,
      },
      repetitionHealth: assessment.repetition_health,
    },
    runtimesSeconds: stabilityReport.runtimes_seconds,
    notes: stabilityReport.notes,
  };

  const singleInvoice = customers.filter((customer) => customer.frequency === 1);
  const singleInvoiceRevenue = singleInvoice.reduce(
    (sum, customer) => sum + customer.monetary,
    0,
  );
  const regularSummary = summary.find(
    (row) => row.experimentType === 'activity_band:regular_5_14',
  );
  const frequentSummary = summary.find(
    (row) => row.experimentType === 'activity_band:frequent_15_plus',
  );
  const frequentBand = bands.find((band) => band.name === 'frequent_15_plus');
  const highValue = segments.find((segment) => segment.cluster === 2);
  const lapsed = segments.find((segment) => segment.cluster === 1);
  const moderate = segments.find((segment) => segment.cluster === 0);

  const insights = [
    {
      id: 'revenue-concentration',
      category: 'revenue',
      severity: 'positive',
      title: 'Revenue is concentrated in the high-value segment',
      statement: `${highValue.name} holds ${highValue.customers.toLocaleString('en-GB')} customers (${pct(
        highValue.sharePct,
      )} of the base) and ${money(highValue.revenue)} of ${money(totalRevenue)} customer revenue (${pct(
        highValue.revenueSharePct,
      )}).`,
      interpretation:
        'A large share of revenue depends on a comparatively small group of customers, so changes in their behaviour move the total more than changes anywhere else. This is a reading of the measured shares, not a tested causal claim.',
      suggestedAction:
        'Treat this segment as the priority for retention monitoring. Any intervention should be evaluated against a comparison group before its effect is claimed.',
      evidence: [
        { label: 'Segment revenue and share', source: 'data/processed/cluster_profiles.csv' },
        { label: 'Customer-level monetary values', source: 'data/processed/customer_rfm.csv' },
      ],
    },
    {
      id: 'lapsed-segment',
      category: 'retention',
      severity: 'attention',
      title: 'One segment has not purchased for months',
      statement: `${lapsed.customers.toLocaleString('en-GB')} customers (${pct(
        lapsed.sharePct,
      )}) form the "${lapsed.name}" segment: mean recency ${amount(
        lapsed.recency.mean,
        1,
      )} days, median ${amount(lapsed.recency.median, 1)} days, against a population mean of ${amount(
        populationStats.recency.mean,
        1,
      )} days.`,
      interpretation:
        'The segment is defined by absence of recent activity. Whether these customers are genuinely lost or simply seasonal buyers is not established by RFM features alone.',
      suggestedAction:
        'Consider a separate reactivation experiment for this segment rather than mixing it into general campaigns.',
      evidence: [
        { label: 'Segment recency profile', source: 'data/processed/cluster_profiles.csv' },
        { label: 'Reference date 2011-12-10', source: 'docs/PROJECT_SPEC.md §7' },
      ],
    },
    {
      id: 'single-invoice',
      category: 'frequency',
      severity: 'attention',
      title: 'A third of customers have made exactly one purchase',
      statement: `${singleInvoice.length.toLocaleString('en-GB')} customers (${pct(
        (singleInvoice.length / customers.length) * 100,
      )}) have a frequency of exactly 1 invoice, contributing ${money(
        singleInvoiceRevenue,
      )} (${pct((singleInvoiceRevenue / totalRevenue) * 100)} of revenue).`,
      interpretation:
        'For these customers Frequency carries little information and Monetary equals a single basket. Segment membership is still measured, but repeat-purchase behaviour cannot be inferred from one observation.',
      suggestedAction:
        'Report single-purchase customers as a distinct behavioural group when interpreting segments, and avoid frequency-based claims about them.',
      evidence: [
        { label: 'Frequency distribution', source: 'data/processed/customer_rfm.csv' },
        { label: 'Band definition and size', source: 'data/processed/stability_report.json' },
      ],
    },
    {
      id: 'frequency-spread',
      category: 'frequency',
      severity: 'info',
      title: 'Purchase frequency separates the segments sharply',
      statement: `Mean frequency is ${amount(highValue.frequency.mean)} invoices in "${highValue.name}", ${amount(
        moderate.frequency.mean,
      )} in "${moderate.name}" and ${amount(lapsed.frequency.mean)} in "${lapsed.name}".`,
      interpretation:
        'Frequency is the most visibly separated dimension in the measured profiles, which is consistent with the scaler giving it substantial weight after the log transform.',
      evidence: [
        { label: 'Segment frequency profiles', source: 'data/processed/cluster_profiles.csv' },
        {
          label: 'Transformed feature skewness',
          source: 'data/processed/selected_model.json',
        },
      ],
    },
    {
      id: 'stability-result',
      category: 'stability',
      severity: 'positive',
      title: 'The segmentation reproduced across 280 repetitions',
      statement: `${assessment.repetition_health.recorded} of ${assessment.repetition_health.expected} repetitions completed with ${assessment.repetition_health.failed} failures and ${assessment.repetition_health.degraded} degraded fits. Pooled mean ARI is ${amount(
        assessment.pooled.mean_ari,
        4,
      )}, worst 5th-percentile ARI is ${amount(
        assessment.pooled.worst_p05_ari,
        4,
      )}, and the lowest mean per-cluster Jaccard is ${amount(
        assessment.pooled.minimum_cluster_mean_jaccard,
        4,
      )}. The verdict under the pre-registered thresholds is "${VERDICT_LABELS[assessment.verdict]}".`,
      interpretation:
        'Under thresholds fixed before the experiment ran, the same three-segment structure reappears across seeds, bootstrap samples and subsamples. That supports segment-level use of this partition; it does not show that the segments predict business outcomes.',
      evidence: [
        { label: 'Per-experiment agreement', source: 'data/processed/stability_summary.csv' },
        { label: 'Verdict and thresholds', source: 'data/processed/stability_report.json' },
        { label: 'Full protocol', source: 'docs/STABILITY_VERIFICATION.md' },
      ],
    },
    {
      id: 'band-sensitivity',
      category: 'stability',
      severity: 'attention',
      title: 'Agreement is weakest where segments are thinly represented',
      statement: `The 5–14 invoice band has mean ARI ${amount(
        regularSummary.meanAri,
        3,
      )} (minimum ${amount(regularSummary.minAri, 3)}) across ${regularSummary.recorded} repetitions. Inside that band, clusters 0 and 1 contain only ${bandClusterCounts.regular_5_14[0]} and ${bandClusterCounts.regular_5_14[1]} customers. The 15+ band has mean ARI ${amount(
        frequentSummary.meanAri,
        3,
      )}, but its ${frequentBand.customers} customers all belong to cluster 2, so no boundary exists there to reproduce.`,
      interpretation:
        'Lower agreement in the 5–14 band reflects small reference-cluster support inside the band rather than a broken global segment. The 15+ band result is degenerate and should not be quoted as evidence of stability.',
      suggestedAction:
        'When reporting segment stability by activity level, state the within-band segment counts alongside the agreement score.',
      evidence: [
        { label: 'Band agreement statistics', source: 'data/processed/stability_summary.csv' },
        { label: 'Per-cluster band overlap', source: 'data/processed/cluster_stability.csv' },
        { label: 'Band × cluster composition', source: 'data/processed/clustered_customers.csv' },
      ],
    },
    {
      id: 'stability-caveat',
      category: 'caveat',
      severity: 'info',
      title: 'Stability is not the same as business value',
      statement: `The verdict is based on ${Object.keys(assessment.checks).length} pre-registered checks covering seed agreement, pooled agreement, tail agreement, per-cluster overlap and band agreement.`,
      interpretation:
        'A stable segmentation is reproducible, not necessarily useful or predictive. No outcome such as revenue lift, churn reduction or campaign response has been measured in this project.',
      evidence: [
        { label: 'Assessment checks', source: 'data/processed/stability_report.json' },
        { label: 'Limitations', source: 'docs/STABILITY_VERIFICATION.md §13' },
      ],
    },
  ];

  const modelSelected = selectedModel.selected;
  const experiments14 = experimentRows.map((row) => {
    let sizes;
    try {
      sizes = JSON.parse(row.cluster_sizes);
    } catch {
      sizes = [];
    }
    if (!Array.isArray(sizes)) sizes = [];
    return {
      algorithm: row.algorithm,
      parameters: row.parameters,
      nClusters: Number(row.n_clusters),
      silhouette: Number(row.silhouette),
      daviesBouldin: Number(row.davies_bouldin),
      calinskiHarabasz: Number(row.calinski_harabasz),
      inertia: Number(row.inertia),
      runtimeSeconds: Number(row.runtime_seconds),
      clusterSizes: sizes,
      smallestShare: Number(row.smallest_share),
      eligible: String(row.eligible).toLowerCase() === 'true',
      meanRank: toNumber(row.mean_rank),
    };
  });

  const meta = {
    projectTitle: 'Stability-Verified Customer Segmentation for Retail Using Machine Learning',
    mode: 'local-demo',
    modeLabel: 'Local demo data · generated from Phase 5–7 outputs',
    generatedAt: new Date().toISOString(),
    appVersion: '0.1.0',
    dataset: {
      name: manifest.dataset ?? 'UCI Online Retail',
      id: 352,
      doi: 'https://doi.org/10.24432/C5BW33',
      licence: 'CC BY 4.0',
      referenceDate: '2011-12-10',
      transactionsIn: qualityReport.rows_in,
      transactionsKept: qualityReport.rows_out,
      customers: customers.length,
    },
    sources,
    runs: {
      modelGeneratedAt: selectedModel.generated_at,
      stabilityGeneratedAt: stabilityReport.generated_at,
      protocolFingerprint: stabilityReport.protocol_fingerprint,
    },
  };

  const dashboard = {
    customers: customers.length,
    segments: segments.length,
    totalRevenue: Number(totalRevenue.toFixed(2)),
    averageRevenue: Number(mean(populations.monetary).toFixed(2)),
    medianRevenue: Number(median(populations.monetary).toFixed(2)),
    algorithm: 'K-Means',
    clusters: 3,
    stability: {
      verdict: assessment.verdict,
      verdictLabel: VERDICT_LABELS[assessment.verdict],
      recorded: assessment.repetition_health.recorded,
      expected: assessment.repetition_health.expected,
      failed: assessment.repetition_health.failed,
      degraded: assessment.repetition_health.degraded,
      pooledMeanAri: assessment.pooled.mean_ari,
      worstP05Ari: assessment.pooled.worst_p05_ari,
      worstBandMeanAri: assessment.pooled.worst_band_mean_ari,
      minClusterMeanJaccard: assessment.pooled.minimum_cluster_mean_jaccard,
    },
    referenceDate: '2011-12-10',
    clusterSizes: segments.map((segment) => ({
      cluster: segment.cluster,
      name: segment.name,
      customers: segment.customers,
      sharePct: segment.sharePct,
      revenue: segment.revenue,
      revenueSharePct: segment.revenueSharePct,
    })),
    rfm: populationStats,
  };

  const methodology = {
    selectedModel: {
      generatedAt: selectedModel.generated_at,
      algorithm: modelSelected.algorithm,
      nClusters: modelSelected.n_clusters,
      randomState: selectedModel.random_state,
      parameters: modelSelected.parameters,
      metrics: {
        silhouette: modelSelected.metrics.silhouette,
        daviesBouldin: modelSelected.metrics.davies_bouldin,
        calinskiHarabasz: modelSelected.metrics.calinski_harabasz,
        inertia: modelSelected.metrics.inertia,
      },
      candidates: {
        algorithms: selectedModel.candidate_models.algorithms,
        kValues: selectedModel.candidate_models.k_values,
      },
      preprocessing: {
        transform: selectedModel.preprocessing.transform,
        scaling: selectedModel.preprocessing.scaling,
        skewnessBefore: selectedModel.preprocessing.skewness_before,
        skewnessAfter: selectedModel.preprocessing.skewness_after,
      },
    },
    experiments: experiments14,
    quality: {
      rowsIn: qualityReport.rows_in,
      rowsOut: qualityReport.rows_out,
      rowsRemoved: qualityReport.rows_removed,
      retainedSharePct: qualityReport.rows_retained_share_pct,
      reconciled: qualityReport.reconciled,
      rules: qualityReport.rules.map((rule) => ({
        name: rule.name,
        description: rule.description,
        action: rule.action,
        rowsViolating: rule.rows_violating,
        rowsRemoved: rule.rows_removed,
        rowsRemaining: rule.rows_remaining,
      })),
    },
    protocol,
    thresholds,
  };

  const bandComposition = BAND_META.map((band) => ({
    band: band.name,
    label: band.label,
    counts: bandClusterCounts[band.name],
  }));

  const stability = {
    report,
    summary,
    experiments,
    clusterStability,
    bands,
    bandComposition,
  };

  await mkdir(outDir, { recursive: true });
  const write = async (file, value, pretty = true) => {
    await writeFile(
      path.join(outDir, file),
      pretty ? `${JSON.stringify(value, null, 2)}\n` : `${JSON.stringify(value)}\n`,
      'utf8',
    );
  };
  await Promise.all([
    write('meta.json', meta),
    write('dashboard.json', dashboard),
    write('segments.json', segments),
    write('customers.json', customers, false),
    write('stability.json', stability),
    write('methodology.json', methodology),
    write('insights.json', insights),
  ]);

  const clusterMessage = Object.entries(bandClusterCounts)
    .map(([band, counts]) => `${band}=[${counts.join(', ')}]`)
    .join(' ');
  console.log(
    `Fixtures written to ${path.relative(repoRoot, outDir)}: ` +
      `${customers.length} customers, ${segments.length} segments, ` +
      `${experiments.length} stability repetitions, ${insights.length} insights.`,
  );
  console.log(`Band × cluster counts: ${clusterMessage}`);
  console.log(`Total customer revenue: ${money(totalRevenue)}`);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
