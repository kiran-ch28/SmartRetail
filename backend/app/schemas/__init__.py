"""Pydantic response contracts mirroring frontend/src/data/types.ts."""

from .content import Insight, MethodologyData
from .customers import Customer, CustomerPage
from .domain import (
    ClusterSummary,
    DashboardSummary,
    DatasetMeta,
    DatasetSource,
    RfmStat,
    Segment,
    StabilityHeadline,
)
from .health import HealthResponse
from .stability import (
    ActivityBand,
    BandComposition,
    ClusterStabilityRow,
    StabilityBundle,
    StabilityCheckRecord,
    StabilityExperiment,
    StabilityProtocol,
    StabilityReport,
    StabilitySummaryRow,
    StabilityThresholds,
)

__all__ = [
    "ActivityBand",
    "BandComposition",
    "ClusterStabilityRow",
    "ClusterSummary",
    "Customer",
    "CustomerPage",
    "DashboardSummary",
    "DatasetMeta",
    "DatasetSource",
    "HealthResponse",
    "Insight",
    "MethodologyData",
    "RfmStat",
    "Segment",
    "StabilityBundle",
    "StabilityCheckRecord",
    "StabilityExperiment",
    "StabilityHeadline",
    "StabilityProtocol",
    "StabilityReport",
    "StabilitySummaryRow",
    "StabilityThresholds",
]
