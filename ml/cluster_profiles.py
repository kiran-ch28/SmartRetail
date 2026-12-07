"""Describe what each cluster actually contains.

Profiles are computed from the **original, untransformed** RFM values, never from the
scaled matrix: the scaled space is where distances are measured, but it is not where a
stakeholder can read a spend figure.

Cluster numbers are arbitrary identifiers produced by the algorithm. They are not rankings,
and nothing in this module implies an order.

Proposed segment labels are derived by ranking the clusters on each dimension and picking a
word for the top, middle and bottom position (see :func:`propose_labels`). They therefore
describe measured, relative position *within this run* — not an absolute threshold and not a
business claim. The numbers in the same table are the evidence for the words.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import pandas as pd

LOGGER = logging.getLogger(__name__)

PROFILE_COLUMNS: tuple[str, ...] = (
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
)

#: Words for the lowest, middle and highest position on each dimension. Recency is
#: inverted: the lowest mean recency (most recently active) is the favourable end.
RECENCY_WORDS: tuple[str, str, str] = ("recent", "moderately recent", "lapsed")
FREQUENCY_WORDS: tuple[str, str, str] = (
    "frequent",
    "moderate frequency",
    "infrequent",
)
MONETARY_WORDS: tuple[str, str, str] = ("high-value", "mid-value", "low-value")


class ProfileError(ValueError):
    """The assignments cannot be profiled."""


@dataclass(frozen=True)
class ClusterMeans:
    """Per-cluster means used to order clusters before naming them."""

    cluster: int
    recency_mean: float
    frequency_mean: float
    monetary_mean: float


def _tier_word(rank: int, count: int, words: tuple[str, str, str]) -> str:
    """Return the word for a cluster's rank on one dimension.

    ``rank`` is 1 for the most favourable position (lowest recency, highest frequency,
    highest monetary). With two clusters only the two ends are used; with three or more,
    interior ranks take the middle word.
    """
    if count <= 1:
        return words[1]
    if rank == 1:
        return words[0]
    if rank == count:
        return words[2]
    return words[1]


def propose_labels(means: list[ClusterMeans]) -> dict[int, str]:
    """Derive a descriptive label per cluster from its measured position.

    Ranks are computed across the clusters of this run: recency ascending (most recent
    first), frequency and monetary descending (highest first). A label therefore always
    states a relative ordering that the profile table lets a reader verify.

    Args:
        means: Per-cluster RFM means.

    Returns:
        Mapping from cluster identifier to a label such as ``"recent frequent high-value"``.
    """
    if not means:
        raise ProfileError("No clusters to label.")
    count = len(means)

    recency_order = sorted(means, key=lambda item: item.recency_mean)
    frequency_order = sorted(means, key=lambda item: item.frequency_mean, reverse=True)
    monetary_order = sorted(means, key=lambda item: item.monetary_mean, reverse=True)

    recency_rank = {
        item.cluster: rank for rank, item in enumerate(recency_order, start=1)
    }
    frequency_rank = {
        item.cluster: rank for rank, item in enumerate(frequency_order, start=1)
    }
    monetary_rank = {
        item.cluster: rank for rank, item in enumerate(monetary_order, start=1)
    }

    return {
        item.cluster: " ".join(
            (
                _tier_word(recency_rank[item.cluster], count, RECENCY_WORDS),
                _tier_word(frequency_rank[item.cluster], count, FREQUENCY_WORDS),
                _tier_word(monetary_rank[item.cluster], count, MONETARY_WORDS),
            )
        )
        for item in means
    }


def _describe(stats: dict[str, Any]) -> str:
    """Return a one-sentence, number-bearing description of a cluster."""
    return (
        f"{stats['customers']} customers ({stats['share_pct']:.1f}% of the population); "
        f"mean recency {stats['recency_mean']:.1f} days, mean frequency "
        f"{stats['frequency_mean']:.2f} invoices, mean monetary "
        f"£{stats['monetary_mean']:,.2f}."
    )


def build_cluster_profiles(
    rfm: pd.DataFrame,
    labels: pd.Series | pd.Index | list[int] | Any,
) -> pd.DataFrame:
    """Build one row of measured statistics per cluster.

    Args:
        rfm: Customer-level RFM table with original values.
        labels: One cluster assignment per customer, in the same order as ``rfm``.

    Returns:
        A profile table with one row per cluster, ordered by cluster label.

    Raises:
        ProfileError: Lengths differ, required columns are missing, or assignments are
            missing.
    """
    required = {"CustomerID", "recency_days", "frequency", "monetary"}
    missing = sorted(required - set(rfm.columns))
    if missing:
        raise ProfileError(f"RFM table is missing required column(s) {missing}.")

    assignments = pd.Series(list(labels))
    if len(assignments) != len(rfm):
        raise ProfileError(
            f"Received {len(assignments)} assignments for {len(rfm)} customers."
        )
    if assignments.isna().any():
        raise ProfileError("Some customers have no cluster assignment.")

    frame = rfm.reset_index(drop=True).copy()
    frame["cluster"] = assignments.to_numpy()

    total_customers = len(frame)
    total_monetary = float(frame["monetary"].sum())

    stats: list[dict[str, Any]] = []
    for cluster, group in frame.groupby("cluster", sort=True):
        customers = len(group)
        cluster_total = float(group["monetary"].sum())
        stats.append(
            {
                "cluster": int(cluster),
                "customers": customers,
                "share_pct": round(customers / total_customers * 100, 2),
                "recency_mean": round(float(group["recency_days"].mean()), 2),
                "recency_median": round(float(group["recency_days"].median()), 2),
                "recency_p25": round(float(group["recency_days"].quantile(0.25)), 2),
                "recency_p75": round(float(group["recency_days"].quantile(0.75)), 2),
                "frequency_mean": round(float(group["frequency"].mean()), 2),
                "frequency_median": round(float(group["frequency"].median()), 2),
                "frequency_p25": round(float(group["frequency"].quantile(0.25)), 2),
                "frequency_p75": round(float(group["frequency"].quantile(0.75)), 2),
                "monetary_mean": round(float(group["monetary"].mean()), 2),
                "monetary_median": round(float(group["monetary"].median()), 2),
                "monetary_p25": round(float(group["monetary"].quantile(0.25)), 2),
                "monetary_p75": round(float(group["monetary"].quantile(0.75)), 2),
                "monetary_total": round(cluster_total, 2),
                "monetary_share_pct": (
                    round(cluster_total / total_monetary * 100, 2)
                    if total_monetary
                    else 0.0
                ),
            }
        )

    means = [
        ClusterMeans(
            cluster=row["cluster"],
            recency_mean=row["recency_mean"],
            frequency_mean=row["frequency_mean"],
            monetary_mean=row["monetary_mean"],
        )
        for row in stats
    ]
    labels_by_cluster = propose_labels(means)

    for row in stats:
        row["proposed_label"] = labels_by_cluster[row["cluster"]]
        row["description"] = _describe(row)

    profiles = pd.DataFrame(stats, columns=list(PROFILE_COLUMNS))

    if int(profiles["customers"].sum()) != total_customers:
        raise ProfileError(
            "Cluster sizes do not sum to the customer count; assignments are inconsistent."
        )

    LOGGER.info(
        "Profiled %d clusters over %d customers; sizes %s",
        len(profiles),
        total_customers,
        profiles["customers"].tolist(),
    )
    return profiles


def attach_labels(
    rfm: pd.DataFrame,
    labels: pd.Series | pd.Index | list[int] | Any,
    profiles: pd.DataFrame,
) -> pd.DataFrame:
    """Attach cluster assignments and proposed labels to the customer rows.

    Original RFM values are preserved unchanged so the output can be audited.

    Args:
        rfm: Customer-level RFM table.
        labels: One assignment per customer.
        profiles: Output of :func:`build_cluster_profiles`.

    Returns:
        A copy of ``rfm`` with ``cluster`` and ``segment`` columns appended.
    """
    frame = rfm.reset_index(drop=True).copy()
    frame["cluster"] = pd.Series(list(labels)).to_numpy()
    label_map = dict(zip(profiles["cluster"], profiles["proposed_label"]))
    frame["segment"] = frame["cluster"].map(label_map)
    return frame
