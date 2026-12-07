"""Shared pytest fixtures."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_ROOT.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.config import Settings
from app.main import create_app


@pytest.fixture(scope="session")
def project_root() -> Path:
    return PROJECT_ROOT


@pytest.fixture(scope="session")
def settings() -> Settings:
    return Settings(
        project_root=PROJECT_ROOT,
        processed_dir=PROJECT_ROOT / "data" / "processed",
        model_path=PROJECT_ROOT / "ml" / "models" / "selected_model.joblib",
        cors_origins=("http://localhost:5173", "http://127.0.0.1:5173"),
    )


@pytest.fixture(scope="session")
def client(settings: Settings) -> TestClient:
    with TestClient(create_app(settings)) as test_client:
        yield test_client
