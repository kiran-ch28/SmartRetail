"""Compare candidate clusterings, select one, and write the Phase 6 outputs.

Method
------
Every combination of algorithm (k-means, Ward agglomerative) and cluster count
``k = 2…8`` is fitted on the same prepared matrix, then scored with silhouette,
Davies–Bouldin and Calinski–Harabasz. All 14 results are retained, including the losers,
so the choice can be audited.

Selection rule, fixed before the run and applied unchanged:

1. **Balance constraint.** A candidate whose smallest cluster holds less than 5 % of
   customers is ineligible. A five-customer "segment" is not a segment a retailer can act
   on, however good its silhouette.
2. **Composite rank.** Among eligible candidates, each metric is ranked (silhouette high is
   better, Davies–Bouldin low is better, Calinski–Harabasz high is better) and the mean rank
   is taken. No single metric decides.
3. **Tie-break**, in order: higher silhouette, fewer clusters, the project's primary
   algorithm (k-means) before the alternative. Fewer clusters is preferred because it is
   simpler to explain and less likely to be an artefact; the algorithm preference only
   applies when measured quality is identical, which happens when both methods find the
   same partition.

Because the rule is written down before the numbers are seen, it cannot be bent to favour a
preferred answer. If nothing lands in a defensible place, the honest outcome is to report
that — not to relax the constraint.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from ml import config
from ml.cluster_profiles import attach_labels, build_cluster_profiles
from ml.clustering import SUPPORTED_ALGORITHMS, ClusteringResult, fit_algorithm
from ml.evaluation import evaluate_partition
from ml.features import FeatureConfig, PreparedFeatures, load_rfm, prepare_features

LOGGER = logging.getLogger(__name__)

#: Candidate cluster counts. 2 is the minimum meaningful split; 8 is where retail RFM
#: segments stop being distinguishable with a median frequency of 2.
K_VALUES: tuple[int, ...] = tuple(range(2, 9))
RANDOM_STATE = 42
MIN_CLUSTER_SHARE = 0.05

DEFAULT_FEATURE_CONFIG = FeatureConfig()

SELECTION_CRITERIA = (
    "smallest cluster share >= 5%; then mean rank over silhouette (descending), "
    "Davies-Bouldin (ascending) and Calinski-Harabasz (descending); "
    "tie-break: higher silhouette, fewer clusters, primary algorithm (k-means) first"
)

#: Lower is better in the final tie-break. Declared once so the preference is visible.
ALGORITHM_PREFERENCE: dict[str, int] = {"kmeans": 0, "agglomerative": 1}


class SelectionError(RuntimeError):
    """No candidate clustering is defensible."""


@dataclass(frozen=True)
class ModelSelectionResult:
    """Everything the Phase 6 run produced."""

    experiments: pd.DataFrame
    selected: dict[str, Any]
    profiles: pd.DataFrame
    clustered: pd.DataFrame
    prepared: PreparedFeatures
    random_state: int
    paths: dict[str, str]

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable summary without per-customer values."""
        return {
            "selected": self.selected,
            "customers": len(self.clustered),
            "random_state": self.random_state,
            "paths": dict(self.paths),
        }


def run_experiments(
    prepared: PreparedFeatures,
    k_values: tuple[int, ...] = K_VALUES,
    random_state: int = RANDOM_STATE,
) -> tuple[pd.DataFrame, dict[tuple[str, int], ClusteringResult]]:
    """Fit and score every algorithm / cluster-count combination.

    Args:
        prepared: Prepared feature matrix.
        k_values: Candidate cluster counts.
        random_state: Seed passed to stochastic algorithms.

    Returns:
        A results table with one row per candidate, and the fitted results keyed by
        ``(algorithm, n_clusters)`` so the selected model need not be refitted.

    Raises:
        ml.features.FeatureError: The feature matrix is unusable.
    """
    rows: list[dict[str, Any]] = []
    fitted: dict[tuple[str, int], ClusteringResult] = {}

    for algorithm in SUPPORTED_ALGORITHMS:
        for n_clusters in k_values:
            result = fit_algorithm(
                algorithm, prepared.matrix, n_clusters, random_state=random_state
            )
            metrics = evaluate_partition(prepared.matrix, result.labels)
            fitted[(algorithm, n_clusters)] = result
            rows.append(
                {
                    "algorithm": algorithm,
                    "parameters": json.dumps(result.parameters, sort_keys=True),
                    "n_clusters": metrics.n_clusters,
                    "silhouette": round(metrics.silhouette, 6),
                    "davies_bouldin": round(metrics.davies_bouldin, 6),
                    "calinski_harabasz": round(metrics.calinski_harabasz, 3),
                    "inertia": (
                        None if result.inertia is None else round(result.inertia, 3)
                    ),
                    "runtime_seconds": round(result.runtime_seconds, 4),
                    "cluster_sizes": json.dumps(list(metrics.cluster_sizes)),
                    "smallest_share": round(metrics.smallest_share, 4),
                }
            )
        LOGGER.info("Finished %s over k=%s", algorithm, list(k_values))

    experiments = pd.DataFrame(rows)
    return experiments, fitted


