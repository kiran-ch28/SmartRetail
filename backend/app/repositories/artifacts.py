"""Cached, validated access to the Phase 5-7 processed artifacts.

The repository is the only component that touches the filesystem. A cheap stat-based
fingerprint is checked on every access; data is reloaded and revalidated only when a
required artifact (or the model) changes on disk.
"""

from __future__ import annotations

import hashlib
import json
import logging
import threading
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd

from ..config import Settings
from ..errors import ArtifactError
from .model_artifact import MODEL_FILENAME, ModelArtifact, ModelInfo

logger = logging.getLogger(__name__)

CSV_ARTIFACTS = (
    "customer_rfm.csv",
    "clustered_customers.csv",
    "cluster_profiles.csv",
    "clustering_experiments.csv",
    "stability_summary.csv",
    "stability_experiments.csv",
    "cluster_stability.csv",
    "stability_cluster_details.csv",
)
JSON_ARTIFACTS = (
    "stability_report.json",
    "selected_model.json",
    "data_quality_report.json",
    "run_manifest.json",
)

CSV_COLUMNS: dict[str, set[str]] = {
    "customer_rfm.csv": {
        "CustomerID",
        "recency_days",
        "frequency",
        "monetary",
        "line_items",
        "first_purchase_date",
        "last_purchase_date",
    },
    "clustered_customers.csv": {
        "CustomerID",
        "recency_days",
        "frequency",
        "monetary",
        "first_purchase_date",
        "last_purchase_date",
        "line_items",
        "cluster",
        "segment",
    },
    "cluster_profiles.csv": {
        "cluster",
        "customers",
        "share_pct",
        "recency_mean",
        "recency_median",
        "recency_p25",
        "recency_p75",
        "frequency_mean",
        "frequency_median",
        "frequency_p25",
        "frequency_p75",
        "monetary_mean",
        "monetary_median",
        "monetary_p25",
        "monetary_p75",
        "monetary_total",
        "monetary_share_pct",
        "proposed_label",
        "description",
    },
    "clustering_experiments.csv": {
        "algorithm",
        "parameters",
        "n_clusters",
        "silhouette",
        "davies_bouldin",
        "calinski_harabasz",
        "inertia",
        "runtime_seconds",
        "cluster_sizes",
        "smallest_share",
        "eligible",
        "mean_rank",
    },
    "stability_summary.csv": {
        "experiment_type",
        "repetitions_expected",
        "repetitions_recorded",
        "successful",
        "degraded",
        "failed",
        "mean_ari",
        "median_ari",
        "std_ari",
        "min_ari",
        "max_ari",
        "p05_ari",
        "p95_ari",
        "mean_nmi",
        "median_nmi",
        "mean_jaccard",
        "min_jaccard",
        "mean_sample_size",
        "mean_unique_customers",
        "mean_evaluated_customers",
        "total_runtime_seconds",
    },
    "stability_experiments.csv": {
        "experiment_type",
        "repetition",
        "seed",
        "sample_size",
        "unique_customers",
        "evaluated_customers",
        "status",
        "fitted_clusters",
        "ari",
        "nmi",
        "mean_jaccard",
        "min_jaccard",
    },
    "cluster_stability.csv": {
        "experiment_type",
        "cluster",
        "repetitions",
        "mean_jaccard",
        "median_jaccard",
        "min_jaccard",
        "mean_overlap_share",
        "reference_size",
        "missing_match_repetitions",
        "not_evaluated_repetitions",
    },
    "stability_cluster_details.csv": {
        "experiment_type",
        "repetition",
        "cluster",
        "jaccard",
        "reference_size",
    },
}

