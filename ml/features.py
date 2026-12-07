"""Prepare the RFM table for clustering: validation, transform and scaling.

The feature space is deliberately small and fixed:

- ``recency_days`` — used as measured; it is bounded and roughly symmetric.
- ``frequency`` — ``log1p`` transformed. Frequency is a small integer count with a long
  right tail (median 2, maximum 209), so raw values would let a handful of accounts
  dominate every distance.
- ``monetary`` — ``log1p`` transformed. Monetary spans 3.75 to 280,206.02, a ratio of
  about 75,000; without a transform one wholesaler owns a cluster.

Both shapes are *measured* on the real table (see :attr:`PreparedFeatures.skewness`) rather
than assumed, and the measured skewness before and after the transform is carried into the
run record so the choice can be audited.

``CustomerID`` is never a feature. It is carried alongside the matrix only so assignments
can be traced back to customers.

The scaler is fitted on the customers supplied to :func:`prepare_features`. In Phase 7's
stability repetitions it must be fitted *inside* each repetition; this module therefore
returns the fitted scaler rather than applying a global one implicitly.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from ml import config

LOGGER = logging.getLogger(__name__)

#: Model features, in a fixed order. ``CustomerID`` is intentionally absent.
FEATURE_COLUMNS: tuple[str, ...] = ("recency_days", "frequency", "monetary")
#: Heavy-tailed features that receive ``log1p`` before scaling.
LOG1P_COLUMNS: tuple[str, ...] = ("frequency", "monetary")


class FeatureError(ValueError):
    """The RFM table cannot safely be turned into a feature matrix."""


@dataclass(frozen=True)
class FeatureConfig:
    """How the feature matrix is built. Recorded with every experiment."""

    log1p_columns: tuple[str, ...] = LOG1P_COLUMNS
    scaler: str = "standard"

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable description of the preprocessing."""
        return {
            "features": list(FEATURE_COLUMNS),
            "transform": {
                column: "log1p" if column in self.log1p_columns else "identity"
                for column in FEATURE_COLUMNS
            },
            "scaling": "StandardScaler (z-score), fitted on the analysed customers",
            "customer_id_is_feature": False,
        }


