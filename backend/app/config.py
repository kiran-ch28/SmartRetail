"""Application configuration and project-root resolution.

Everything is environment-overridable so the API can run from a checkout or a container
without hard-coded absolute paths. No secret values are required in Phase 8.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_API_PREFIX = "/api/v1"
DEFAULT_CORS_ORIGINS = ("http://localhost:5173", "http://127.0.0.1:5173")


@dataclass(frozen=True, slots=True)
class Settings:
    project_root: Path
    processed_dir: Path
    model_path: Path
    cors_origins: tuple[str, ...]
    api_prefix: str = DEFAULT_API_PREFIX
    app_version: str = "0.2.0"
    dataset_licence: str = "CC BY 4.0"

    @classmethod
    def from_env(cls) -> Settings:
        root = Path(
            os.environ.get(
                "SMARTRETAIL_PROJECT_ROOT", Path(__file__).resolve().parents[2]
            )
        ).resolve()
        origins = tuple(
            origin.strip()
            for origin in os.environ.get(
                "SMARTRETAIL_CORS_ORIGINS", ",".join(DEFAULT_CORS_ORIGINS)
            ).split(",")
            if origin.strip()
        )
        return cls(
            project_root=root,
            processed_dir=root / "data" / "processed",
            model_path=root / "ml" / "models" / "selected_model.joblib",
            cors_origins=origins,
            api_prefix=os.environ.get("SMARTRETAIL_API_PREFIX", DEFAULT_API_PREFIX),
        )
