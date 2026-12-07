"""Aggregate stability repetitions into summaries, a verdict and a run report.

Interpretation rules are applied exactly as recorded in
:class:`ml.stability.StabilityThresholds`; nothing here adjusts a threshold to fit the
measured values. A good pooled ARI is explicitly not sufficient: the verdict also requires
a tolerable 5th percentile, every matched cluster to retain overlap, and no activity band
to collapse.
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from ml import config

LOGGER = logging.getLogger(__name__)

SUMMARY_COLUMNS: tuple[str, ...] = (
    "experiment_type",
    "repetitions_expected",
    "repetitions_recorded",
    "successful",
    "degraded",
    "failed",
    "mean_ari",
    "median_ari",
    "std_ari",
    "min_ari",
    "max_ari",
    "p05_ari",
    "p95_ari",
    "mean_nmi",
    "median_nmi",
    "mean_jaccard",
    "min_jaccard",
    "mean_sample_size",
    "mean_unique_customers",
    "mean_evaluated_customers",
    "mean_clusters_fitted",
    "total_runtime_seconds",
)

CLUSTER_SUMMARY_COLUMNS: tuple[str, ...] = (
    "experiment_type",
    "cluster",
    "repetitions",
    "mean_jaccard",
    "median_jaccard",
    "min_jaccard",
    "mean_overlap_share",
    "reference_size",
    "missing_match_repetitions",
    "not_evaluated_repetitions",
)


def expected_repetitions(protocol: dict[str, Any]) -> dict[str, int]:
    """Return the expected repetition count per experiment type, from the protocol."""
    expected: dict[str, int] = {
        "seed": int(protocol["seed_repetitions"]),
        "bootstrap": int(protocol["bootstrap_repetitions"]),
    }
    for fraction in protocol["subsample_fractions"]:
        label = f"subsample_{round(float(fraction) * 100)}"
        expected[label] = int(protocol["subsample_repetitions"])
    for band in protocol["activity_bands"]:
        expected[f"activity_band:{band['name']}"] = int(protocol["band_repetitions"])
    return expected


def _safe_percentile(values: np.ndarray, percentile: float) -> float | None:
    if len(values) == 0:
        return None
    return float(np.percentile(values, percentile))


def summarise_experiments(
    experiments: pd.DataFrame,
    expected: dict[str, int],
) -> pd.DataFrame:
    """Aggregate repetition results per experiment type.

    Args:
        experiments: One row per repetition, from ``stability_experiments.csv``.
        expected: Expected repetition count per experiment type.

    Returns:
        One row per experiment type with distribution statistics. Failed and degraded
        repetitions are counted, never silently excluded from the table.
    """
    rows: list[dict[str, Any]] = []
    types = list(dict.fromkeys([*expected, *experiments["experiment_type"].tolist()]))

    for experiment_type in types:
        group = experiments.loc[experiments["experiment_type"] == experiment_type]
        scored = group.loc[group["ari"].notna()]
        ari = scored["ari"].to_numpy(dtype=float)
        nmi = scored["nmi"].to_numpy(dtype=float) if len(scored) else np.array([])
        jaccard = (
            scored["mean_jaccard"].dropna().to_numpy(dtype=float)
            if len(scored)
            else np.array([])
        )
        rows.append(
            {
                "experiment_type": experiment_type,
                "repetitions_expected": int(expected.get(experiment_type, 0)),
                "repetitions_recorded": len(group),
                "successful": int((group["status"] == "ok").sum()),
                "degraded": int((group["status"] == "degraded").sum()),
                "failed": int((group["status"] == "failed").sum()),
                "mean_ari": None if len(ari) == 0 else round(float(ari.mean()), 6),
                "median_ari": None
                if len(ari) == 0
                else round(float(np.median(ari)), 6),
                "std_ari": (
                    None if len(ari) == 0 else round(float(ari.std(ddof=0)), 6)
                ),
                "min_ari": None if len(ari) == 0 else round(float(ari.min()), 6),
                "max_ari": None if len(ari) == 0 else round(float(ari.max()), 6),
                "p05_ari": (
                    None
                    if _safe_percentile(ari, 5) is None
                    else round(_safe_percentile(ari, 5), 6)
                ),
                "p95_ari": (
                    None
                    if _safe_percentile(ari, 95) is None
                    else round(_safe_percentile(ari, 95), 6)
                ),
                "mean_nmi": None if len(nmi) == 0 else round(float(nmi.mean()), 6),
                "median_nmi": (
                    None if len(nmi) == 0 else round(float(np.median(nmi)), 6)
                ),
                "mean_jaccard": (
                    None if len(jaccard) == 0 else round(float(jaccard.mean()), 6)
                ),
                "min_jaccard": (
                    None if len(jaccard) == 0 else round(float(jaccard.min()), 6)
                ),
                "mean_sample_size": round(float(group["sample_size"].mean()), 2),
                "mean_unique_customers": round(
                    float(group["unique_customers"].mean()), 2
                ),
                "mean_evaluated_customers": round(
                    float(group["evaluated_customers"].mean()), 2
                ),
                "mean_clusters_fitted": (
                    None
                    if group["fitted_clusters"].dropna().empty
                    else round(float(group["fitted_clusters"].mean()), 3)
                ),
                "total_runtime_seconds": round(
                    float(group["runtime_seconds"].sum()), 2
                ),
            }
        )

    return pd.DataFrame(rows, columns=list(SUMMARY_COLUMNS))


def summarise_clusters(clusters: pd.DataFrame) -> pd.DataFrame:
    """Aggregate per-cluster Jaccard per experiment type.

    Args:
        clusters: One row per reference cluster per repetition.

    Returns:
        One row per experiment type and reference cluster. A cluster that had no matched
        candidate in some repetitions shows up in ``missing_match_repetitions`` with its
        zero overlaps included in the statistics.
    """
    if clusters.empty:
        return pd.DataFrame(columns=list(CLUSTER_SUMMARY_COLUMNS))

    rows: list[dict[str, Any]] = []
    for (experiment_type, cluster), group in clusters.groupby(
        ["experiment_type", "cluster"], sort=True
    ):
        scored = group.loc[group["jaccard"].notna()]
        values = scored["jaccard"].to_numpy(dtype=float)
        overlap_share = (
            scored["overlap"].to_numpy(dtype=float)
            / scored["reference_size"].to_numpy(dtype=float)
            if len(scored)
            else np.array([])
        )
        rows.append(
            {
                "experiment_type": experiment_type,
                "cluster": int(cluster),
                "repetitions": len(group),
                "mean_jaccard": (
                    None if len(values) == 0 else round(float(values.mean()), 6)
                ),
                "median_jaccard": (
                    None if len(values) == 0 else round(float(np.median(values)), 6)
                ),
                "min_jaccard": (
                    None if len(values) == 0 else round(float(values.min()), 6)
                ),
                "mean_overlap_share": (
                    None
                    if len(overlap_share) == 0
                    else round(float(overlap_share.mean()), 6)
                ),
                "reference_size": (
                    int(scored["reference_size"].max()) if len(scored) else 0
                ),
                "missing_match_repetitions": int(group["matched_cluster"].isna().sum()),
                "not_evaluated_repetitions": int(group["jaccard"].isna().sum()),
            }
        )
    return pd.DataFrame(rows, columns=list(CLUSTER_SUMMARY_COLUMNS))


def assess_stability(
    summary: pd.DataFrame,
    cluster_summary: pd.DataFrame,
    thresholds: dict[str, float],
) -> dict[str, Any]:
    """Apply the pre-agreed thresholds and produce an explicit verdict.

    Args:
        summary: Output of :func:`summarise_experiments`.
        cluster_summary: Output of :func:`summarise_clusters`.
        thresholds: Threshold values recorded in the protocol.

    Returns:
        A dictionary of checks, the pooled values and a verdict string. The verdict is one
        of ``stable``, ``stable_with_failed_repetitions``, ``partially_stable`` or
        ``unstable``.
    """
    pooled_types = [
        "bootstrap",
        *[name for name in summary["experiment_type"] if name.startswith("subsample_")],
    ]
    pooled = summary.loc[summary["experiment_type"].isin(pooled_types)]
    seed_rows = summary.loc[summary["experiment_type"] == "seed"]
    band_rows = summary.loc[summary["experiment_type"].str.startswith("activity_band:")]

    seed_mean = float(seed_rows["mean_ari"].iloc[0]) if len(seed_rows) else None
    pooled_mean = (
        float(pooled["mean_ari"].mean()) if pooled["mean_ari"].notna().any() else None
    )
    pooled_p05 = (
        float(pooled["p05_ari"].min()) if pooled["p05_ari"].notna().any() else None
    )
    band_worst = (
        float(band_rows["mean_ari"].min())
        if band_rows["mean_ari"].notna().any()
        else None
    )

    pooled_clusters = cluster_summary.loc[
        cluster_summary["experiment_type"].isin(pooled_types)
    ]
    cluster_min = (
        float(pooled_clusters["mean_jaccard"].min())
        if not pooled_clusters.empty
        else None
    )

    failed_total = int(summary["failed"].sum())
    degraded_total = int(summary["degraded"].sum())

    checks = {
        "seed_mean_ari": {
            "value": seed_mean,
            "threshold": thresholds["seed_mean_ari"],
            "passed": seed_mean is not None
            and seed_mean >= thresholds["seed_mean_ari"],
        },
        "pooled_mean_ari": {
            "value": pooled_mean,
            "threshold": thresholds["strong_mean_ari"],
            "passed": pooled_mean is not None
            and pooled_mean >= thresholds["strong_mean_ari"],
        },
        "pooled_p05_ari": {
            "value": pooled_p05,
            "threshold": thresholds["minimum_p05_ari"],
            "passed": pooled_p05 is not None
            and pooled_p05 >= thresholds["minimum_p05_ari"],
        },
        "minimum_cluster_jaccard": {
            "value": cluster_min,
            "threshold": thresholds["minimum_cluster_jaccard"],
            "passed": cluster_min is not None
            and cluster_min >= thresholds["minimum_cluster_jaccard"],
        },
        "worst_activity_band_mean_ari": {
            "value": band_worst,
            "threshold": thresholds["acceptable_mean_ari"],
            "passed": band_worst is not None
            and band_worst >= thresholds["acceptable_mean_ari"],
        },
        "no_failed_repetitions": {
            "value": failed_total,
            "threshold": 0,
            "passed": failed_total == 0,
        },
    }

    core = [
        "seed_mean_ari",
        "pooled_mean_ari",
        "pooled_p05_ari",
        "minimum_cluster_jaccard",
        "worst_activity_band_mean_ari",
    ]
    core_passed = all(checks[name]["passed"] for name in core)

    if core_passed and checks["no_failed_repetitions"]["passed"]:
        verdict = "stable"
    elif core_passed:
        verdict = "stable_with_failed_repetitions"
    elif (
        pooled_mean is not None
        and pooled_mean >= thresholds["acceptable_mean_ari"]
        and pooled_p05 is not None
        and pooled_p05 >= thresholds["minimum_p05_ari"]
    ):
        verdict = "partially_stable"
    else:
        verdict = "unstable"

    failed_checks = [name for name, check in checks.items() if not check["passed"]]
    return {
        "verdict": verdict,
        "failed_checks": failed_checks,
        "checks": checks,
        "pooled": {
            "experiment_types": pooled_types,
            "mean_ari": pooled_mean,
            "worst_p05_ari": pooled_p05,
            "minimum_cluster_mean_jaccard": cluster_min,
            "worst_band_mean_ari": band_worst,
        },
        "repetition_health": {
            "failed": failed_total,
            "degraded": degraded_total,
            "recorded": int(summary["repetitions_recorded"].sum()),
            "expected": int(summary["repetitions_expected"].sum()),
        },
    }


def write_stability_outputs(
    experiments: pd.DataFrame,
    clusters: pd.DataFrame,
    protocol: dict[str, Any],
    thresholds: dict[str, float],
    reference_size: int,
    band_sizes: dict[str, int],
    runtimes: dict[str, float],
    output_dir: Path | str = config.PROCESSED_DIR,
) -> dict[str, Any]:
    """Write the summary CSV, cluster CSV and machine-readable report.

    Args:
        experiments: Repetition-level results.
        clusters: Cluster-level Jaccard rows.
        protocol: Protocol description (from :meth:`StabilityProtocol.as_dict`).
        thresholds: Threshold values.
        reference_size: Number of customers in the reference population.
        band_sizes: Customer count per activity band.
        runtimes: Wall-clock seconds per experiment type.
        output_dir: Destination directory (git-ignored).

    Returns:
        The report dictionary, including output paths.
    """
    expected = expected_repetitions(protocol)
    summary = summarise_experiments(experiments, expected)
    cluster_summary = summarise_clusters(clusters)
    assessment = assess_stability(summary, cluster_summary, thresholds)

    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    summary_path = destination / config.STABILITY_SUMMARY_PATH.name
    cluster_summary_path = destination / config.STABILITY_CLUSTER_PATH.name

    summary.to_csv(summary_path, index=False)
    cluster_summary.to_csv(cluster_summary_path, index=False)

    report = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "protocol_fingerprint": experiments["protocol_fingerprint"].iloc[0],
        "dataset": {
            "reference_customers": reference_size,
            "activity_band_sizes": band_sizes,
        },
        "protocol": protocol,
        "thresholds": thresholds,
        "assessment": assessment,
        "experiment_summary": json.loads(summary.to_json(orient="records")),
        "cluster_stability": json.loads(cluster_summary.to_json(orient="records")),
        "runtimes_seconds": runtimes,
        "outputs": {
            "experiments": str(destination / config.STABILITY_EXPERIMENTS_PATH.name),
            "summary": str(summary_path),
            "cluster_stability": str(cluster_summary_path),
            "cluster_details": str(
                destination / config.STABILITY_CLUSTER_DETAILS_PATH.name
            ),
        },
        "notes": [
            "Cluster identifiers are arbitrary; Jaccard is computed after Hungarian matching.",
            "The scaler is refitted inside every repetition on that repetition's sample.",
            "Thresholds were fixed before the experiment and were not adjusted afterwards.",
        ],
    }

    report_path = destination / config.STABILITY_REPORT_PATH.name
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    report["outputs"]["report"] = str(report_path)

    LOGGER.info(
        "Stability verdict: %s (failed checks: %s)",
        assessment["verdict"],
        assessment["failed_checks"] or "none",
    )
    return report
