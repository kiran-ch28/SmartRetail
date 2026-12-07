"""Tests for :mod:`ml.clustering`."""

from __future__ import annotations

import numpy as np
import pytest

from ml.clustering import (
    ClusteringError,
    fit_agglomerative,
    fit_algorithm,
    fit_kmeans,
)


def _blobs(n_per_group: int = 25) -> np.ndarray:
    rng = np.random.default_rng(11)
    centres = (-5.0, 0.0, 5.0)
    return np.vstack(
        [
            rng.normal(loc=centre, scale=0.25, size=(n_per_group, 3))
            for centre in centres
        ]
    )


def test_kmeans_returns_one_label_per_customer() -> None:
    matrix = _blobs()

    result = fit_kmeans(matrix, 3, random_state=42)

    assert len(result.labels) == len(matrix)
    assert result.n_clusters == 3
    assert set(np.unique(result.labels)) == {0, 1, 2}


def test_kmeans_recovers_separated_groups() -> None:
    matrix = _blobs()

    labels = fit_kmeans(matrix, 3, random_state=42).labels

    # The three blobs are far apart, so each group must map to one label.
    assert len(set(labels[:25])) == 1
    assert len(set(labels[25:50])) == 1
    assert labels[0] != labels[25] != labels[50] != labels[0]


def test_kmeans_is_reproducible_for_a_fixed_seed() -> None:
    matrix = _blobs()

    first = fit_kmeans(matrix, 3, random_state=42)
    second = fit_kmeans(matrix, 3, random_state=42)

    assert np.array_equal(first.labels, second.labels)
    assert first.inertia == second.inertia


def test_kmeans_records_its_configuration() -> None:
    result = fit_kmeans(matrix=_blobs(), n_clusters=2, random_state=7)

    assert result.parameters["random_state"] == 7
    assert result.parameters["n_init"] >= 10
    assert result.inertia is not None and result.inertia > 0
    assert result.runtime_seconds >= 0


def test_agglomerative_is_deterministic_and_reports_no_inertia() -> None:
    matrix = _blobs()

    first = fit_agglomerative(matrix, 3)
    second = fit_agglomerative(matrix, 3)

    assert np.array_equal(first.labels, second.labels)
    assert first.inertia is None
    assert first.n_clusters == 3
    assert first.parameters["linkage"] == "ward"


def test_dispatch_reaches_both_algorithms() -> None:
    matrix = _blobs()

    assert fit_algorithm("kmeans", matrix, 2).algorithm == "kmeans"
    assert fit_algorithm("agglomerative", matrix, 2).algorithm == "agglomerative"


def test_unknown_algorithm_is_rejected() -> None:
    with pytest.raises(ClusteringError) as error:
        fit_algorithm("dbscan", _blobs(), 2)

    assert "Unknown algorithm" in str(error.value)


@pytest.mark.parametrize("bad_k", [1, 0, -3])
def test_cluster_count_below_two_is_rejected(bad_k: int) -> None:
    with pytest.raises(ClusteringError):
        fit_kmeans(_blobs(), bad_k)


def test_cluster_count_above_population_is_rejected() -> None:
    with pytest.raises(ClusteringError) as error:
        fit_kmeans(_blobs(), 1000)

    assert "exceeds the number of customers" in str(error.value)


def test_non_finite_matrix_is_rejected() -> None:
    matrix = _blobs()
    matrix[0, 0] = np.nan

    with pytest.raises(ClusteringError):
        fit_kmeans(matrix, 3)
