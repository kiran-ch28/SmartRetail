"""Tests for :mod:`ml.agreement`."""

from __future__ import annotations

import numpy as np
import pytest

from ml.agreement import (
    AgreementError,
    adjusted_rand_index,
    compare_partitions,
    match_clusters,
    normalized_mutual_info,
    per_cluster_jaccard,
    summarise_jaccard,
)

REFERENCE = np.array([0, 0, 0, 1, 1, 1, 2, 2, 2])


def test_identical_partitions_score_one() -> None:
    assert adjusted_rand_index(REFERENCE, REFERENCE) == pytest.approx(1.0)
    assert normalized_mutual_info(REFERENCE, REFERENCE) == pytest.approx(1.0)

    details = per_cluster_jaccard(REFERENCE, REFERENCE)
    assert all(detail.jaccard == pytest.approx(1.0) for detail in details)


def test_relabelling_does_not_change_agreement() -> None:
    relabelled = np.array([7, 7, 7, 3, 3, 3, 9, 9, 9])

    assert adjusted_rand_index(REFERENCE, relabelled) == pytest.approx(1.0)
    assert normalized_mutual_info(REFERENCE, relabelled) == pytest.approx(1.0)
    assert summarise_jaccard(per_cluster_jaccard(REFERENCE, relabelled))[
        "min_jaccard"
    ] == pytest.approx(1.0)


def test_agreement_drops_when_partitions_differ() -> None:
    scrambled = np.array([0, 1, 0, 1, 0, 1, 2, 2, 2])

    assert adjusted_rand_index(REFERENCE, scrambled) < 0.5
    assert 0.0 <= normalized_mutual_info(REFERENCE, scrambled) < 1.0


def test_hungarian_matching_pairs_clusters_by_overlap() -> None:
    # Candidate clusters are numbered in reverse order.
    candidate = np.where(REFERENCE == 0, 2, np.where(REFERENCE == 1, 1, 0))

    match = match_clusters(REFERENCE, candidate)

    assert match.mapping == {0: 2, 1: 1, 2: 0}
    assert match.unmatched_reference == ()
    assert match.unmatched_candidate == ()


def test_jaccard_is_computed_after_matching() -> None:
    reference = np.array([0, 0, 1, 1, 2, 2])
    candidate = np.array([1, 1, 0, 0, 0, 0])

    details = {
        detail.cluster: detail for detail in per_cluster_jaccard(reference, candidate)
    }

    # Cluster 0 keeps its two customers exactly.
    assert details[0].matched_cluster == 1
    assert details[0].jaccard == pytest.approx(1.0)
    # Cluster 1 keeps two of four members in the matched cluster.
    assert details[1].matched_cluster == 0
    assert details[1].jaccard == pytest.approx(0.5)


def test_reference_cluster_without_a_partner_scores_zero_and_is_reported() -> None:
    reference = np.array([0, 0, 1, 1, 2, 2])
    candidate = np.array([0, 0, 0, 0, 1, 1])

    match = match_clusters(reference, candidate)
    details = {
        detail.cluster: detail
        for detail in per_cluster_jaccard(reference, candidate, match)
    }

    # Which cluster loses the tie is arbitrary; that exactly one is left unmatched and
    # reported with zero overlap is the behaviour under test.
    assert len(match.unmatched_reference) == 1
    unmatched = match.unmatched_reference[0]
    assert details[unmatched].matched_cluster is None
    assert details[unmatched].jaccard == 0.0
    assert (
        summarise_jaccard(per_cluster_jaccard(reference, candidate))["min_jaccard"]
        == 0.0
    )


def test_summary_reports_mean_median_and_minimum() -> None:
    reference = np.array([0, 0, 1, 1, 2, 2])
    candidate = np.array([1, 1, 0, 0, 0, 0])

    summary = summarise_jaccard(per_cluster_jaccard(reference, candidate))

    assert summary["mean_jaccard"] == pytest.approx((1.0 + 0.5 + 0.0) / 3)
    assert summary["median_jaccard"] == pytest.approx(0.5)
    assert summary["min_jaccard"] == pytest.approx(0.0)


def test_compare_partitions_returns_everything() -> None:
    comparison = compare_partitions(REFERENCE, REFERENCE)

    assert comparison["ari"] == pytest.approx(1.0)
    assert comparison["candidate_clusters"] == 3
    assert comparison["match"].mapping == {0: 0, 1: 1, 2: 2}
    assert len(comparison["details"]) == 3


@pytest.mark.parametrize(
    "reference, candidate",
    [
        (np.array([0, 0, 1]), np.array([0, 0])),  # lengths differ
        (np.array([]), np.array([])),  # empty
        (np.array([0, None, 1]), np.array([0, 0, 1])),  # missing label
        (np.array([[0, 1]]), np.array([[0, 1]])),  # not one-dimensional
    ],
)
def test_invalid_partitions_are_rejected(reference, candidate) -> None:
    with pytest.raises(AgreementError):
        compare_partitions(reference, candidate)
