"""Operational health response (not part of the frontend data contract)."""

from __future__ import annotations

from typing import Literal

from .base import StrictModel


class HealthResponse(StrictModel):
    status: Literal["ok", "degraded"]
    service: str
    version: str
    artifactsLoaded: bool
    modelValidated: bool
    customers: int | None
    checks: dict[str, bool]
    detail: str | None = None