NUMERIC_COLUMNS: dict[str, set[str]] = {
    "cluster_profiles.csv": {
        "cluster",
        "customers",
        "share_pct",
        "recency_mean",
        "recency_median",
        "recency_p25",
        "recency_p75",
        "frequency_mean",
        "frequency_median",
        "frequency_p25",
        "frequency_p75",
        "monetary_mean",
        "monetary_median",
        "monetary_p25",
        "monetary_p75",
        "monetary_total",
        "monetary_share_pct",
    },
    "clustering_experiments.csv": {
        "n_clusters",
        "silhouette",
        "davies_bouldin",
        "calinski_harabasz",
        "runtime_seconds",
        "smallest_share",
    },
    "stability_summary.csv": {
        "repetitions_expected",
        "repetitions_recorded",
        "successful",
        "degraded",
        "failed",
        "mean_ari",
        "median_ari",
        "std_ari",
        "min_ari",
        "max_ari",
        "p05_ari",
        "p95_ari",
        "mean_nmi",
        "median_nmi",
        "mean_jaccard",
        "min_jaccard",
        "mean_sample_size",
        "mean_unique_customers",
        "mean_evaluated_customers",
        "total_runtime_seconds",
    },
    "stability_experiments.csv": {
        "repetition",
        "seed",
        "sample_size",
        "unique_customers",
        "evaluated_customers",
        "fitted_clusters",
        "ari",
        "nmi",
        "mean_jaccard",
        "min_jaccard",
    },
    "cluster_stability.csv": {
        "cluster",
        "repetitions",
        "mean_jaccard",
        "median_jaccard",
        "min_jaccard",
        "mean_overlap_share",
        "reference_size",
        "missing_match_repetitions",
        "not_evaluated_repetitions",
    },
}

JSON_KEYS: dict[str, set[str]] = {
    "stability_report.json": {
        "generated_at",
        "protocol_fingerprint",
        "dataset",
        "protocol",
        "thresholds",
        "assessment",
    },
    "selected_model.json": {
        "generated_at",
        "random_state",
        "candidate_models",
        "preprocessing",
        "selected",
    },
    "data_quality_report.json": {
        "rows_in",
        "rows_out",
        "rows_removed",
        "rows_retained_share_pct",
        "reconciled",
        "rules",
    },
    "run_manifest.json": {"dataset", "dataset_doi", "reference_date"},
}

SOURCE_FILES = (
    "customer_rfm.csv",
    "clustered_customers.csv",
    "cluster_profiles.csv",
    "clustering_experiments.csv",
    "stability_summary.csv",
    "stability_experiments.csv",
    "cluster_stability.csv",
    "stability_cluster_details.csv",
)

Fingerprint = tuple[tuple[str, int, int], ...]


@dataclass(frozen=True, slots=True)
class ArtifactSnapshot:
    rfm: pd.DataFrame
    clustered: pd.DataFrame
    profiles: pd.DataFrame
    experiments: pd.DataFrame
    stability_summary: pd.DataFrame
    stability_experiments: pd.DataFrame
    cluster_stability: pd.DataFrame
    cluster_details: pd.DataFrame
    stability_report: dict[str, Any]
    selected_model: dict[str, Any]
    quality_report: dict[str, Any]
    manifest: dict[str, Any]
    sources: tuple[dict[str, Any], ...]
    fingerprint: Fingerprint
    generated_at: str
    model: ModelInfo