@dataclass(frozen=True)
class PreparedFeatures:
    """Feature matrix plus everything needed to interpret and reproduce it."""

    customer_ids: pd.Series
    matrix: np.ndarray
    feature_names: tuple[str, ...]
    original: pd.DataFrame
    config: FeatureConfig
    scaler: StandardScaler
    skewness_before: dict[str, float]
    skewness_after: dict[str, float]

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable summary (no per-customer values)."""
        return {
            "customers": int(self.matrix.shape[0]),
            "features": list(self.feature_names),
            "config": self.config.as_dict(),
            "skewness_before": self.skewness_before,
            "skewness_after": self.skewness_after,
        }


def load_rfm(path: Path | str = config.CUSTOMER_RFM_PATH) -> pd.DataFrame:
    """Load the Phase 5 customer RFM table.

    Args:
        path: Location of ``customer_rfm.csv``.

    Returns:
        The RFM table.

    Raises:
        FeatureError: The file is missing or unreadable.
    """
    source = Path(path)
    if not source.is_file():
        raise FeatureError(
            f"RFM table not found at {source}. Run `python -m ml.pipeline` first; "
            "customer-level outputs are generated, not committed."
        )
    try:
        return pd.read_csv(source)
    except (OSError, pd.errors.ParserError) as error:
        raise FeatureError(
            f"RFM table could not be read ({source}): {error}"
        ) from error


def validate_rfm(rfm: pd.DataFrame) -> None:
    """Raise :class:`FeatureError` if the RFM table cannot produce valid features.

    The rules mirror those enforced when the table was written, so a corrupted or
    hand-edited file is rejected instead of being silently repaired. No customer is
    dropped to make clustering easier.

    Args:
        rfm: Customer-level RFM table.

    Raises:
        FeatureError: A required column is missing, a value is invalid, identifiers are
            duplicated, or there are too few customers to cluster.
    """
    required = {"CustomerID", *FEATURE_COLUMNS}
    missing = sorted(required - set(rfm.columns))
    if missing:
        raise FeatureError(f"RFM table is missing required column(s) {missing}.")
    if rfm.empty:
        raise FeatureError("RFM table is empty; there is nothing to cluster.")

    problems: dict[str, int] = {}
    for column in FEATURE_COLUMNS:
        values = pd.to_numeric(rfm[column], errors="coerce")
        not_finite = int((~np.isfinite(values)).sum())
        if not_finite:
            problems[f"{column}_not_finite"] = not_finite

    if rfm["CustomerID"].isna().any():
        problems["missing_customer_id"] = int(rfm["CustomerID"].isna().sum())
    if rfm["CustomerID"].duplicated().any():
        problems["duplicate_customer_id"] = int(rfm["CustomerID"].duplicated().sum())
    if (pd.to_numeric(rfm["recency_days"], errors="coerce") < 0).any():
        problems["negative_recency"] = int((rfm["recency_days"] < 0).sum())
    if (pd.to_numeric(rfm["frequency"], errors="coerce") < 1).any():
        problems["frequency_below_one"] = int((rfm["frequency"] < 1).sum())
    if (pd.to_numeric(rfm["monetary"], errors="coerce") <= 0).any():
        problems["non_positive_monetary"] = int((rfm["monetary"] <= 0).sum())

    if problems:
        raise FeatureError(
            f"RFM table contains invalid values {problems}. Fix the upstream data "
            "rather than dropping customers here."
        )
    if len(rfm) < 2:
        raise FeatureError(
            f"At least 2 customers are required to cluster; found {len(rfm)}."
        )


def transform_features(
    rfm: pd.DataFrame,
    feature_config: FeatureConfig = FeatureConfig(),
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Validate the RFM table and apply the feature transforms without scaling.

    Scaling is deliberately left out so a caller can fit its own scaler on a subsample.
    Phase 7's stability repetitions must fit the scaler inside each repetition; reusing a
    scaler fitted on the full population would leak information and make agreement look
    better than it is.

    Args:
        rfm: Customer-level RFM table, one row per customer.
        feature_config: Transformation configuration.

    Returns:
        A pair of frames in the same row order: the original RFM values, and the
        transformed (``log1p`` where configured) values ready for scaling.

    Raises:
        FeatureError: The table is invalid or a transform produced a non-finite value.
    """
    validate_rfm(rfm)

    frame = rfm.copy()
    for column in FEATURE_COLUMNS:
        frame[column] = pd.to_numeric(frame[column], errors="raise").astype(float)

    raw = frame.loc[:, list(FEATURE_COLUMNS)].reset_index(drop=True)
    transformed = raw.copy()
    for column in feature_config.log1p_columns:
        transformed[column] = np.log1p(transformed[column])

    if not np.isfinite(transformed.to_numpy(dtype=float)).all():
        raise FeatureError(
            "Transformed features contain non-finite values; check the RFM inputs."
        )
    return raw, transformed


def prepare_features(
    rfm: pd.DataFrame,
    feature_config: FeatureConfig = FeatureConfig(),
) -> PreparedFeatures:
    """Validate, transform and scale the RFM table.

    Args:
        rfm: Customer-level RFM table, one row per customer.
        feature_config: Transformation and scaling configuration.

    Returns:
        A :class:`PreparedFeatures` holding the scaled matrix, the customer identifiers in
        the same row order, the original RFM values for interpretation, and the fitted
        scaler.

    Raises:
        FeatureError: The table is invalid, or scaling produced a non-finite value.
    """
    raw, transformed = transform_features(rfm, feature_config)

    matrix = transformed.to_numpy(dtype=float)
    scaler = StandardScaler().fit(matrix)
    scaled = scaler.transform(matrix)
    if not np.isfinite(scaled).all():
        raise FeatureError("Scaling produced non-finite values.")

    skewness_before = {
        column: round(float(raw[column].skew()), 3) for column in FEATURE_COLUMNS
    }
    skewness_after = {
        column: round(float(transformed[column].skew()), 3)
        for column in FEATURE_COLUMNS
    }

    if len(scaled) != len(raw):
        # A guard against future edits that quietly filter rows.
        raise FeatureError(
            f"Feature preparation changed the customer count "
            f"({len(raw)} -> {len(scaled)}); customers must never be dropped here."
        )

    LOGGER.info(
        "Prepared %d customers x %d features (log1p: %s); skewness %s -> %s",
        scaled.shape[0],
        scaled.shape[1],
        ", ".join(feature_config.log1p_columns),
        skewness_before,
        skewness_after,
    )
    return PreparedFeatures(
        customer_ids=rfm["CustomerID"].reset_index(drop=True),
        matrix=scaled,
        feature_names=FEATURE_COLUMNS,
        original=raw.reset_index(drop=True),
        config=feature_config,
        scaler=scaler,
        skewness_before=skewness_before,
        skewness_after=skewness_after,
    )
