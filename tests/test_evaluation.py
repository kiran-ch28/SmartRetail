"""Tests for :mod:`ml.evaluation`."""

from __future__ import annotations

import numpy as np
import pytest

from ml.evaluation import (
    EvaluationError,
    cluster_sizes,
    evaluate_partition,
)


def _separated_blobs() -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(7)
    left = rng.normal(loc=-6.0, scale=0.2, size=(30, 3))
    right = rng.normal(loc=6.0, scale=0.2, size=(30, 3))
    matrix = np.vstack([left, right])
    labels = np.array([0] * 30 + [1] * 30)
    return matrix, labels


def test_perfectly_separated_clusters_score_highly() -> None:
    matrix, labels = _separated_blobs()

    metrics = evaluate_partition(matrix, labels)

    assert metrics.n_clusters == 2
    assert metrics.silhouette > 0.9
    assert metrics.davies_bouldin < 0.5
    assert metrics.calinski_harabasz > 1000
    assert metrics.cluster_sizes == (30, 30)


def test_one_cluster_partition_is_undefined_and_rejected() -> None:
    matrix, _ = _separated_blobs()

    with pytest.raises(EvaluationError) as error:
        evaluate_partition(matrix, np.zeros(len(matrix), dtype=int))

    assert "at least two clusters" in str(error.value)


def test_mismatched_lengths_are_rejected() -> None:
    matrix, labels = _separated_blobs()

    with pytest.raises(EvaluationError):
        evaluate_partition(matrix, labels[:-1])


def test_one_dimensional_matrix_is_rejected() -> None:
    with pytest.raises(EvaluationError):
        evaluate_partition(np.array([1.0, 2.0, 3.0]), np.array([0, 0, 1]))


def test_silhouette_stays_in_its_documented_range() -> None:
    matrix, labels = _separated_blobs()

    assert -1.0 <= evaluate_partition(matrix, labels).silhouette <= 1.0


def test_cluster_sizes_sum_to_the_population() -> None:
    sizes = cluster_sizes(np.array([2, 2, 0, 1, 1, 1]))

    assert sizes == (1, 3, 2)
    assert sum(sizes) == 6


def test_shares_and_smallest_share_are_consistent() -> None:
    matrix, labels = _separated_blobs()
    metrics = evaluate_partition(matrix, labels)
    payload = metrics.as_dict()

    assert pytest.approx(sum(payload["cluster_shares"]), abs=1e-6) == 1.0
    assert payload["smallest_share"] == pytest.approx(0.5)
    assert payload["cluster_sizes"] == [30, 30]


def test_metrics_are_recorded_with_full_precision() -> None:
    matrix, labels = _separated_blobs()
    payload = evaluate_partition(matrix, labels).as_dict()

    # Rounded for storage, but not to a single decimal that would hide differences.
    assert len(str(payload["silhouette"]).split(".")[-1]) >= 4


def test_silhouette_matches_a_hand_computed_value() -> None:
    """Two clusters of two points each, placed so every term is computable by hand."""
    matrix = np.array([[0.0, 0.0], [0.0, 2.0], [10.0, 0.0], [10.0, 2.0]])
    labels = np.array([0, 0, 1, 1])

    # For every point: a = 2 (distance to its twin), b = (10 + sqrt(104)) / 2,
    # so s = 1 - a/b, and all four points share that value.
    expected = 1.0 - 2.0 / ((10.0 + np.sqrt(104.0)) / 2.0)

    assert evaluate_partition(matrix, labels).silhouette == pytest.approx(
        expected, abs=1e-9
    )
    assert evaluate_partition(matrix, labels).davies_bouldin == pytest.approx(
        0.2, abs=1e-9
    )
