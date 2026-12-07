/**
 * Shared contracts for the SmartRetail data layer.
 *
 * Every field mirrors a measured value in the Phase 5–7 outputs. The local provider
 * serves generated fixtures; the Phase 8 API provider satisfies the same interfaces, so
 * no component changes when the data source changes.
 */

export type ClusterId = 0 | 1 | 2;

export type StabilityVerdict =
  | 'stable'
  | 'stable_with_failed_repetitions'
  | 'partially_stable'
  | 'unstable';

export interface RfmStat {
  mean: number | null;
  median: number | null;
  p25: number | null;
  p75: number | null;
}

export interface Segment {
  cluster: ClusterId;
  /** Phase 6 descriptive heuristic, not a validated business category. */
  name: string;
  description: string;
  customers: number;
  sharePct: number;
  revenue: number;
  revenueSharePct: number;
  recency: RfmStat;
  frequency: RfmStat;
  monetary: RfmStat;
  /** Measured statements comparing this segment with the whole population. */
  characteristics: string[];
  /** Mean per-cluster Jaccard across whole-population stability experiments. */
  stability: {
    meanJaccard: number | null;
    minJaccard: number | null;
  };
}

export interface ClusterSummary {
  cluster: ClusterId;
  name: string;
  customers: number;
  sharePct: number;
  revenue: number;
  revenueSharePct: number;
}

export interface DatasetSource {
  file: string;
  rows: number | null;
  sha256: string;
}

export interface DatasetMeta {
  projectTitle: string;
  mode: 'local-demo' | 'api';
  modeLabel: string;
  generatedAt: string;
  appVersion: string;
  dataset: {
    name: string;
    id: number;
    doi: string;
    licence: string;
    referenceDate: string;
    transactionsIn: number;
    transactionsKept: number;
    customers: number;
  };
  sources: DatasetSource[];
  runs: {
    modelGeneratedAt: string;
    stabilityGeneratedAt: string;
    protocolFingerprint: string;
  };
}

export interface StabilityHeadline {
  verdict: StabilityVerdict;
  verdictLabel: string;
  recorded: number;
  expected: number;
  failed: number;
  degraded: number;
  pooledMeanAri: number | null;
  worstP05Ari: number | null;
  worstBandMeanAri: number | null;
  minClusterMeanJaccard: number | null;
}

export interface DashboardSummary {
  customers: number;
  segments: number;
  totalRevenue: number;
  averageRevenue: number;
  medianRevenue: number;
  algorithm: string;
  clusters: number;
  stability: StabilityHeadline;
  referenceDate: string;
  clusterSizes: ClusterSummary[];
  rfm: {
    recency: RfmStat;
    frequency: RfmStat;
    monetary: RfmStat;
  };
}

export interface Customer {
  customerId: number;
  recencyDays: number;
  frequency: number;
  monetary: number;
  lineItems: number;
  firstPurchaseDate: string;
  lastPurchaseDate: string;
  cluster: ClusterId;
  segment: string;
}

export type CustomerSortKey = 'customerId' | 'recency' | 'frequency' | 'monetary';
export type SortDirection = 'asc' | 'desc';

export interface CustomerQuery {
  search?: string;
  cluster?: ClusterId | null;
  sortBy?: CustomerSortKey;
  sortDir?: SortDirection;
  page?: number;
  pageSize?: number;
}

export interface CustomerPage {
  items: Customer[];
  total: number;
  page: number;
  pageSize: number;
  pageCount: number;
}

export interface ActivityBand {
  name: string;
  label: string;
  minFrequency: number;
  maxFrequency: number | null;
  customers: number;
}

export interface StabilityThresholds {
  strongMeanAri: number;
  acceptableMeanAri: number;
  seedMeanAri: number;
  minimumP05Ari: number;
  minimumClusterJaccard: number;
}

export interface StabilityProtocol {
  algorithm: string;
  nClusters: number;
  init: string;
  nInit: number;
  baseSeed: number;
  features: string[];
  transform: Record<string, string>;
  scaling: string;
  seedRepetitions: number;
  bootstrapRepetitions: number;
  subsampleRepetitions: number;
  subsampleFractions: number[];
  bandRepetitions: number;
  activityBands: Array<{ name: string; minFrequency: number; maxFrequency: number | null }>;
  seedScheme: string;
}

export interface StabilityCheck {
  id: string;
  label: string;
  value: number;
  threshold: number;
  passed: boolean;
  /** True when lower values pass (for example "failed repetitions = 0"). */
  inverted?: boolean;
}

