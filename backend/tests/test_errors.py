"""Validation, availability, CORS and cache-invalidation tests."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from app.config import Settings
from app.main import create_app
from app.repositories.artifacts import CSV_ARTIFACTS, JSON_ARTIFACTS, MODEL_FILENAME
from fastapi.testclient import TestClient


def test_invalid_customer_parameters_return_422(client: TestClient) -> None:
    for params in (
        {"page": 0},
        {"pageSize": 0},
        {"pageSize": 201},
        {"cluster": 3},
        {"cluster": "x"},
        {"sortBy": "unknown"},
        {"sortDir": "sideways"},
    ):
        response = client.get("/api/v1/customers", params=params)
        assert response.status_code == 422, params
        assert "detail" in response.json()


def test_invalid_segment_identifier_returns_422(client: TestClient) -> None:
    assert client.get("/api/v1/segments/3").status_code == 422
    assert client.get("/api/v1/segments/not-a-number").status_code == 422


def test_write_methods_are_not_supported(client: TestClient) -> None:
    response = client.post("/api/v1/customers", json={})
    assert response.status_code == 405


def test_unknown_path_returns_404(client: TestClient) -> None:
    assert client.get("/api/v1/nope").status_code == 404


def test_cors_allows_frontend_origin(client: TestClient) -> None:
    preflight = client.options(
        "/api/v1/dashboard",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers["access-control-allow-origin"] == "http://localhost:5173"

    response = client.get(
        "/api/v1/dashboard", headers={"Origin": "http://localhost:5173"}
    )
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def _copy_artifacts(source: Path, destination: Path, project_root: Path) -> Path:
    destination.mkdir(parents=True, exist_ok=True)
    for name in (*CSV_ARTIFACTS, *JSON_ARTIFACTS):
        shutil.copy2(source / name, destination / name)
    model_copy = destination / MODEL_FILENAME
    shutil.copy2(project_root / "ml" / "models" / MODEL_FILENAME, model_copy)
    return model_copy


def _temp_settings(project_root: Path, processed: Path, model: Path) -> Settings:
    return Settings(
        project_root=project_root,
        processed_dir=processed,
        model_path=model,
        cors_origins=("http://localhost:5173",),
    )


def test_missing_artifact_degrades_health_without_leaking_paths(
    project_root: Path, tmp_path: Path
) -> None:
    processed = tmp_path / "processed"
    model = _copy_artifacts(
        project_root / "data" / "processed", processed, project_root
    )
    (processed / "customer_rfm.csv").unlink()
    app = create_app(_temp_settings(project_root, processed, model))
    with TestClient(app) as client:
        health = client.get("/api/v1/health")
        assert health.status_code == 503
        body = health.json()
        assert body["status"] == "degraded"
        assert body["artifactsLoaded"] is False
        assert "customer_rfm.csv" in body["detail"]
        assert str(tmp_path) not in body["detail"]

        dashboard = client.get("/api/v1/dashboard")
        assert dashboard.status_code == 503
        assert dashboard.json()["detail"] == body["detail"]


def test_corrupt_csv_artifact_returns_503(project_root: Path, tmp_path: Path) -> None:
    processed = tmp_path / "processed"
    model = _copy_artifacts(
        project_root / "data" / "processed", processed, project_root
    )
    (processed / "cluster_profiles.csv").write_text("not,a,profile\n", encoding="utf-8")
    app = create_app(_temp_settings(project_root, processed, model))
    with TestClient(app) as client:
        health = client.get("/api/v1/health")
        assert health.status_code == 503
        assert "cluster_profiles.csv" in health.json()["detail"]
        assert client.get("/api/v1/segments").status_code == 503


def test_corrupt_model_artifact_returns_503(project_root: Path, tmp_path: Path) -> None:
    processed = tmp_path / "processed"
    model = _copy_artifacts(
        project_root / "data" / "processed", processed, project_root
    )
    model.write_bytes(b"not a joblib payload")
    app = create_app(_temp_settings(project_root, processed, model))
    with TestClient(app) as client:
        health = client.get("/api/v1/health")
        assert health.status_code == 503
        assert "selected_model.joblib" in health.json()["detail"]


def test_cached_data_reloads_when_artifacts_change(
    project_root: Path, tmp_path: Path
) -> None:
    processed = tmp_path / "processed"
    model = _copy_artifacts(
        project_root / "data" / "processed", processed, project_root
    )
    app = create_app(_temp_settings(project_root, processed, model))
    with TestClient(app) as client:
        assert client.get("/api/v1/dashboard").status_code == 200
        assert client.get("/api/v1/health").json()["status"] == "ok"

        # A fingerprinted artifact disappears after the first load: the next request must
        # notice and refuse to serve the stale in-memory catalogue.
        (processed / "stability_summary.csv").unlink()
        health = client.get("/api/v1/health")
        assert health.status_code == 503
        assert "stability_summary.csv" in health.json()["detail"]
        assert client.get("/api/v1/stability").status_code == 503


@pytest.mark.parametrize("path", ["/api/v1/meta", "/api/v1/stability"])
def test_payloads_have_no_absolute_paths(client: TestClient, path: str) -> None:
    text = client.get(path).text
    assert "C:\\\\Users" not in text
    assert "C:/Users" not in text