def rank_candidates(
    experiments: pd.DataFrame,
    min_cluster_share: float = MIN_CLUSTER_SHARE,
) -> pd.DataFrame:
    """Add eligibility, per-metric ranks and the composite rank to the results.

    Args:
        experiments: Output of :func:`run_experiments`.
        min_cluster_share: Smallest acceptable share for a cluster.

    Returns:
        The table with ``eligible``, three rank columns and ``mean_rank``.
    """
    ranked = experiments.copy()
    ranked["eligible"] = ranked["smallest_share"] >= min_cluster_share

    eligible = ranked["eligible"]
    ranked["rank_silhouette"] = ranked["silhouette"].rank(ascending=False, method="min")
    ranked["rank_davies_bouldin"] = ranked["davies_bouldin"].rank(
        ascending=True, method="min"
    )
    ranked["rank_calinski_harabasz"] = ranked["calinski_harabasz"].rank(
        ascending=False, method="min"
    )
    rank_columns = [
        "rank_silhouette",
        "rank_davies_bouldin",
        "rank_calinski_harabasz",
    ]
    # Ranks are computed over all candidates so the table shows every position, but the
    # composite score is only meaningful among eligible ones.
    ranked["mean_rank"] = ranked[rank_columns].mean(axis=1).where(eligible)
    return ranked


def select_candidate(ranked: pd.DataFrame) -> pd.Series:
    """Return the highest-ranked eligible candidate.

    Args:
        ranked: Output of :func:`rank_candidates`.

    Returns:
        The selected row.

    Raises:
        SelectionError: No candidate satisfies the balance constraint.
    """
    eligible = ranked.loc[ranked["eligible"]].copy()
    if eligible.empty:
        raise SelectionError(
            "No candidate clustering satisfies the minimum cluster share of "
            f"{MIN_CLUSTER_SHARE:.0%}. Report this rather than relaxing the constraint: "
            "the data may not support distinct actionable segments at any k in range."
        )

    eligible["algorithm_preference"] = eligible["algorithm"].map(ALGORITHM_PREFERENCE)
    ordered = eligible.sort_values(
        by=["mean_rank", "silhouette", "n_clusters", "algorithm_preference"],
        ascending=[True, False, True, True],
        kind="mergesort",
    )
    return ordered.iloc[0]


def _now() -> str:
    return datetime.now(tz=UTC).isoformat()


