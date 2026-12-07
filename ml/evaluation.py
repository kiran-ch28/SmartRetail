"""Internal cluster-quality metrics.

Three indices are reported together because each has a blind spot:

- **Silhouette** rewards separation and compactness, but is biased toward convex,
  similarly sized clusters.
- **Davies–Bouldin** is the average worst-case similarity between a cluster and its
  nearest neighbour; lower is better. It also favours spherical clusters.
- **Calinski–Harabasz** is a variance ratio; higher is better, and it tends to rise with
  well-separated groups but favours larger ``k``.

All three are computed on the same scaled feature space that produced the labels. No metric
is treated as decisive on its own: selection in :mod:`ml.model_selection` combines them with
a cluster-balance constraint.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import numpy as np
from sklearn.metrics import (
    calinski_harabasz_score,
    davies_bouldin_score,
    silhouette_score,
)

LOGGER = logging.getLogger(__name__)


class EvaluationError(ValueError):
    """The partition cannot be scored."""


@dataclass(frozen=True)
class ClusterMetrics:
    """Measured quality of one partition."""

    n_clusters: int
    silhouette: float
    davies_bouldin: float
    calinski_harabasz: float
    cluster_sizes: tuple[int, ...]

    @property
    def smallest_share(self) -> float:
        """Share of customers in the smallest cluster."""
        total = sum(self.cluster_sizes)
        return min(self.cluster_sizes) / total if total else 0.0

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable representation."""
        total = sum(self.cluster_sizes)
        return {
            "n_clusters": self.n_clusters,
            "silhouette": round(self.silhouette, 6),
            "davies_bouldin": round(self.davies_bouldin, 6),
            "calinski_harabasz": round(self.calinski_harabasz, 3),
            "cluster_sizes": list(self.cluster_sizes),
            "cluster_shares": [
                round(size / total, 4) if total else 0.0 for size in self.cluster_sizes
            ],
            "smallest_share": round(self.smallest_share, 4),
        }


def cluster_sizes(labels: np.ndarray) -> tuple[int, ...]:
    """Return cluster sizes ordered by label."""
    counts = np.unique(labels, return_counts=True)[1]
    return tuple(int(count) for count in counts)


def evaluate_partition(matrix: np.ndarray, labels: np.ndarray) -> ClusterMetrics:
    """Score a partition with silhouette, Davies–Bouldin and Calinski–Harabasz.

    Args:
        matrix: Scaled feature matrix that produced the labels.
        labels: One cluster label per row.

    Returns:
        A :class:`ClusterMetrics` with rounded-to-raw values and cluster sizes.

    Raises:
        EvaluationError: Shapes differ, or fewer than two clusters are present — the
            indices are undefined for a single cluster.
    """
    features = np.asarray(matrix, dtype=float)
    assignments = np.asarray(labels)

    if features.ndim != 2:
        raise EvaluationError("Feature matrix must be two-dimensional.")
    if len(features) != len(assignments):
        raise EvaluationError(
            f"Feature matrix has {len(features)} rows but {len(assignments)} labels."
        )
    unique = np.unique(assignments)
    if len(unique) < 2:
        raise EvaluationError(
            "Cluster metrics require at least two clusters; "
            f"the partition has {len(unique)}."
        )

    metrics = ClusterMetrics(
        n_clusters=len(unique),
        silhouette=float(silhouette_score(features, assignments)),
        davies_bouldin=float(davies_bouldin_score(features, assignments)),
        calinski_harabasz=float(calinski_harabasz_score(features, assignments)),
        cluster_sizes=cluster_sizes(assignments),
    )
    LOGGER.info(
        "k=%d silhouette=%.4f davies_bouldin=%.4f calinski_harabasz=%.1f sizes=%s",
        metrics.n_clusters,
        metrics.silhouette,
        metrics.davies_bouldin,
        metrics.calinski_harabasz,
        list(metrics.cluster_sizes),
    )
    return metrics
