"""Stability and business-content endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from ...schemas import Insight, MethodologyData, StabilityBundle
from ..dependencies import ServiceDep

router = APIRouter(tags=["evidence"])


@router.get("/stability", response_model=StabilityBundle)
def get_stability(service: ServiceDep) -> StabilityBundle:
    """The Phase 7 report, per-experiment agreement, cluster overlap and bands."""

    return service.catalog().stability


@router.get("/insights", response_model=list[Insight], response_model_exclude_none=True)
def get_insights(service: ServiceDep) -> list[Insight]:
    """Measured business observations with explicit interpretations and evidence."""

    return service.catalog().insights


@router.get("/methodology", response_model=MethodologyData)
def get_methodology(service: ServiceDep) -> MethodologyData:
    """Selected model, all 14 candidates, data-quality rules and stability protocol."""

    return service.catalog().methodology