def run_model_selection(
    rfm_path: Path | str = config.CUSTOMER_RFM_PATH,
    output_dir: Path | str = config.PROCESSED_DIR,
    model_dir: Path | str = config.MODEL_ARTIFACT_DIR,
    k_values: tuple[int, ...] = K_VALUES,
    random_state: int = RANDOM_STATE,
    feature_config: FeatureConfig = DEFAULT_FEATURE_CONFIG,
    min_cluster_share: float = MIN_CLUSTER_SHARE,
) -> ModelSelectionResult:
    """Run the full Phase 6 comparison, selection, profiling and output writing.

    Args:
        rfm_path: Customer RFM table produced by Phase 5.
        output_dir: Directory for the CSV and JSON outputs.
        model_dir: Directory for the fitted model artefact (git-ignored).
        k_values: Candidate cluster counts.
        random_state: Seed for stochastic steps.
        feature_config: Transformation and scaling configuration.
        min_cluster_share: Balance constraint used in selection.

    Returns:
        A :class:`ModelSelectionResult` describing the run.

    Raises:
        ml.features.FeatureError: The RFM table is invalid.
        SelectionError: No candidate is defensible.
    """
    rfm = load_rfm(rfm_path)
    prepared = prepare_features(rfm, feature_config)

    experiments, fitted = run_experiments(prepared, k_values, random_state)
    ranked = rank_candidates(experiments, min_cluster_share)
    chosen = select_candidate(ranked)

    algorithm = str(chosen["algorithm"])
    n_clusters = int(chosen["n_clusters"])
    fitted_result = fitted[(algorithm, n_clusters)]

    profiles = build_cluster_profiles(rfm, fitted_result.labels)
    clustered = attach_labels(rfm, fitted_result.labels, profiles)

    metrics = evaluate_partition(prepared.matrix, fitted_result.labels)

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    clustered_path = out_dir / config.CLUSTERED_CUSTOMERS_PATH.name
    profiles_path = out_dir / config.CLUSTER_PROFILES_PATH.name
    experiments_path = out_dir / config.EXPERIMENTS_PATH.name
    selected_path = out_dir / config.SELECTED_MODEL_PATH.name

    clustered.to_csv(clustered_path, index=False)
    profiles.to_csv(profiles_path, index=False)
    ranked.to_csv(experiments_path, index=False)

    artifact_dir = Path(model_dir)
    artifact_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = artifact_dir / config.MODEL_ARTIFACT_PATH.name
    joblib.dump(
        {
            "algorithm": algorithm,
            "model": fitted_result.model,
            "scaler": prepared.scaler,
            "feature_config": feature_config.as_dict(),
            "n_clusters": n_clusters,
            "random_state": random_state,
        },
        artifact_path,
    )

    selected = {
        "algorithm": algorithm,
        "parameters": fitted_result.parameters,
        "n_clusters": n_clusters,
        "metrics": metrics.as_dict(),
        "cluster_sizes": [int(size) for size in metrics.cluster_sizes],
        "inertia": (
            None if fitted_result.inertia is None else round(fitted_result.inertia, 3)
        ),
        "runtime_seconds": round(fitted_result.runtime_seconds, 4),
        "selection": {
            "criteria": SELECTION_CRITERIA,
            "minimum_cluster_share": min_cluster_share,
            "eligible_candidates": int(ranked["eligible"].sum()),
            "considered_candidates": len(ranked),
            "mean_rank": float(chosen["mean_rank"]),
            "rank_silhouette": float(chosen["rank_silhouette"]),
            "rank_davies_bouldin": float(chosen["rank_davies_bouldin"]),
            "rank_calinski_harabasz": float(chosen["rank_calinski_harabasz"]),
        },
    }

    payload = {
        "generated_at": _now(),
        "dataset": {
            "rfm_path": str(rfm_path),
            "customers": len(clustered),
            "features": list(prepared.feature_names),
            "customer_id_is_feature": False,
        },
        "preprocessing": {
            **feature_config.as_dict(),
            "skewness_before": prepared.skewness_before,
            "skewness_after": prepared.skewness_after,
        },
        "random_state": random_state,
        "candidate_models": {
            "algorithms": list(SUPPORTED_ALGORITHMS),
            "k_values": list(k_values),
            "experiments": len(ranked),
        },
        "selected": selected,
        # to_json/loads converts numpy scalars to plain Python types for json.dumps.
        "cluster_profiles": json.loads(
            profiles.loc[
                :, ["cluster", "customers", "share_pct", "proposed_label"]
            ].to_json(orient="records")
        ),
        "artifact_path": str(artifact_path),
        "notes": [
            "Cluster numbers are arbitrary identifiers, not rankings.",
            (
                "Proposed labels are heuristic descriptors of measured position "
                "relative to dataset quartiles; they are not ground truth."
            ),
            "Stability across seeds and resamples is Phase 7 work and is not measured here.",
        ],
    }
    selected_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    LOGGER.info(
        "Selected %s with k=%d (silhouette %.4f, DB %.4f); sizes %s",
        algorithm,
        n_clusters,
        metrics.silhouette,
        metrics.davies_bouldin,
        list(metrics.cluster_sizes),
    )

    return ModelSelectionResult(
        experiments=ranked,
        selected=selected,
        profiles=profiles,
        clustered=clustered,
        prepared=prepared,
        random_state=random_state,
        paths={
            "clustered_customers": str(clustered_path),
            "cluster_profiles": str(profiles_path),
            "clustering_experiments": str(experiments_path),
            "selected_model": str(selected_path),
            "model_artifact": str(artifact_path),
        },
    )


def main() -> None:
    """Run Phase 6 with project defaults and print the measured comparison."""
    logging.basicConfig(
        level=logging.INFO, format="%(levelname)s %(name)s: %(message)s"
    )
    result = run_model_selection()
    print(
        json.dumps(
            {
                "selected": result.selected,
                "paths": result.paths,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
