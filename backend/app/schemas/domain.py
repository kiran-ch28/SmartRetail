"""Metadata, dashboard and segment response models."""

from __future__ import annotations

from typing import Literal

from .base import StrictModel

ClusterId = Literal[0, 1, 2]
StabilityVerdict = Literal[
    "stable",
    "stable_with_failed_repetitions",
    "partially_stable",
    "unstable",
]


class RfmStat(StrictModel):
    mean: float | None
    median: float | None
    p25: float | None
    p75: float | None


class Segment(StrictModel):
    cluster: ClusterId
    name: str
    description: str
    customers: int
    sharePct: float
    revenue: float
    revenueSharePct: float
    recency: RfmStat
    frequency: RfmStat
    monetary: RfmStat
    characteristics: list[str]
    stability: SegmentStability


class SegmentStability(StrictModel):
    meanJaccard: float | None
    minJaccard: float | None


class ClusterSummary(StrictModel):
    cluster: ClusterId
    name: str
    customers: int
    sharePct: float
    revenue: float
    revenueSharePct: float


class DatasetSource(StrictModel):
    file: str
    rows: int | None
    sha256: str


class DatasetInfo(StrictModel):
    name: str
    id: int
    doi: str
    licence: str
    referenceDate: str
    transactionsIn: int
    transactionsKept: int
    customers: int


class RunInfo(StrictModel):
    modelGeneratedAt: str
    stabilityGeneratedAt: str
    protocolFingerprint: str


class DatasetMeta(StrictModel):
    projectTitle: str
    mode: Literal["api"]
    modeLabel: str
    generatedAt: str
    appVersion: str
    dataset: DatasetInfo
    sources: list[DatasetSource]
    runs: RunInfo


class StabilityHeadline(StrictModel):
    verdict: StabilityVerdict
    verdictLabel: str
    recorded: int
    expected: int
    failed: int
    degraded: int
    pooledMeanAri: float | None
    worstP05Ari: float | None
    worstBandMeanAri: float | None
    minClusterMeanJaccard: float | None


class DashboardRfm(StrictModel):
    recency: RfmStat
    frequency: RfmStat
    monetary: RfmStat


class DashboardSummary(StrictModel):
    customers: int
    segments: int
    totalRevenue: float
    averageRevenue: float
    medianRevenue: float
    algorithm: str
    clusters: int
    stability: StabilityHeadline
    referenceDate: str
    clusterSizes: list[ClusterSummary]
    rfm: DashboardRfm
