"""Business insight and methodology response models."""

from __future__ import annotations

from typing import Literal

from .base import StrictModel
from .stability import StabilityProtocol, StabilityThresholds


class InsightEvidence(StrictModel):
    label: str
    source: str


class Insight(StrictModel):
    id: str
    category: Literal["revenue", "retention", "frequency", "stability", "caveat"]
    severity: Literal["positive", "attention", "info"]
    title: str
    statement: str
    interpretation: str
    suggestedAction: str | None = None
    evidence: list[InsightEvidence]


class SelectedModelMetrics(StrictModel):
    silhouette: float
    daviesBouldin: float
    calinskiHarabasz: float


class SelectedModelCandidates(StrictModel):
    algorithms: list[str]
    kValues: list[int]


class Preprocessing(StrictModel):
    transform: dict[str, str]
    scaling: str
    skewnessBefore: dict[str, float]
    skewnessAfter: dict[str, float]


class SelectedModel(StrictModel):
    generatedAt: str
    algorithm: str
    nClusters: int
    randomState: int
    parameters: dict[str, str | int | float]
    metrics: SelectedModelMetrics
    candidates: SelectedModelCandidates
    preprocessing: Preprocessing


class ExperimentRow(StrictModel):
    algorithm: str
    parameters: str
    nClusters: int
    silhouette: float
    daviesBouldin: float
    calinskiHarabasz: float
    inertia: float
    runtimeSeconds: float
    clusterSizes: list[int]
    smallestShare: float
    eligible: bool
    meanRank: float | None


class QualityRule(StrictModel):
    name: str
    description: str
    action: str
    rowsViolating: int
    rowsRemoved: int
    rowsRemaining: int


class QualitySummary(StrictModel):
    rowsIn: int
    rowsOut: int
    rowsRemoved: int
    retainedSharePct: float
    reconciled: bool
    rules: list[QualityRule]


class MethodologyData(StrictModel):
    selectedModel: SelectedModel
    experiments: list[ExperimentRow]
    quality: QualitySummary
    protocol: StabilityProtocol
    thresholds: StabilityThresholds
