"""Load and validate the already-fitted Phase 6 model artifact.

The model is loaded only to prove that the saved preprocessing and K-Means pipeline still
reproduces the published cluster assignments. It is never re-fitted and there is no
prediction endpoint in Phase 8.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from ..errors import ArtifactError

logger = logging.getLogger(__name__)

EXPECTED_FEATURES = ("recency_days", "frequency", "monetary")
EXPECTED_N_CLUSTERS = 3
MODEL_FILENAME = "selected_model.joblib"


@dataclass(frozen=True, slots=True)
class ModelInfo:
    algorithm: str
    n_clusters: int
    random_state: int
    features: tuple[str, ...]
    validated: bool


@dataclass(frozen=True, slots=True)
class ModelArtifact:
    """Validated model payload, kept separate from HTTP request handling."""

    info: ModelInfo
    feature_config: dict[str, Any]

    @classmethod
    def load_and_validate(
        cls,
        path: Path,
        rfm: pd.DataFrame,
        clustered: pd.DataFrame,
    ) -> ModelArtifact:
        if not path.is_file():
            raise ArtifactError(
                f"Required model artifact '{MODEL_FILENAME}' is missing."
            )
        try:
            payload = joblib.load(path)
        except Exception as exc:  # pragma: no cover - defensive, exact exception varies
            logger.exception("Could not deserialize model artifact at %s", path)
            raise ArtifactError(
                f"Model artifact '{MODEL_FILENAME}' could not be loaded."
            ) from exc

        if not isinstance(payload, dict):
            raise ArtifactError(
                f"Model artifact '{MODEL_FILENAME}' has an unexpected structure."
            )
        required = {
            "algorithm",
            "model",
            "scaler",
            "feature_config",
            "n_clusters",
            "random_state",
        }
        missing = required.difference(payload)
        if missing:
            raise ArtifactError(
                f"Model artifact '{MODEL_FILENAME}' is missing fields: "
                f"{', '.join(sorted(missing))}."
            )

        config = payload["feature_config"]
        if not isinstance(config, dict):
            raise ArtifactError("Saved model feature configuration is not an object.")
        features = tuple(config.get("features", ()))
        if features != EXPECTED_FEATURES:
            raise ArtifactError(
                "Saved model feature order is incompatible with the processed RFM data."
            )
        if config.get("customer_id_is_feature") is not False:
            raise ArtifactError(
                "Saved model unexpectedly treats CustomerID as a feature."
            )
        transform = config.get("transform", {})
        expected_transform = {
            "recency_days": "identity",
            "frequency": "log1p",
            "monetary": "log1p",
        }
        if transform != expected_transform:
            raise ArtifactError(
                "Saved model preprocessing transforms are incompatible."
            )

        n_clusters = int(payload["n_clusters"])
        random_state = int(payload["random_state"])
        algorithm = str(payload["algorithm"])
        if n_clusters != EXPECTED_N_CLUSTERS:
            raise ArtifactError(
                f"Saved model has {n_clusters} clusters; the processed outputs expect "
                f"{EXPECTED_N_CLUSTERS}."
            )

        scaler = payload["scaler"]
        model = payload["model"]
        if getattr(scaler, "n_features_in_", None) != len(features):
            raise ArtifactError("Saved scaler expects a different number of features.")
        if getattr(model, "n_clusters", None) != n_clusters:
            raise ArtifactError(
                "Saved K-Means configuration does not match its metadata."
            )
        centers = getattr(model, "cluster_centers_", None)
        if centers is None or np.asarray(centers).shape != (n_clusters, len(features)):
            raise ArtifactError(
                "Saved K-Means cluster centres have an unexpected shape."
            )

        # Reproduce the published assignments through the saved artifact. This checks the
        # feature order, transforms and fitted state together; it does not train anything.
        try:
            matrix = rfm.loc[:, list(features)].to_numpy(dtype=float)
            transformed = matrix.copy()
            for index, feature in enumerate(features):
                if expected_transform[feature] == "log1p":
                    transformed[:, index] = np.log1p(transformed[:, index])
            predicted = model.predict(scaler.transform(transformed))
        except Exception as exc:  # pragma: no cover - defensive
            logger.exception("Saved model failed to transform the RFM data")
            raise ArtifactError(
                "Saved model could not be applied to the processed RFM data."
            ) from exc

        published = (
            clustered.set_index("CustomerID")
            .loc[rfm["CustomerID"], "cluster"]
            .to_numpy(dtype=int)
        )
        if predicted.shape != published.shape or not np.array_equal(
            predicted, published
        ):
            mismatch = int(np.count_nonzero(predicted != published))
            raise ArtifactError(
                "Saved model no longer reproduces the published cluster assignments "
                f"({mismatch} mismatches)."
            )

        info = ModelInfo(
            algorithm=algorithm,
            n_clusters=n_clusters,
            random_state=random_state,
            features=features,
            validated=True,
        )
        logger.info(
            "Validated %s model: %d clusters, %d customers reproduced",
            algorithm,
            n_clusters,
            len(rfm),
        )
        return cls(info=info, feature_config=config)
