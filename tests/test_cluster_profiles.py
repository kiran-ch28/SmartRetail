"""Tests for :mod:`ml.cluster_profiles`."""

from __future__ import annotations

import pandas as pd
import pytest

from ml.cluster_profiles import (
    PROFILE_COLUMNS,
    ProfileError,
    attach_labels,
    build_cluster_profiles,
    propose_labels,
)

LABELS = [0, 0, 1, 1, 2, 2]


def test_profiles_match_the_assigned_customers(rfm_frame: pd.DataFrame) -> None:
    profiles = build_cluster_profiles(rfm_frame, LABELS).set_index("cluster")

    for cluster in (0, 1, 2):
        members = rfm_frame.loc[[i for i, a in enumerate(LABELS) if a == cluster]]
        assert profiles.at[cluster, "customers"] == len(members)
        assert profiles.at[cluster, "recency_mean"] == pytest.approx(
            members["recency_days"].mean(), abs=0.01
        )
        assert profiles.at[cluster, "frequency_median"] == pytest.approx(
            members["frequency"].median(), abs=0.01
        )
        assert profiles.at[cluster, "monetary_mean"] == pytest.approx(
            members["monetary"].mean(), abs=0.01
        )


def test_profile_sizes_and_shares_reconcile(rfm_frame: pd.DataFrame) -> None:
    profiles = build_cluster_profiles(rfm_frame, LABELS)

    assert list(profiles.columns) == list(PROFILE_COLUMNS)
    assert profiles["customers"].sum() == len(rfm_frame)
    assert profiles["share_pct"].sum() == pytest.approx(100.0, abs=0.05)
    assert profiles["monetary_share_pct"].sum() == pytest.approx(100.0, abs=0.05)


def test_labels_follow_measured_position(rfm_frame: pd.DataFrame) -> None:
    profiles = build_cluster_profiles(rfm_frame, LABELS).set_index("cluster")

    top = profiles.at[0, "proposed_label"]
    middle = profiles.at[1, "proposed_label"]
    bottom = profiles.at[2, "proposed_label"]

    assert "recent" in top and "frequent" in top and "high-value" in top
    assert "moderately recent" in middle and "mid-value" in middle
    assert "lapsed" in bottom and "infrequent" in bottom and "low-value" in bottom
    assert len({top, middle, bottom}) == 3


def test_labels_are_order_independent_of_cluster_numbering(
    rfm_frame: pd.DataFrame,
) -> None:
    relabelled = [2, 2, 1, 1, 0, 0]

    original = build_cluster_profiles(rfm_frame, LABELS).set_index("customers")
    swapped = build_cluster_profiles(rfm_frame, relabelled).set_index("customers")

    assert sorted(original["proposed_label"]) == sorted(swapped["proposed_label"])


def test_descriptions_carry_measured_numbers(rfm_frame: pd.DataFrame) -> None:
    profiles = build_cluster_profiles(rfm_frame, LABELS)

    for _, row in profiles.iterrows():
        assert "customers" in row["description"]
        assert "mean monetary" in row["description"]
        assert str(row["customers"]) in row["description"]


def test_propose_labels_handles_a_single_cluster() -> None:
    from ml.cluster_profiles import ClusterMeans

    labels = propose_labels([ClusterMeans(0, 10.0, 2.0, 100.0)])

    assert labels == {0: "moderately recent moderate frequency mid-value"}


def test_attach_labels_keeps_rfm_values_and_adds_segments(
    rfm_frame: pd.DataFrame,
) -> None:
    profiles = build_cluster_profiles(rfm_frame, LABELS)

    clustered = attach_labels(rfm_frame, LABELS, profiles)

    assert len(clustered) == len(rfm_frame)
    assert clustered["CustomerID"].tolist() == rfm_frame["CustomerID"].tolist()
    assert clustered["monetary"].tolist() == rfm_frame["monetary"].tolist()
    assert clustered["cluster"].tolist() == LABELS

    mapping = dict(zip(profiles["cluster"], profiles["proposed_label"]))
    assert all(
        clustered.loc[clustered["cluster"] == cluster, "segment"].eq(label).all()
        for cluster, label in mapping.items()
    )


def test_length_mismatch_is_rejected(rfm_frame: pd.DataFrame) -> None:
    with pytest.raises(ProfileError) as error:
        build_cluster_profiles(rfm_frame, LABELS[:-1])

    assert "assignments" in str(error.value)


def test_missing_assignment_is_rejected(rfm_frame: pd.DataFrame) -> None:
    with pytest.raises(ProfileError):
        build_cluster_profiles(rfm_frame, [0, 0, 1, 1, 2, None])


def test_missing_column_is_rejected(rfm_frame: pd.DataFrame) -> None:
    with pytest.raises(ProfileError) as error:
        build_cluster_profiles(rfm_frame.drop(columns=["monetary"]), LABELS)

    assert "monetary" in str(error.value)
