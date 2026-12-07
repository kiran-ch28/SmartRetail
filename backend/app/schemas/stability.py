"""Stability report and experiment response models."""

from __future__ import annotations

from typing import Literal

from .base import StrictModel
from .domain import ClusterId, StabilityVerdict


class ActivityBand(StrictModel):
    name: str
    label: str
    minFrequency: int
    maxFrequency: int | None
    customers: int


class ProtocolBand(StrictModel):
    name: str
    minFrequency: int
    maxFrequency: int | None


class StabilityProtocol(StrictModel):
    algorithm: str
    nClusters: int
    init: str
    nInit: int
    baseSeed: int
    features: list[str]
    transform: dict[str, str]
    scaling: str
    seedRepetitions: int
    bootstrapRepetitions: int
    subsampleRepetitions: int
    subsampleFractions: list[float]
    bandRepetitions: int
    activityBands: list[ProtocolBand]
    seedScheme: str


class StabilityThresholds(StrictModel):
    strongMeanAri: float
    acceptableMeanAri: float
    seedMeanAri: float
    minimumP05Ari: float
    minimumClusterJaccard: float


class StabilityCheckRecord(StrictModel):
    value: float
    threshold: float
    passed: bool


class PooledAssessment(StrictModel):
    experimentTypes: list[str]
    meanAri: float
    worstP05Ari: float
    minimumClusterMeanJaccard: float
    worstBandMeanAri: float


class RepetitionHealth(StrictModel):
    failed: int
    degraded: int
    recorded: int
    expected: int


class StabilityAssessment(StrictModel):
    verdict: StabilityVerdict
    failedChecks: list[str]
    checks: dict[str, StabilityCheckRecord]
    pooled: PooledAssessment
    repetitionHealth: RepetitionHealth


class StabilityDataset(StrictModel):
    referenceCustomers: int
    activityBandSizes: dict[str, int]


class StabilityReport(StrictModel):
    generatedAt: str
    protocolFingerprint: str
    dataset: StabilityDataset
    protocol: StabilityProtocol
    thresholds: StabilityThresholds
    assessment: StabilityAssessment
    runtimesSeconds: dict[str, float]
    notes: list[str]


class StabilitySummaryRow(StrictModel):
    experimentType: str
    label: str
    group: Literal["seed", "bootstrap", "subsample", "band"]
    expected: int
    recorded: int
    successful: int
    degraded: int
    failed: int
    meanAri: float
    medianAri: float
    stdAri: float
    minAri: float
    maxAri: float
    p05Ari: float
    p95Ari: float
    meanNmi: float
    medianNmi: float
    meanJaccard: float
    minJaccard: float
    meanSampleSize: float
    meanUniqueCustomers: float
    meanEvaluatedCustomers: float
    totalRuntimeSeconds: float


class StabilityExperiment(StrictModel):
    experimentType: str
    repetition: int
    seed: int
    sampleSize: int
    uniqueCustomers: int
    evaluatedCustomers: int
    status: Literal["ok", "degraded", "failed"]
    fittedClusters: int | None
    ari: float | None
    nmi: float | None
    meanJaccard: float | None
    minJaccard: float | None


class ClusterStabilityRow(StrictModel):
    experimentType: str
    cluster: ClusterId
    repetitions: int
    meanJaccard: float | None
    medianJaccard: float | None
    minJaccard: float | None
    meanOverlapShare: float | None
    referenceSize: int
    missingMatchRepetitions: int
    notEvaluatedRepetitions: int


class BandComposition(StrictModel):
    band: str
    label: str
    counts: list[int]


class StabilityBundle(StrictModel):
    report: StabilityReport
    summary: list[StabilitySummaryRow]
    experiments: list[StabilityExperiment]
    clusterStability: list[ClusterStabilityRow]
    bands: list[ActivityBand]
    bandComposition: list[BandComposition]
