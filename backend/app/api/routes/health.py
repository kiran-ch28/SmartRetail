"""Operational health endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Response

from ...errors import ArtifactError
from ...schemas import HealthResponse
from ..dependencies import ServiceDep, SettingsDep

router = APIRouter(tags=["operations"])


@router.get(
    "/health",
    response_model=HealthResponse,
    responses={503: {"model": HealthResponse, "description": "Artifacts unavailable"}},
)
def get_health(
    response: Response,
    service: ServiceDep,
    settings: SettingsDep,
) -> HealthResponse:
    """Report whether processed artifacts and the saved model are ready to serve."""

    try:
        catalog = service.catalog()
    except ArtifactError as exc:
        response.status_code = 503
        return HealthResponse(
            status="degraded",
            service="smartretail-api",
            version=settings.app_version,
            artifactsLoaded=False,
            modelValidated=False,
            customers=None,
            checks={
                "artifacts": False,
                "modelAssignments": False,
                "reconciliation": False,
            },
            detail=str(exc),
        )

    return HealthResponse(
        status="ok",
        service="smartretail-api",
        version=settings.app_version,
        artifactsLoaded=True,
        modelValidated=True,
        customers=len(catalog.customers),
        checks={
            "artifacts": True,
            "modelAssignments": True,
            "reconciliation": True,
        },
    )
