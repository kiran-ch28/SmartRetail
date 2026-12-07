"""Compare two partitions of the same customers.

Cluster identifiers are arbitrary: repetition A's "cluster 2" may be repetition B's
"cluster 0". Everything here is therefore either label-invariant (ARI, NMI) or explicitly
matched before comparison (Jaccard).

- **Adjusted Rand Index (ARI)** — probability that two random customers are classified the
  same way by both partitions, corrected for chance. 1.0 means identical groupings, 0.0
  means no better than chance.
- **Normalised Mutual Information (NMI)** — how much knowing one partition reduces
  uncertainty about the other, scaled to 0–1. It does not assume equally sized clusters.
- **Jaccard** — for one matched pair of clusters, the share of customers in both relative
  to the union. 1.0 means the cluster is reproduced exactly; 0.0 means no overlap.

ARI and NMI are computed on the whole evaluated population. Jaccard needs a one-to-one
cluster correspondence, found with the Hungarian algorithm on the overlap counts, and is
reported per reference cluster so a single unstable cluster cannot hide behind a good
pooled average.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score

LOGGER = logging.getLogger(__name__)


class AgreementError(ValueError):
    """Two partitions cannot be compared."""


@dataclass(frozen=True)
class ClusterMatch:
    """One-to-one correspondence between reference and candidate clusters."""

    mapping: dict[int, int]
    unmatched_reference: tuple[int, ...]
    unmatched_candidate: tuple[int, ...]

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable representation."""
        return {
            "mapping": {str(key): value for key, value in self.mapping.items()},
            "unmatched_reference": list(self.unmatched_reference),
            "unmatched_candidate": list(self.unmatched_candidate),
        }


@dataclass(frozen=True)
class JaccardDetail:
    """Overlap of one reference cluster with its matched candidate cluster."""

    cluster: int
    matched_cluster: int | None
    #: ``None`` means the cluster has no members in the evaluated population (for example
    #: a reference cluster absent from one activity band). It is recorded explicitly rather
    #: than dropped, and it is not the same as zero overlap.
    jaccard: float | None
    reference_size: int
    matched_size: int
    overlap: int

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable representation."""
        return {
            "cluster": self.cluster,
            "matched_cluster": self.matched_cluster,
            "jaccard": None if self.jaccard is None else round(self.jaccard, 6),
            "reference_size": self.reference_size,
            "matched_size": self.matched_size,
            "overlap": self.overlap,
        }


def _as_labels(
    reference: np.ndarray, candidate: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Validate two label vectors and return them as flat arrays."""
    ref = np.asarray(reference)
    cand = np.asarray(candidate)
    if ref.ndim != 1 or cand.ndim != 1:
        raise AgreementError("Partitions must be one-dimensional label vectors.")
    if len(ref) == 0:
        raise AgreementError("Cannot compare empty partitions.")
    if len(ref) != len(cand):
        raise AgreementError(
            f"Partitions cover different numbers of customers ({len(ref)} vs {len(cand)})."
        )
    if pd.isna(ref).any() or pd.isna(cand).any():
        raise AgreementError("Partitions contain missing cluster assignments.")
    return ref, cand


def adjusted_rand_index(reference: np.ndarray, candidate: np.ndarray) -> float:
    """Return the Adjusted Rand Index between two label vectors.

    Args:
        reference: Reference cluster labels.
        candidate: Candidate cluster labels, same customer order.

    Returns:
        ARI in ``[-0.5, 1.0]``; 1.0 means identical partitions up to relabelling.

    Raises:
        AgreementError: Shapes differ, labels are missing, or the input is empty.
    """
    ref, cand = _as_labels(reference, candidate)
    return float(adjusted_rand_score(ref, cand))


def normalized_mutual_info(reference: np.ndarray, candidate: np.ndarray) -> float:
    """Return the Normalised Mutual Information between two label vectors.

    Args:
        reference: Reference cluster labels.
        candidate: Candidate cluster labels, same customer order.

    Returns:
        NMI in ``[0.0, 1.0]``; 1.0 means the partitions carry identical information.

    Raises:
        AgreementError: Shapes differ, labels are missing, or the input is empty.
    """
    ref, cand = _as_labels(reference, candidate)
    return float(normalized_mutual_info_score(ref, cand))


