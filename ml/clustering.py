"""Fitting candidate clustering algorithms.

Two algorithms are compared, both on the scaled RFM space prepared by
:mod:`ml.features`:

- **K-Means** (primary): centroid-based, fast, deterministic given a seed. Its assumption
  of spherical, similarly sized clusters is only partly true for RFM data, which is why it
  is not trusted on a single metric.
- **Agglomerative (Ward)**: hierarchical, deterministic, no initialisation variance. It
  makes no centroid assumption but is greedy and cannot reassign points, so it is a
  genuine alternative rather than a variant of the same method.

Gaussian mixtures were considered and skipped: with three features and 4,338 customers the
extra flexibility adds little that the two candidates do not already reveal, and its
likelihood-based model selection would need a separate justification.

This module fits and reports; it selects nothing. Selection lives in
:mod:`ml.model_selection`.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any

import numpy as np
from sklearn.cluster import AgglomerativeClustering, KMeans

LOGGER = logging.getLogger(__name__)

SUPPORTED_ALGORITHMS: tuple[str, ...] = ("kmeans", "agglomerative")
#: Number of k-means runs per fit; more initialisations reduce seed sensitivity.
KMEANS_N_INIT = 10


class ClusteringError(ValueError):
    """The requested clustering cannot be fitted."""


@dataclass(frozen=True)
class ClusteringResult:
    """Fitted labels plus the configuration and cost of producing them."""

    algorithm: str
    parameters: dict[str, Any]
    labels: np.ndarray
    inertia: float | None
    runtime_seconds: float
    model: Any

    @property
    def n_clusters(self) -> int:
        """Number of distinct labels produced."""
        return len(np.unique(self.labels))

    def metrics_dict(self) -> dict[str, Any]:
        """Return the configuration and cost, without labels or the model object."""
        return {
            "algorithm": self.algorithm,
            "parameters": dict(self.parameters),
            "n_clusters": self.n_clusters,
            "inertia": None if self.inertia is None else round(self.inertia, 4),
            "runtime_seconds": round(self.runtime_seconds, 4),
        }


def _validate(matrix: np.ndarray, n_clusters: int) -> np.ndarray:
    features = np.asarray(matrix, dtype=float)
    if features.ndim != 2:
        raise ClusteringError("Feature matrix must be two-dimensional.")
    if not np.isfinite(features).all():
        raise ClusteringError("Feature matrix contains non-finite values.")
    if n_clusters < 2:
        raise ClusteringError(f"n_clusters must be at least 2; got {n_clusters}.")
    if n_clusters > len(features):
        raise ClusteringError(
            f"n_clusters={n_clusters} exceeds the number of customers ({len(features)})."
        )
    return features


def fit_kmeans(
    matrix: np.ndarray,
    n_clusters: int,
    random_state: int = 42,
) -> ClusteringResult:
    """Fit k-means with a fixed seed and multiple initialisations.

    Args:
        matrix: Scaled feature matrix.
        n_clusters: Number of clusters.
        random_state: Seed for centroid initialisation, recorded per run.

    Returns:
        A :class:`ClusteringResult` whose labels follow the fitted centres.

    Raises:
        ClusteringError: The matrix or cluster count is invalid, or fitting produced
            fewer clusters than requested (duplicate centres).
    """
    features = _validate(matrix, n_clusters)
    parameters = {
        "n_clusters": n_clusters,
        "n_init": KMEANS_N_INIT,
        "random_state": random_state,
        "init": "k-means++",
    }

    started = time.perf_counter()
    model = KMeans(**parameters).fit(features)
    runtime = time.perf_counter() - started

    labels = model.labels_.astype(int)
    if len(np.unique(labels)) != n_clusters:
        raise ClusteringError(
            f"k-means produced {len(np.unique(labels))} clusters instead of "
            f"{n_clusters}; the data may contain fewer distinct groups."
        )

    LOGGER.info(
        "k-means k=%d fitted in %.3fs (inertia %.2f)",
        n_clusters,
        runtime,
        model.inertia_,
    )
    return ClusteringResult(
        algorithm="kmeans",
        parameters=parameters,
        labels=labels,
        inertia=float(model.inertia_),
        runtime_seconds=runtime,
        model=model,
    )


def fit_agglomerative(
    matrix: np.ndarray,
    n_clusters: int,
) -> ClusteringResult:
    """Fit Ward agglomerative clustering.

    The method is deterministic: no seed is involved, so none is recorded.

    Args:
        matrix: Scaled feature matrix.
        n_clusters: Number of clusters.

    Returns:
        A :class:`ClusteringResult`; ``inertia`` is ``None`` because the algorithm has no
        centroid objective to report.

    Raises:
        ClusteringError: The matrix or cluster count is invalid.
    """
    features = _validate(matrix, n_clusters)
    parameters = {"n_clusters": n_clusters, "linkage": "ward", "metric": "euclidean"}

    started = time.perf_counter()
    model = AgglomerativeClustering(**parameters).fit(features)
    runtime = time.perf_counter() - started

    LOGGER.info("agglomerative k=%d fitted in %.3fs", n_clusters, runtime)
    return ClusteringResult(
        algorithm="agglomerative",
        parameters=parameters,
        labels=model.labels_.astype(int),
        inertia=None,
        runtime_seconds=runtime,
        model=model,
    )


def fit_algorithm(
    algorithm: str,
    matrix: np.ndarray,
    n_clusters: int,
    random_state: int = 42,
) -> ClusteringResult:
    """Dispatch to the requested algorithm.

    Args:
        algorithm: ``"kmeans"`` or ``"agglomerative"``.
        matrix: Scaled feature matrix.
        n_clusters: Number of clusters.
        random_state: Seed, used only by stochastic algorithms.

    Returns:
        The fitted :class:`ClusteringResult`.

    Raises:
        ClusteringError: The algorithm is unknown, or fitting failed.
    """
    if algorithm == "kmeans":
        return fit_kmeans(matrix, n_clusters, random_state=random_state)
    if algorithm == "agglomerative":
        return fit_agglomerative(matrix, n_clusters)
    raise ClusteringError(
        f"Unknown algorithm {algorithm!r}; expected one of {SUPPORTED_ALGORITHMS}."
    )