class ArtifactRepository:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._lock = threading.RLock()
        self._snapshot: ArtifactSnapshot | None = None
        self._fingerprint: Fingerprint | None = None

    @property
    def processed_dir(self) -> Path:
        return self._settings.processed_dir

    @property
    def model_path(self) -> Path:
        return self._settings.model_path

    def _path_for(self, name: str) -> Path:
        if name == MODEL_FILENAME:
            return self.model_path
        return self.processed_dir / name

    def _compute_fingerprint(self) -> Fingerprint:
        entries: list[tuple[str, int, int]] = []
        for name in (*CSV_ARTIFACTS, *JSON_ARTIFACTS, MODEL_FILENAME):
            path = self._path_for(name)
            if not path.is_file():
                raise ArtifactError(f"Required artifact '{name}' is missing.")
            try:
                stat = path.stat()
            except OSError as exc:
                logger.exception("Could not stat artifact %s", path)
                raise ArtifactError(
                    f"Required artifact '{name}' is unreadable."
                ) from exc
            entries.append((name, stat.st_mtime_ns, stat.st_size))
        return tuple(entries)

    def _read_csv(self, name: str) -> pd.DataFrame:
        path = self._path_for(name)
        try:
            frame = pd.read_csv(path)
        except Exception as exc:
            logger.exception("Could not read CSV artifact %s", path)
            raise ArtifactError(
                f"Processed artifact '{name}' could not be read."
            ) from exc
        missing = CSV_COLUMNS[name].difference(frame.columns)
        if missing:
            raise ArtifactError(
                f"Processed artifact '{name}' is missing columns: "
                f"{', '.join(sorted(missing))}."
            )
        for column in NUMERIC_COLUMNS.get(name, set()):
            try:
                pd.to_numeric(frame[column], errors="raise")
            except (TypeError, ValueError) as exc:
                logger.warning("Non-numeric values in %s[%s]", name, column)
                raise ArtifactError(
                    f"Processed artifact '{name}' has invalid numeric values in '{column}'."
                ) from exc
        return frame

    def _read_json(self, name: str) -> dict[str, Any]:
        path = self._path_for(name)
        try:
            with path.open("r", encoding="utf-8") as handle:
                payload = json.load(handle)
        except Exception as exc:
            logger.exception("Could not read JSON artifact %s", path)
            raise ArtifactError(
                f"Processed artifact '{name}' could not be read."
            ) from exc
        if not isinstance(payload, dict):
            raise ArtifactError(f"Processed artifact '{name}' is not a JSON object.")
        missing = JSON_KEYS[name].difference(payload)
        if missing:
            raise ArtifactError(
                f"Processed artifact '{name}' is missing fields: "
                f"{', '.join(sorted(missing))}."
            )
        return payload

    def _sha256(self, name: str) -> str:
        digest = hashlib.sha256()
        try:
            with self._path_for(name).open("rb") as handle:
                for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                    digest.update(chunk)
        except OSError as exc:
            logger.exception("Could not hash artifact %s", name)
            raise ArtifactError(
                f"Processed artifact '{name}' could not be read."
            ) from exc
        return digest.hexdigest()

    def _generated_at(self) -> str:
        latest = max(self._path_for(name).stat().st_mtime for name in CSV_ARTIFACTS)
        return (
            datetime.fromtimestamp(latest, tz=UTC)
            .isoformat(timespec="seconds")
            .replace("+00:00", "Z")
        )

    @staticmethod
    def _normalise(
        rfm: pd.DataFrame, clustered: pd.DataFrame
    ) -> tuple[pd.DataFrame, pd.DataFrame]:
        required_rfm = {
            "CustomerID",
            "recency_days",
            "frequency",
            "monetary",
            "line_items",
            "first_purchase_date",
            "last_purchase_date",
        }
        required_clustered = {"CustomerID", "cluster", "segment"}
        if not required_rfm.issubset(rfm.columns):
            missing = ", ".join(sorted(required_rfm.difference(rfm.columns)))
            raise ArtifactError(f"'customer_rfm.csv' is missing columns: {missing}.")
        if not required_clustered.issubset(clustered.columns):
            missing = ", ".join(
                sorted(required_clustered.difference(clustered.columns))
            )
            raise ArtifactError(
                f"'clustered_customers.csv' is missing columns: {missing}."
            )
        if rfm["CustomerID"].isna().any() or clustered["CustomerID"].isna().any():
            raise ArtifactError("Customer identifiers contain missing values.")
        if rfm["CustomerID"].duplicated().any():
            raise ArtifactError(
                "'customer_rfm.csv' contains duplicate CustomerID values."
            )
        if clustered["CustomerID"].duplicated().any():
            raise ArtifactError(
                "'clustered_customers.csv' contains duplicate CustomerID values."
            )

        rfm = rfm.copy()
        clustered = clustered.copy()
        rfm["CustomerID"] = rfm["CustomerID"].astype("int64")
        clustered["CustomerID"] = clustered["CustomerID"].astype("int64")
        clustered["cluster"] = clustered["cluster"].astype("int64")
        for column in ("recency_days", "frequency", "monetary", "line_items"):
            rfm[column] = pd.to_numeric(rfm[column], errors="raise")
        rfm = rfm.sort_values("CustomerID", kind="stable").reset_index(drop=True)
        clustered = clustered.sort_values("CustomerID", kind="stable").reset_index(
            drop=True
        )

        rfm_ids = set(rfm["CustomerID"].tolist())
        clustered_ids = set(clustered["CustomerID"].tolist())
        if rfm_ids != clustered_ids:
            raise ArtifactError(
                "RFM records and cluster assignments do not cover the same customers."
            )
        if not set(clustered["cluster"].unique()).issubset({0, 1, 2}):
            raise ArtifactError(
                "Cluster assignments contain identifiers outside 0, 1 and 2."
            )
        if (rfm["recency_days"] < 0).any() or (rfm["frequency"] < 1).any():
            raise ArtifactError(
                "RFM records contain invalid recency or frequency values."
            )
        return rfm, clustered

    @staticmethod
    def _validate_reconciliation(
        rfm: pd.DataFrame, profiles: pd.DataFrame, stability_report: dict[str, Any]
    ) -> None:
        if len(profiles) != 3 or set(profiles["cluster"].astype(int)) != {0, 1, 2}:
            raise ArtifactError(
                "'cluster_profiles.csv' does not describe exactly three clusters."
            )
        total = float(rfm["monetary"].sum())
        profile_total = float(profiles["monetary_total"].sum())
        if abs(total - profile_total) > 0.05:
            raise ArtifactError(
                "Customer revenue does not reconcile with the cluster profiles "
                f"(difference {abs(total - profile_total):.2f})."
            )
        dataset = stability_report.get("dataset", {})
        if int(dataset.get("reference_customers", -1)) != len(rfm):
            raise ArtifactError(
                "Stability reference customer count does not match the RFM dataset."
            )
        health = stability_report.get("assessment", {}).get("repetition_health", {})
        if int(health.get("recorded", -1)) != int(health.get("expected", -2)):
            raise ArtifactError("Stability repetitions are incomplete.")

    def _load(self, fingerprint: Fingerprint) -> ArtifactSnapshot:
        csvs = {name: self._read_csv(name) for name in CSV_ARTIFACTS}
        jsons = {name: self._read_json(name) for name in JSON_ARTIFACTS}
        rfm, clustered = self._normalise(
            csvs["customer_rfm.csv"], csvs["clustered_customers.csv"]
        )
        profiles = (
            csvs["cluster_profiles.csv"].sort_values("cluster").reset_index(drop=True)
        )
        self._validate_reconciliation(rfm, profiles, jsons["stability_report.json"])

        model = ModelArtifact.load_and_validate(self.model_path, rfm, clustered)
        sources = tuple(
            {
                "file": f"data/processed/{name}",
                "rows": len(csvs[name]),
                "sha256": self._sha256(name),
            }
            for name in SOURCE_FILES
        )
        generated_at = self._generated_at()
        logger.info(
            "Loaded artifacts: %d customers, %d segments, %d stability repetitions",
            len(rfm),
            len(profiles),
            len(csvs["stability_experiments.csv"]),
        )
        return ArtifactSnapshot(
            rfm=rfm,
            clustered=clustered,
            profiles=profiles,
            experiments=csvs["clustering_experiments.csv"],
            stability_summary=csvs["stability_summary.csv"],
            stability_experiments=csvs["stability_experiments.csv"],
            cluster_stability=csvs["cluster_stability.csv"],
            cluster_details=csvs["stability_cluster_details.csv"],
            stability_report=jsons["stability_report.json"],
            selected_model=jsons["selected_model.json"],
            quality_report=jsons["data_quality_report.json"],
            manifest=jsons["run_manifest.json"],
            sources=sources,
            fingerprint=fingerprint,
            generated_at=generated_at,
            model=model.info,
        )

    def snapshot(self) -> ArtifactSnapshot:
        """Return a validated snapshot, reloading if any artifact has changed."""

        with self._lock:
            fingerprint = self._compute_fingerprint()
            if self._snapshot is not None and fingerprint == self._fingerprint:
                return self._snapshot
            snapshot = self._load(fingerprint)
            self._snapshot = snapshot
            self._fingerprint = fingerprint
            return snapshot

    def safe_snapshot(self) -> tuple[ArtifactSnapshot | None, str | None]:
        """For health checks: return either a snapshot or a safe diagnostic message."""

        try:
            return self.snapshot(), None
        except ArtifactError as exc:
            return None, str(exc)
