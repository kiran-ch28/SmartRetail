"""Tests for :mod:`ml.stability` and :mod:`ml.stability_report`.

The full 280-repetition experiment is deliberately not run here: unit tests use small
synthetic data, and one integration test runs a reduced protocol against the real RFM table.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ml import config
from ml.stability import (
    ACTIVITY_BANDS,
    RepetitionRecord,
    StabilityError,
    StabilityProtocol,
    StabilityThresholds,
    StabilityWriter,
    band_membership,
    bootstrap_indices,
    build_experiments,
    fit_pipeline,
    run_repetition,
    run_stability,
    subsample_indices,
)
from ml.stability_report import (
    assess_stability,
    expected_repetitions,
    summarise_clusters,
    summarise_experiments,
    write_stability_outputs,
)


def _blobs(per_group: int = 30) -> np.ndarray:
    """Three well-separated groups in the transformed feature space."""
    rng = np.random.default_rng(5)
    centres = ((0.2, 0.5, 6.0), (2.0, 2.0, 6.5), (4.5, 3.5, 7.5))
    return np.vstack(
        [rng.normal(loc=centre, scale=0.05, size=(per_group, 3)) for centre in centres]
    )


def _reference_labels(data: np.ndarray) -> np.ndarray:
    pipeline = fit_pipeline(data, n_clusters=3, n_init=10, seed=42)
    return pipeline.assign(data)


# --- sampling -----------------------------------------------------------------


def test_bootstrap_keeps_size_and_multiplicity() -> None:
    first = bootstrap_indices(50, np.random.default_rng(1))
    second = bootstrap_indices(50, np.random.default_rng(1))
    third = bootstrap_indices(50, np.random.default_rng(2))

    assert len(first) == 50
    assert len(np.unique(first)) < 50  # duplicates are expected with replacement
    assert np.array_equal(first, second)
    assert not np.array_equal(first, third)


def test_subsample_is_without_replacement() -> None:
    indices = subsample_indices(100, 0.8, np.random.default_rng(3))

    assert len(indices) == 80
    assert len(np.unique(indices)) == 80
    assert indices.max() < 100


@pytest.mark.parametrize("fraction", [0.0, 1.0, -0.5, 1.5])
def test_invalid_subsample_fraction_is_rejected(fraction: float) -> None:
    with pytest.raises(StabilityError):
        subsample_indices(100, fraction, np.random.default_rng(0))


# --- refitting ----------------------------------------------------------------


def test_scaler_is_refitted_on_the_repetition_sample() -> None:
    data = _blobs()
    global_scaler = fit_pipeline(data, 3, 10, 42).scaler
    sample_scaler = fit_pipeline(data[:30], 3, 10, 42).scaler

    # A scaler fitted on the full population would standardise the sample differently;
    # equality here would mean the repetition leaked the global fit.
    assert not np.allclose(global_scaler.mean_, sample_scaler.mean_)
    assert not np.allclose(global_scaler.scale_, sample_scaler.scale_)


def test_fit_is_reproducible_for_a_fixed_seed() -> None:
    data = _blobs()

    first = fit_pipeline(data, 3, 10, seed=7)
    second = fit_pipeline(data, 3, 10, seed=7)

    assert np.array_equal(first.assign(data), second.assign(data))
    assert np.allclose(first.scaler.mean_, second.scaler.mean_)


def test_fit_rejects_too_few_distinct_rows() -> None:
    data = np.zeros((10, 3))

    with pytest.raises(StabilityError):
        fit_pipeline(data, 3, 10, 42)


# --- repetitions --------------------------------------------------------------


def test_repetition_scores_the_whole_reference_population() -> None:
    data = _blobs()
    reference = _reference_labels(data)
    protocol = StabilityProtocol()
    plan = build_experiments(
        protocol,
        len(data),
        {
            "single_invoice": np.arange(10),
            "occasional_2_4": np.arange(10, 30),
            "regular_5_14": np.arange(30, 60),
            "frequent_15_plus": np.arange(60, 90),
        },
    )[0]

    record, details = run_repetition(plan, data, reference, protocol)

    assert record.status == "ok"
    assert record.evaluated_customers == len(data)
    assert record.ari == pytest.approx(1.0)
    assert len(details) == 3
    assert sum(detail.reference_size for detail in details) == len(data)


def test_failed_repetition_is_recorded_not_dropped() -> None:
    data = _blobs()
    data[1] = data[0]
    data[2] = data[0]
    reference = _reference_labels(_blobs())
    protocol = StabilityProtocol()
    plan = build_experiments(
        protocol,
        len(data),
        {
            "single_invoice": np.arange(10),
            "occasional_2_4": np.arange(10, 30),
            "regular_5_14": np.arange(30, 60),
            "frequent_15_plus": np.arange(60, 90),
        },
    )[0]
    # Force a sample with a single distinct row.
    failing = plan.__class__(
        experiment_type="seed",
        repetition=0,
        seed=42,
        sample_indices=np.array([0, 0, 0]),
        evaluation_indices=np.arange(len(data)),
    )

    record, details = run_repetition(failing, data, reference, protocol)

    assert record.status == "failed"
    assert record.error is not None
    assert record.ari is None
    assert details == ()


# --- protocol and bands -------------------------------------------------------


def test_band_membership_covers_every_customer() -> None:
    frequency = pd.Series([1, 1, 2, 4, 5, 14, 15, 99])

    bands = band_membership(frequency)

    assert set(bands) == {band.name for band in ACTIVITY_BANDS}
    assert sum(len(indices) for indices in bands.values()) == len(frequency)
    assert bands["single_invoice"].tolist() == [0, 1]
    assert bands["frequent_15_plus"].tolist() == [6, 7]


def test_band_with_too_few_customers_is_rejected() -> None:
    with pytest.raises(StabilityError):
        band_membership(pd.Series([1, 2, 3]))


def test_experiment_plan_matches_the_protocol() -> None:
    protocol = StabilityProtocol(
        seed_repetitions=2,
        bootstrap_repetitions=3,
        subsample_repetitions=2,
        band_repetitions=4,
        subsample_fractions=(0.8, 0.5),
    )
    bands = {
        "single_invoice": np.arange(10),
        "occasional_2_4": np.arange(10, 20),
    }

    plans = build_experiments(protocol, 100, bands)

    assert len(plans) == 2 + 3 + 2 * 2 + 2 * 4
    types = [plan.experiment_type for plan in plans]
    assert types.count("seed") == 2
    assert types.count("subsample_80") == 2
    assert types.count("activity_band:single_invoice") == 4

    seed_plans = [plan for plan in plans if plan.experiment_type == "seed"]
    assert [plan.seed for plan in seed_plans] == [42, 43]
    assert all(plan.sample_indices.tolist() == list(range(100)) for plan in seed_plans)

    band_plans = [
        plan for plan in plans if plan.experiment_type.startswith("activity_band")
    ]
    # Bands are fitted on the full population but scored on their own members.
    assert all(len(plan.sample_indices) == 100 for plan in band_plans)
    assert {len(plan.evaluation_indices) for plan in band_plans} == {10}


def test_protocol_fingerprint_is_stable_and_sensitive() -> None:
    first = StabilityProtocol()
    second = StabilityProtocol()

    assert first.fingerprint == second.fingerprint
    assert first.fingerprint != StabilityProtocol(seed_repetitions=11).fingerprint


# --- writer and resumption ----------------------------------------------------


def _record() -> RepetitionRecord:
    return RepetitionRecord(
        experiment_type="seed",
        repetition=0,
        seed=42,
        sample_size=10,
        unique_customers=10,
        evaluated_customers=10,
        status="ok",
        error=None,
        fitted_clusters=3,
        ari=1.0,
        nmi=1.0,
        mean_jaccard=1.0,
        median_jaccard=1.0,
        min_jaccard=1.0,
        cluster_sizes="[3, 3, 4]",
        runtime_seconds=0.01,
    )


def test_writer_resumes_without_duplicating_rows(tmp_path: Path) -> None:
    experiments = tmp_path / "experiments.csv"
    clusters = tmp_path / "clusters.csv"
    record = _record()

    writer = StabilityWriter(experiments, clusters, "fp-test")
    writer.append(record, ())
    writer.append(record, ())

    resumed = StabilityWriter(experiments, clusters, "fp-test")

    assert resumed.is_complete("seed", 0)
    assert not resumed.is_complete("seed", 1)
    assert len(pd.read_csv(experiments)) == 2


def test_writer_refuses_a_different_protocol(tmp_path: Path) -> None:
    experiments = tmp_path / "experiments.csv"
    clusters = tmp_path / "clusters.csv"
    StabilityWriter(experiments, clusters, "fp-one").append(_record(), ())

    with pytest.raises(StabilityError):
        StabilityWriter(experiments, clusters, "fp-two")


def test_writer_refuses_to_overwrite_without_resume(tmp_path: Path) -> None:
    experiments = tmp_path / "experiments.csv"
    clusters = tmp_path / "clusters.csv"
    StabilityWriter(experiments, clusters, "fp-test").append(_record(), ())

    with pytest.raises(StabilityError):
        StabilityWriter(experiments, clusters, "fp-test", resume=False)


# --- summaries and verdict ----------------------------------------------------


def _summary_frame(ari_values: list[float], failed: int = 0) -> pd.DataFrame:
    rows = [
        {
            "experiment_type": "seed",
            "mean_ari": float(np.mean(ari_values)),
            "p05_ari": float(np.percentile(ari_values, 5)),
            "failed": failed,
            "degraded": 0,
            "repetitions_recorded": len(ari_values) + failed,
            "repetitions_expected": len(ari_values) + failed,
        }
    ]
    for name in ("bootstrap", "subsample_80", "subsample_50"):
        rows.append(
            {
                "experiment_type": name,
                "mean_ari": 0.8,
                "p05_ari": 0.7,
                "failed": 0,
                "degraded": 0,
                "repetitions_recorded": 10,
                "repetitions_expected": 10,
            }
        )
    for band in ACTIVITY_BANDS:
        rows.append(
            {
                "experiment_type": f"activity_band:{band.name}",
                "mean_ari": 0.8,
                "p05_ari": 0.7,
                "failed": 0,
                "degraded": 0,
                "repetitions_recorded": 5,
                "repetitions_expected": 5,
            }
        )
    return pd.DataFrame(rows)


def _cluster_frame(mean_jaccard: float = 0.9) -> pd.DataFrame:
    rows = []
    for name in ("bootstrap", "subsample_80", "subsample_50"):
        for cluster in (0, 1, 2):
            rows.append(
                {
                    "experiment_type": name,
                    "cluster": cluster,
                    "mean_jaccard": mean_jaccard,
                }
            )
    return pd.DataFrame(rows)


def test_experiment_summary_statistics_are_correct() -> None:
    experiments = pd.DataFrame(
        {
            "experiment_type": ["seed", "seed", "seed", "seed"],
            "repetition": [0, 1, 2, 3],
            "status": ["ok", "ok", "ok", "failed"],
            "ari": [1.0, 0.9, 0.8, np.nan],
            "nmi": [1.0, 0.9, 0.8, np.nan],
            "mean_jaccard": [1.0, 0.9, 0.8, np.nan],
            "sample_size": [10, 10, 10, 10],
            "unique_customers": [10, 10, 10, 10],
            "evaluated_customers": [10, 10, 10, 10],
            "fitted_clusters": [3, 3, 3, np.nan],
            "runtime_seconds": [0.1, 0.1, 0.1, 0.1],
        }
    )

    summary = summarise_experiments(experiments, {"seed": 4})
    row = summary.set_index("experiment_type").loc["seed"]

    assert row["repetitions_recorded"] == 4
    assert row["successful"] == 3
    assert row["failed"] == 1
    assert row["mean_ari"] == pytest.approx(0.9)
    assert row["median_ari"] == pytest.approx(0.9)
    assert row["min_ari"] == pytest.approx(0.8)
    assert row["max_ari"] == pytest.approx(1.0)


def test_cluster_summary_counts_missing_matches() -> None:
    clusters = pd.DataFrame(
        {
            "experiment_type": ["bootstrap", "bootstrap", "bootstrap"],
            "cluster": [0, 0, 0],
            "jaccard": [1.0, 0.8, 0.0],
            "overlap": [10, 8, 0],
            "reference_size": [10, 10, 10],
            "matched_cluster": [0, 0, None],
        }
    )

    summary = summarise_clusters(clusters)

    assert summary.loc[0, "repetitions"] == 3
    assert summary.loc[0, "mean_jaccard"] == pytest.approx(0.6)
    assert summary.loc[0, "min_jaccard"] == pytest.approx(0.0)
    assert summary.loc[0, "missing_match_repetitions"] == 1


def test_verdict_is_stable_when_every_criterion_passes() -> None:
    summary = _summary_frame([1.0, 0.99, 0.98])

    assessment = assess_stability(
        summary, _cluster_frame(0.95), StabilityThresholds().as_dict()
    )

    assert assessment["verdict"] == "stable"
    assert assessment["failed_checks"] == []


def test_verdict_is_partially_stable_when_the_pooled_mean_is_moderate() -> None:
    summary = _summary_frame([0.99, 0.98])
    summary.loc[
        summary["experiment_type"].isin(["bootstrap", "subsample_80", "subsample_50"]),
        "mean_ari",
    ] = 0.68
    summary.loc[
        summary["experiment_type"].isin(["bootstrap", "subsample_80", "subsample_50"]),
        "p05_ari",
    ] = 0.60

    assessment = assess_stability(
        summary, _cluster_frame(0.85), StabilityThresholds().as_dict()
    )

    assert assessment["verdict"] == "partially_stable"
    assert "pooled_mean_ari" in assessment["failed_checks"]


def test_verdict_is_unstable_when_agreement_is_low() -> None:
    summary = _summary_frame([0.4, 0.35])
    summary.loc[
        summary["experiment_type"].isin(["bootstrap", "subsample_80", "subsample_50"]),
        "mean_ari",
    ] = 0.35
    summary.loc[
        summary["experiment_type"].isin(["bootstrap", "subsample_80", "subsample_50"]),
        "p05_ari",
    ] = 0.2

    assessment = assess_stability(
        summary, _cluster_frame(0.3), StabilityThresholds().as_dict()
    )

    assert assessment["verdict"] == "unstable"
    assert "pooled_mean_ari" in assessment["failed_checks"]


def test_expected_repetitions_matches_the_protocol() -> None:
    protocol = StabilityProtocol()
    expected = expected_repetitions(protocol.as_dict())

    assert expected["seed"] == 10
    assert expected["bootstrap"] == 50
    assert expected["subsample_80"] == 50
    assert expected["subsample_50"] == 50
    assert expected["activity_band:single_invoice"] == 30
    assert sum(expected.values()) == 10 + 50 + 50 + 50 + 30 * 4


@pytest.mark.skipif(
    not config.CUSTOMER_RFM_PATH.is_file()
    or not config.CLUSTERED_CUSTOMERS_PATH.is_file(),
    reason="Phase 5/6 outputs absent; run the pipeline and model selection first.",
)
def test_reduced_protocol_on_real_data_writes_outputs(tmp_path: Path) -> None:
    protocol = StabilityProtocol(
        seed_repetitions=1,
        bootstrap_repetitions=1,
        subsample_repetitions=1,
        band_repetitions=1,
    )

    run = run_stability(output_dir=tmp_path, protocol=protocol)
    report = write_stability_outputs(
        experiments=run.experiments,
        clusters=run.clusters,
        protocol=run.protocol.as_dict(),
        thresholds=run.thresholds.as_dict(),
        reference_size=run.reference_size,
        band_sizes=run.band_sizes,
        runtimes=run.runtimes,
        output_dir=tmp_path,
    )

    assert len(run.experiments) == 8
    assert run.experiments["evaluated_customers"].max() == 4338
    assert run.reference_size == 4338

    for key in (
        "experiments",
        "summary",
        "cluster_stability",
        "cluster_details",
        "report",
    ):
        assert Path(report["outputs"][key]).is_file()

    # The aggregated file must not overwrite the per-repetition detail rows.
    details = pd.read_csv(report["outputs"]["cluster_details"])
    assert len(details) == 8 * 3
    assert "matched_cluster" in details.columns
    assert "repetitions" not in details.columns

    summary = pd.read_csv(report["outputs"]["summary"])
    assert len(summary) == 8
    assert (summary["failed"] == 0).all()

    payload = json.loads(Path(report["outputs"]["report"]).read_text(encoding="utf-8"))
    assert payload["assessment"]["verdict"] in {
        "stable",
        "stable_with_failed_repetitions",
        "partially_stable",
        "unstable",
    }
    assert payload["protocol"]["n_clusters"] == 3
