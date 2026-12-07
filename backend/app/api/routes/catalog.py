"""Metadata, dashboard and segment endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path

from ...schemas import DashboardSummary, DatasetMeta, Segment
from ..dependencies import ServiceDep

router = APIRouter(tags=["catalogue"])


@router.get("/meta", response_model=DatasetMeta)
def get_meta(service: ServiceDep) -> DatasetMeta:
    """Dataset identity, run provenance and source-artifact hashes."""

    return service.catalog().meta


@router.get("/dashboard", response_model=DashboardSummary)
def get_dashboard(service: ServiceDep) -> DashboardSummary:
    """Headline KPIs, population RFM distribution and segment sizes."""

    return service.catalog().dashboard


@router.get("/segments", response_model=list[Segment])
def get_segments(service: ServiceDep) -> list[Segment]:
    """The three measured Phase 6 segments, ordered by cluster identifier."""

    return service.catalog().segments


@router.get("/segments/{cluster}", response_model=Segment)
def get_segment(
    cluster: Annotated[
        int, Path(ge=0, le=2, description="Cluster identifier (0, 1 or 2).")
    ],
    service: ServiceDep,
) -> Segment:
    """One segment profile, including measured RFM quartiles and stability overlap."""

    for segment in service.catalog().segments:
        if int(segment.cluster) == cluster:
            return segment
    raise HTTPException(status_code=404, detail=f"Segment {cluster} was not found.")
