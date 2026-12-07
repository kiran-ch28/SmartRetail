"""SmartRetail read-only API.

Run from the repository root:

    .venv/Scripts/python.exe -m uvicorn app.main:app --app-dir backend --reload

The application exposes the nine data operations expected by
``frontend/src/data/apiProvider.ts`` under ``/api/v1``, plus a health check.
It never writes artifacts, trains models or exposes a prediction endpoint.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api.routes import catalog, customers, health, insights
from .config import Settings
from .errors import ArtifactError
from .repositories.artifacts import ArtifactRepository
from .services.catalog import AnalyticsService

logger = logging.getLogger("smartretail.api")


def _configure_logging() -> None:
    if not logging.getLogger().handlers:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        )


def create_app(settings: Settings | None = None) -> FastAPI:
    _configure_logging()
    resolved = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        repository = ArtifactRepository(resolved)
        service = AnalyticsService(repository, resolved)
        application.state.settings = resolved
        application.state.repository = repository
        application.state.service = service
        logger.info("Starting SmartRetail API %s", resolved.app_version)
        try:
            catalog_data = service.catalog()
            logger.info(
                "Artifacts ready: %d customers, %d sources, model assignments validated",
                len(catalog_data.customers),
                len(catalog_data.meta.sources),
            )
        except ArtifactError as exc:
            # Keep the process alive so /health can explain the degradation safely.
            logger.error("Artifact preload failed: %s", exc)
        yield
        logger.info("Stopping SmartRetail API")

    application = FastAPI(
        title="SmartRetail Segmentation API",
        version=resolved.app_version,
        description=(
            "Read-only access to the Phase 5-7 customer segmentation, stability evidence "
            "and methodology outputs."
        ),
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(resolved.cors_origins),
        allow_credentials=False,
        allow_methods=["GET"],
        allow_headers=["Accept", "Content-Type"],
    )

    @application.exception_handler(ArtifactError)
    async def artifact_error_handler(
        request: Request, exc: ArtifactError
    ) -> JSONResponse:
        logger.error("Artifact error serving %s: %s", request.url.path, exc)
        return JSONResponse(status_code=503, content={"detail": str(exc)})

    @application.exception_handler(Exception)
    async def unexpected_error_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.exception("Unhandled error serving %s", request.url.path)
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected server error occurred."},
        )

    application.include_router(catalog.router, prefix=resolved.api_prefix)
    application.include_router(customers.router, prefix=resolved.api_prefix)
    application.include_router(insights.router, prefix=resolved.api_prefix)
    application.include_router(health.router, prefix=resolved.api_prefix)
    return application


app = create_app()