export interface StabilityReport {
  generatedAt: string;
  protocolFingerprint: string;
  dataset: {
    referenceCustomers: number;
    activityBandSizes: Record<string, number>;
  };
  protocol: StabilityProtocol;
  thresholds: StabilityThresholds;
  assessment: {
    verdict: StabilityVerdict;
    failedChecks: string[];
    checks: Record<string, { value: number; threshold: number; passed: boolean }>;
    pooled: {
      experimentTypes: string[];
      meanAri: number;
      worstP05Ari: number;
      minimumClusterMeanJaccard: number;
      worstBandMeanAri: number;
    };
    repetitionHealth: { failed: number; degraded: number; recorded: number; expected: number };
  };
  runtimesSeconds: Record<string, number>;
  notes: string[];
}

export interface StabilitySummaryRow {
  experimentType: string;
  label: string;
  group: 'seed' | 'bootstrap' | 'subsample' | 'band';
  expected: number;
  recorded: number;
  successful: number;
  degraded: number;
  failed: number;
  meanAri: number;
  medianAri: number;
  stdAri: number;
  minAri: number;
  maxAri: number;
  p05Ari: number;
  p95Ari: number;
  meanNmi: number;
  medianNmi: number;
  meanJaccard: number;
  minJaccard: number;
  meanSampleSize: number;
  meanUniqueCustomers: number;
  meanEvaluatedCustomers: number;
  totalRuntimeSeconds: number;
}

export interface StabilityExperiment {
  experimentType: string;
  repetition: number;
  seed: number;
  sampleSize: number;
  uniqueCustomers: number;
  evaluatedCustomers: number;
  status: 'ok' | 'degraded' | 'failed';
  fittedClusters: number | null;
  ari: number | null;
  nmi: number | null;
  meanJaccard: number | null;
  minJaccard: number | null;
}

export interface ClusterStabilityRow {
  experimentType: string;
  cluster: ClusterId;
  repetitions: number;
  meanJaccard: number | null;
  medianJaccard: number | null;
  minJaccard: number | null;
  meanOverlapShare: number | null;
  referenceSize: number;
  missingMatchRepetitions: number;
  notEvaluatedRepetitions: number;
}

export interface BandComposition {
  band: string;
  label: string;
  counts: number[];
}

export interface StabilityBundle {
  report: StabilityReport;
  summary: StabilitySummaryRow[];
  experiments: StabilityExperiment[];
  clusterStability: ClusterStabilityRow[];
  bands: ActivityBand[];
  bandComposition: BandComposition[];
}

export interface ExperimentRow {
  algorithm: string;
  parameters: string;
  nClusters: number;
  silhouette: number;
  daviesBouldin: number;
  calinskiHarabasz: number;
  inertia: number;
  runtimeSeconds: number;
  clusterSizes: number[];
  smallestShare: number;
  eligible: boolean;
  meanRank: number | null;
}

export interface QualityRule {
  name: string;
  description: string;
  action: string;
  rowsViolating: number;
  rowsRemoved: number;
  rowsRemaining: number;
}

export interface MethodologyData {
  selectedModel: {
    generatedAt: string;
    algorithm: string;
    nClusters: number;
    randomState: number;
    parameters: Record<string, string | number>;
    metrics: { silhouette: number; daviesBouldin: number; calinskiHarabasz: number; inertia: number };
    candidates: { algorithms: string[]; kValues: number[] };
    preprocessing: {
      transform: Record<string, string>;
      scaling: string;
      skewnessBefore: Record<string, number>;
      skewnessAfter: Record<string, number>;
    };
  };
  experiments: ExperimentRow[];
  quality: {
    rowsIn: number;
    rowsOut: number;
    rowsRemoved: number;
    retainedSharePct: number;
    reconciled: boolean;
    rules: QualityRule[];
  };
  protocol: StabilityProtocol;
  thresholds: StabilityThresholds;
}

export interface InsightEvidence {
  label: string;
  source: string;
}

export interface Insight {
  id: string;
  category: 'revenue' | 'retention' | 'frequency' | 'stability' | 'caveat';
  severity: 'positive' | 'attention' | 'info';
  title: string;
  /** A measured statement: every number here comes from a Phase 5–7 output. */
  statement: string;
  /** A reading of the measurement, explicitly marked as interpretation in the UI. */
  interpretation: string;
  suggestedAction?: string;
  evidence: InsightEvidence[];
}

export interface DataProvider {
  getMeta(): Promise<DatasetMeta>;
  getDashboardSummary(): Promise<DashboardSummary>;
  getSegments(): Promise<Segment[]>;
  getSegment(cluster: number): Promise<Segment | null>;
  getCustomers(query: CustomerQuery): Promise<CustomerPage>;
  getCustomer(customerId: number): Promise<Customer | null>;
  getStability(): Promise<StabilityBundle>;
  getInsights(): Promise<Insight[]>;
  getMethodology(): Promise<MethodologyData>;
}
