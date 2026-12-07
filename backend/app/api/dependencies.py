"""FastAPI dependency providers and reusable annotations."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from ..config import Settings
from ..services.catalog import AnalyticsService


def get_service(request: Request) -> AnalyticsService:
    return request.app.state.service  # type: ignore[no-any-return]


def get_settings(request: Request) -> Settings:
    return request.app.state.settings  # type: ignore[no-any-return]


ServiceDep = Annotated[AnalyticsService, Depends(get_service)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
