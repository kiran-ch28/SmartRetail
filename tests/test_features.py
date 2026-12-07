"""Tests for :mod:`ml.features`."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ml.features import (
    FEATURE_COLUMNS,
    FeatureConfig,
    FeatureError,
    load_rfm,
    prepare_features,
    transform_features,
    validate_rfm,
)


def test_customer_id_is_never_a_feature(rfm_frame: pd.DataFrame) -> None:
    prepared = prepare_features(rfm_frame)

    assert "CustomerID" not in prepared.feature_names
    assert prepared.matrix.shape == (len(rfm_frame), len(FEATURE_COLUMNS))
    assert prepared.config.as_dict()["customer_id_is_feature"] is False


def test_every_customer_is_kept(rfm_frame: pd.DataFrame) -> None:
    prepared = prepare_features(rfm_frame)

    assert len(prepared.customer_ids) == len(rfm_frame)
    assert prepared.customer_ids.tolist() == rfm_frame["CustomerID"].tolist()
    assert len(prepared.matrix) == len(rfm_frame)


def test_original_values_are_preserved(rfm_frame: pd.DataFrame) -> None:
    prepared = prepare_features(rfm_frame)

    # Values are unchanged; counts are stored as floats for arithmetic.
    pd.testing.assert_frame_equal(
        prepared.original,
        rfm_frame.loc[:, list(FEATURE_COLUMNS)].reset_index(drop=True),
        check_dtype=False,
    )


def test_transformed_features_are_finite(rfm_frame: pd.DataFrame) -> None:
    prepared = prepare_features(rfm_frame)

    assert np.isfinite(prepared.matrix).all()


def test_transform_features_returns_unscaled_values(
    rfm_frame: pd.DataFrame,
) -> None:
    """Stability repetitions fit their own scaler, so the transform must not be scaled."""
    raw, transformed = transform_features(rfm_frame)

    assert transformed["recency_days"].tolist() == raw["recency_days"].tolist()
    assert transformed["monetary"].iloc[0] == pytest.approx(
        np.log1p(raw["monetary"].iloc[0])
    )
    assert transformed["frequency"].iloc[0] == pytest.approx(
        np.log1p(raw["frequency"].iloc[0])
    )
    # Unscaled values keep their original magnitude, unlike the prepared matrix.
    assert transformed["monetary"].max() > 5.0


def test_scaling_standardises_each_feature(rfm_frame: pd.DataFrame) -> None:
    matrix = prepare_features(rfm_frame).matrix

    # Six customers, so population standard deviation is used by StandardScaler.
    assert np.allclose(matrix.mean(axis=0), 0.0, atol=1e-9)
    assert np.allclose(matrix.std(axis=0), 1.0, atol=1e-9)


def test_log1p_reduces_skew_for_heavy_tails(rfm_frame: pd.DataFrame) -> None:
    prepared = prepare_features(rfm_frame)

    assert prepared.skewness_before["monetary"] > prepared.skewness_after["monetary"]
    assert prepared.skewness_before["frequency"] >= prepared.skewness_after["frequency"]


def test_configuration_records_the_transform_per_feature(
    rfm_frame: pd.DataFrame,
) -> None:
    config = prepare_features(rfm_frame).config.as_dict()

    assert config["transform"] == {
        "recency_days": "identity",
        "frequency": "log1p",
        "monetary": "log1p",
    }


def test_a_different_transform_configuration_is_honoured(
    rfm_frame: pd.DataFrame,
) -> None:
    identity = prepare_features(rfm_frame, FeatureConfig(log1p_columns=()))
    logged = prepare_features(rfm_frame)

    assert not np.allclose(identity.matrix, logged.matrix)


@pytest.mark.parametrize(
    "mutate, expected",
    [
        (lambda f: f.assign(monetary=np.nan), "monetary_not_finite"),
        (lambda f: f.assign(recency_days=-1), "negative_recency"),
        (lambda f: f.assign(frequency=0), "frequency_below_one"),
        (lambda f: f.assign(monetary=0.0), "non_positive_monetary"),
        (lambda f: f.assign(CustomerID="C001"), "duplicate_customer_id"),
    ],
)
def test_invalid_values_are_rejected(rfm_frame: pd.DataFrame, mutate, expected) -> None:
    with pytest.raises(FeatureError) as error:
        prepare_features(mutate(rfm_frame))

    assert expected in str(error.value)


def test_missing_column_is_rejected(rfm_frame: pd.DataFrame) -> None:
    with pytest.raises(FeatureError) as error:
        validate_rfm(rfm_frame.drop(columns=["monetary"]))

    assert "monetary" in str(error.value)


def test_empty_table_is_rejected() -> None:
    with pytest.raises(FeatureError):
        validate_rfm(pd.DataFrame(columns=["CustomerID", *FEATURE_COLUMNS]))


def test_single_customer_is_rejected(rfm_frame: pd.DataFrame) -> None:
    with pytest.raises(FeatureError) as error:
        validate_rfm(rfm_frame.head(1))

    assert "At least 2 customers" in str(error.value)


def test_missing_file_explains_how_to_produce_it(tmp_path: Path) -> None:
    with pytest.raises(FeatureError) as error:
        load_rfm(tmp_path / "absent.csv")

    assert "ml.pipeline" in str(error.value)
