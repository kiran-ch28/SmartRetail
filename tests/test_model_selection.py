"""Tests for :mod:`ml.model_selection`.

The synthetic table contains three clearly separated customer groups, so the correct
cluster count is known in advance and a wrong selection would be visible.
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest

from ml import config
from ml.features import FeatureError
from ml.model_selection import (
    SelectionError,
    rank_candidates,
    run_model_selection,
    select_candidate,
)


def _rfm_table() -> pd.DataFrame:
    profiles = [
        # recency, frequency, monetary, customers
        (10, 12, 6000.0, 30),
        (120, 3, 700.0, 30),
        (320, 1, 120.0, 30),
    ]
    rows = []
    customer = 0
    rng = np.random.default_rng(3)
    for recency, frequency, monetary, count in profiles:
        for _ in range(count):
            customer += 1
            rows.append(
                {
                    "CustomerID": f"C{customer:04d}",
                    "recency_days": recency + int(rng.integers(-3, 4)),
                    "frequency": max(1, frequency + int(rng.integers(-1, 2))),
                    "monetary": round(monetary * (1 + rng.normal(0, 0.02)), 2),
                    "first_purchase_date": "2011-01-01 09:00:00",
                    "last_purchase_date": "2011-12-01 09:00:00",
                    "line_items": 10,
                }
            )
    return pd.DataFrame(rows)


@pytest.fixture
def synthetic_rfm(tmp_path: Path) -> Path:
    target = tmp_path / "customer_rfm.csv"
    _rfm_table().to_csv(target, index=False)
    return target


def test_selection_finds_the_known_cluster_count(
    synthetic_rfm: Path, tmp_path: Path
) -> None:
    result = run_model_selection(
        rfm_path=synthetic_rfm,
        output_dir=tmp_path / "out",
        model_dir=tmp_path / "models",
        k_values=(2, 3, 4),
    )

    assert result.selected["n_clusters"] == 3
    assert result.selected["algorithm"] == "kmeans"
    assert len(result.clustered) == 90
    assert result.clustered["cluster"].nunique() == 3
    assert result.clustered["CustomerID"].is_unique


def test_every_customer_receives_exactly_one_cluster(
    synthetic_rfm: Path, tmp_path: Path
) -> None:
    result = run_model_selection(
        rfm_path=synthetic_rfm,
        output_dir=tmp_path / "out",
        model_dir=tmp_path / "models",
        k_values=(2, 3),
    )

    clustered = result.clustered
    assert clustered["cluster"].notna().all()
    assert len(clustered) == len(_rfm_table())
    assert int(clustered.groupby("cluster").size().sum()) == len(clustered)


def test_all_candidates_are_retained(synthetic_rfm: Path, tmp_path: Path) -> None:
    result = run_model_selection(
        rfm_path=synthetic_rfm,
        output_dir=tmp_path / "out",
        model_dir=tmp_path / "models",
        k_values=(2, 3, 4),
    )

    experiments = result.experiments
    assert len(experiments) == 6  # 2 algorithms x 3 cluster counts
    assert set(experiments["algorithm"]) == {"kmeans", "agglomerative"}
    assert set(experiments["n_clusters"]) == {2, 3, 4}
    assert experiments["silhouette"].notna().all()
    assert experiments["eligible"].any()


def test_outputs_are_written_and_loadable(synthetic_rfm: Path, tmp_path: Path) -> None:
    result = run_model_selection(
        rfm_path=synthetic_rfm,
        output_dir=tmp_path / "out",
        model_dir=tmp_path / "models",
        k_values=(3,),
    )

    for path in result.paths.values():
        assert Path(path).is_file(), f"missing output: {path}"

    clustered = pd.read_csv(result.paths["clustered_customers"])
    profiles = pd.read_csv(result.paths["cluster_profiles"])
    experiments = pd.read_csv(result.paths["clustering_experiments"])
    selected = json.loads(Path(result.paths["selected_model"]).read_text("utf-8"))

    assert {"CustomerID", "recency_days", "frequency", "monetary", "cluster"} <= set(
        clustered.columns
    )
    assert len(profiles) == selected["selected"]["n_clusters"]
    assert len(experiments) == 2
    assert selected["random_state"] == 42
    assert selected["preprocessing"]["transform"]["monetary"] == "log1p"
    assert selected["dataset"]["customer_id_is_feature"] is False
    assert selected["selected"]["metrics"]["silhouette"] > 0.5

    artifact = joblib.load(result.paths["model_artifact"])
    assert {"model", "scaler", "feature_config", "n_clusters"} <= set(artifact)
    assert len(artifact["model"].labels_) == len(result.prepared.matrix)
    assert artifact["scaler"].transform(result.prepared.matrix).shape == (
        len(result.prepared.matrix),
        3,
    )


def test_profiles_reconcile_with_the_assignment_table(
    synthetic_rfm: Path, tmp_path: Path
) -> None:
    result = run_model_selection(
        rfm_path=synthetic_rfm,
        output_dir=tmp_path / "out",
        model_dir=tmp_path / "models",
        k_values=(3,),
    )

    counts = result.clustered.groupby("cluster").size()
    profiles = result.profiles.set_index("cluster")

    for cluster, size in counts.items():
        assert profiles.at[cluster, "customers"] == size
        members = result.clustered.loc[result.clustered["cluster"] == cluster]
        assert profiles.at[cluster, "monetary_mean"] == pytest.approx(
            members["monetary"].mean(), abs=0.01
        )


def test_a_fixed_seed_reproduces_assignments(
    synthetic_rfm: Path, tmp_path: Path
) -> None:
    first = run_model_selection(
        rfm_path=synthetic_rfm,
        output_dir=tmp_path / "first",
        model_dir=tmp_path / "models-a",
        k_values=(2, 3),
    )
    second = run_model_selection(
        rfm_path=synthetic_rfm,
        output_dir=tmp_path / "second",
        model_dir=tmp_path / "models-b",
        k_values=(2, 3),
    )

    assert (
        Path(first.paths["clustered_customers"]).read_bytes()
        == Path(second.paths["clustered_customers"]).read_bytes()
    )
    assert first.selected["metrics"] == second.selected["metrics"]

    # Runtime differs by nature; every other recorded result must agree.
    ignore_runtime = ["runtime_seconds"]
    pd.testing.assert_frame_equal(
        first.experiments.drop(columns=ignore_runtime),
        second.experiments.drop(columns=ignore_runtime),
    )


def test_invalid_rfm_is_rejected(tmp_path: Path) -> None:
    table = _rfm_table()
    table.loc[0, "monetary"] = -5.0
    source = tmp_path / "bad.csv"
    table.to_csv(source, index=False)

    with pytest.raises(FeatureError) as error:
        run_model_selection(
            rfm_path=source,
            output_dir=tmp_path / "out",
            model_dir=tmp_path / "models",
            k_values=(2,),
        )

    assert "non_positive_monetary" in str(error.value)


def test_tiny_cluster_is_ineligible_and_not_selected() -> None:
    experiments = pd.DataFrame(
        {
            "algorithm": ["kmeans", "kmeans"],
            "parameters": ["{}", "{}"],
            "n_clusters": [3, 4],
            "silhouette": [0.70, 0.40],
            "davies_bouldin": [0.40, 0.80],
            "calinski_harabasz": [900.0, 700.0],
            "inertia": [10.0, 8.0],
            "runtime_seconds": [0.01, 0.01],
            "cluster_sizes": ["[10,10,10]", "[29,1,5,5]"],
            "smallest_share": [0.3333, 0.02],
        }
    )

    ranked = rank_candidates(experiments, min_cluster_share=0.05)
    chosen = select_candidate(ranked)

    # The better-scoring candidate has a 2% cluster, which is not actionable.
    assert ranked.loc[ranked["n_clusters"] == 4, "eligible"].item() is False
    assert bool(chosen["eligible"]) is True
    assert chosen["n_clusters"] == 3


def test_selection_fails_loudly_when_nothing_is_balanced() -> None:
    experiments = pd.DataFrame(
        {
            "algorithm": ["kmeans"],
            "parameters": ["{}"],
            "n_clusters": [5],
            "silhouette": [0.9],
            "davies_bouldin": [0.2],
            "calinski_harabasz": [9000.0],
            "inertia": [1.0],
            "runtime_seconds": [0.01],
            "cluster_sizes": ["[99,1,1,1,1]"],
            "smallest_share": [0.01],
        }
    )

    with pytest.raises(SelectionError) as error:
        select_candidate(rank_candidates(experiments))

    assert "5%" in str(error.value)


@pytest.mark.skipif(
    not config.CUSTOMER_RFM_PATH.is_file(),
    reason="Phase 5 RFM output absent; run `python -m ml.pipeline` to enable.",
)
def test_real_data_selection_produces_a_complete_result(tmp_path: Path) -> None:
    result = run_model_selection(
        output_dir=tmp_path / "out",
        model_dir=tmp_path / "models",
    )

    assert len(result.clustered) == 4_338
    assert len(result.experiments) == 14
    assert result.clustered["cluster"].nunique() == result.selected["n_clusters"]
    assert result.profiles["customers"].sum() == 4_338
    assert result.clustered.loc[:, ["recency_days", "frequency", "monetary"]].equals(
        pd.read_csv(config.CUSTOMER_RFM_PATH).loc[
            :, ["recency_days", "frequency", "monetary"]
        ]
    )