def match_clusters(reference: np.ndarray, candidate: np.ndarray) -> ClusterMatch:
    """Find the one-to-one cluster correspondence that maximises overlap.

    The Hungarian algorithm is applied to the contingency table of counts, which solves
    the assignment problem exactly for the observed clusters. Reference clusters with no
    partner (when the candidate produced fewer clusters) are reported, not dropped.

    Args:
        reference: Reference cluster labels.
        candidate: Candidate cluster labels, same customer order.

    Returns:
        The matched pairs and any unmatched clusters on either side.

    Raises:
        AgreementError: The partitions are not comparable.
    """
    ref, cand = _as_labels(reference, candidate)
    ref_codes, ref_labels = pd.factorize(ref, sort=True)
    cand_codes, cand_labels = pd.factorize(cand, sort=True)

    table = np.zeros((len(ref_labels), len(cand_labels)), dtype=int)
    np.add.at(table, (ref_codes, cand_codes), 1)

    row_ind, col_ind = linear_sum_assignment(-table)
    mapping = {
        int(ref_labels[row]): int(cand_labels[col])
        for row, col in zip(row_ind, col_ind, strict=True)
    }
    matched_reference = set(mapping)
    matched_candidate = set(mapping.values())

    return ClusterMatch(
        mapping=mapping,
        unmatched_reference=tuple(
            int(label) for label in ref_labels if int(label) not in matched_reference
        ),
        unmatched_candidate=tuple(
            int(label) for label in cand_labels if int(label) not in matched_candidate
        ),
    )


def per_cluster_jaccard(
    reference: np.ndarray,
    candidate: np.ndarray,
    match: ClusterMatch | None = None,
) -> tuple[JaccardDetail, ...]:
    """Return Jaccard overlap for every reference cluster.

    A reference cluster with no matched candidate (the candidate produced fewer clusters)
    is reported with ``jaccard = 0.0`` and ``matched_cluster = None`` — an explicitly
    recorded failure, never a silent omission.

    Args:
        reference: Reference cluster labels.
        candidate: Candidate cluster labels, same customer order.
        match: Precomputed matching; computed here when omitted.

    Returns:
        One :class:`JaccardDetail` per reference cluster, ordered by cluster label.

    Raises:
        AgreementError: The partitions are not comparable.
    """
    ref, cand = _as_labels(reference, candidate)
    correspondence = match or match_clusters(ref, cand)

    details: list[JaccardDetail] = []
    for cluster in sorted(int(label) for label in np.unique(ref)):
        reference_members = ref == cluster
        reference_size = int(reference_members.sum())
        matched_cluster = correspondence.mapping.get(cluster)

        if matched_cluster is None:
            details.append(
                JaccardDetail(
                    cluster=cluster,
                    matched_cluster=None,
                    jaccard=0.0,
                    reference_size=reference_size,
                    matched_size=0,
                    overlap=0,
                )
            )
            continue

        candidate_members = cand == matched_cluster
        matched_size = int(candidate_members.sum())
        overlap = int((reference_members & candidate_members).sum())
        union = reference_size + matched_size - overlap
        details.append(
            JaccardDetail(
                cluster=cluster,
                matched_cluster=matched_cluster,
                jaccard=overlap / union if union else 0.0,
                reference_size=reference_size,
                matched_size=matched_size,
                overlap=overlap,
            )
        )
    return tuple(details)


def summarise_jaccard(details: tuple[JaccardDetail, ...]) -> dict[str, float | None]:
    """Return mean, median and minimum Jaccard across reference clusters."""
    values = np.array(
        [detail.jaccard for detail in details if detail.jaccard is not None],
        dtype=float,
    )
    if len(values) == 0:
        return {
            "mean_jaccard": None,
            "median_jaccard": None,
            "min_jaccard": None,
        }
    return {
        "mean_jaccard": float(values.mean()),
        "median_jaccard": float(np.median(values)),
        "min_jaccard": float(values.min()),
    }


def compare_partitions(
    reference: np.ndarray,
    candidate: np.ndarray,
) -> dict[str, Any]:
    """Compute ARI, NMI, matching and per-cluster Jaccard in one call.

    Args:
        reference: Reference cluster labels.
        candidate: Candidate cluster labels, same customer order.

    Returns:
        A dictionary with pooled metrics, the matching and the Jaccard details.

    Raises:
        AgreementError: The partitions are not comparable.
    """
    ref, cand = _as_labels(reference, candidate)
    match = match_clusters(ref, cand)
    details = per_cluster_jaccard(ref, cand, match)
    summary = summarise_jaccard(details)
    return {
        "ari": adjusted_rand_index(ref, cand),
        "nmi": normalized_mutual_info(ref, cand),
        **summary,
        "match": match,
        "details": details,
        "candidate_clusters": len(np.unique(cand)),
    }
