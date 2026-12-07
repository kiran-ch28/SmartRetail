"""Customer-level Recency, Frequency and Monetary features.

Definitions follow ``docs/PROJECT_SPEC.md`` §7 and ``docs/DATASET_RESEARCH.md`` §5:

- **Recency**: days between the customer's last valid purchase and the configured
  reference date (2011-12-10).
- **Frequency**: number of **distinct valid invoices**, never line items. One order spans
  several rows, so counting lines would inflate Frequency by a factor of about 20.
- **Monetary**: sum of ``Quantity * UnitPrice`` over the customer's valid lines.

Validated inputs are required: a non-positive quantity or price, a missing customer
identifier, or a cancellation must be excluded *before* this module, and this module
raises rather than silently filtering. That keeps the exclusion counts in one place, in
:mod:`ml.quality`, where they can be reported.

Output is exactly one row per customer, with the customer identifier retained for
traceability. No clustering, scaling or transformation is applied here.
"""

from __future__ import annotations

import logging
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd

from ml import config

LOGGER = logging.getLogger(__name__)

RFM_COLUMNS: tuple[str, ...] = (
    "CustomerID",
    "recency_days",
    "frequency",
    "monetary",
    "first_purchase_date",
    "last_purchase_date",
    "line_items",
)


class RFMInputError(ValueError):
    """The input still contains transactions that cannot yield valid RFM values."""


def validate_rfm_input(frame: pd.DataFrame) -> None:
    """Raise :class:`RFMInputError` if any invalid transaction is still present.

    Args:
        frame: Cleaned transaction lines.

    Raises:
        RFMInputError: A required column is missing, or invalid rows remain.
    """
    required = {"InvoiceNo", "Quantity", "InvoiceDate", "UnitPrice", "CustomerID"}
    missing = sorted(required - set(frame.columns))
    if missing:
        raise RFMInputError(f"RFM input is missing required column(s) {missing}.")
    if frame.empty:
        raise RFMInputError("RFM input is empty; there is nothing to aggregate.")

    problems: dict[str, int] = {}
    missing_customer = int(frame["CustomerID"].isna().sum())
    if missing_customer:
        problems["missing_customer_id"] = missing_customer

    bad_dates = int(frame["InvoiceDate"].isna().sum())
    if bad_dates:
        problems["unparseable_invoice_date"] = bad_dates

    bad_quantity = int((frame["Quantity"] <= 0).sum())
    if bad_quantity:
        problems["non_positive_quantity"] = bad_quantity

    bad_price = int((frame["UnitPrice"] <= 0).sum())
    if bad_price:
        problems["non_positive_unit_price"] = bad_price

    cancellations = int(
        frame["InvoiceNo"]
        .astype("string")
        .str.strip()
        .str.upper()
        .str.startswith("C")
        .fillna(False)
        .sum()
    )
    if cancellations:
        problems["cancellation_invoice"] = cancellations

    if problems:
        raise RFMInputError(
            "RFM input still contains invalid transactions "
            f"{problems}. Apply ml.quality.apply_quality_rules first so that the "
            "exclusions are counted and reported rather than silently dropped here."
        )


def compute_rfm(
    frame: pd.DataFrame,
    reference_date: date = config.REFERENCE_DATE,
) -> pd.DataFrame:
    """Aggregate transaction lines into one RFM row per customer.

    Args:
        frame: Cleaned transaction lines, one row per invoice line.
        reference_date: Snapshot date for Recency. Defaults to the fixed configured
            reference date.

    Returns:
        A frame with one row per customer and the columns in :data:`RFM_COLUMNS`,
        sorted by ``CustomerID``.

    Raises:
        RFMInputError: The input is invalid; or the aggregate contains an impossible
            value, which would indicate a defect rather than a data problem.
    """
    validate_rfm_input(frame)

    working = frame.copy()
    working["line_value"] = working["Quantity"].astype(float) * working[
        "UnitPrice"
    ].astype(float)

    grouped = working.groupby("CustomerID", sort=True)
    rfm = pd.DataFrame(
        {
            "first_purchase_date": grouped["InvoiceDate"].min(),
            "last_purchase_date": grouped["InvoiceDate"].max(),
            # distinct invoices, NOT line count: one order spans several lines
            "frequency": grouped["InvoiceNo"].nunique(),
            "monetary": grouped["line_value"].sum().round(2),
            "line_items": grouped.size(),
        }
    ).reset_index()

    reference_timestamp = pd.Timestamp(reference_date)
    rfm["recency_days"] = (reference_timestamp - rfm["last_purchase_date"]).dt.days

    rfm = rfm.loc[:, list(RFM_COLUMNS)].sort_values("CustomerID").reset_index(drop=True)

    _check_aggregate(rfm)
    LOGGER.info(
        "Computed RFM for %d customers from %d lines; frequency median=%s, "
        "monetary median=%.2f, recency range=%d..%d days",
        len(rfm),
        len(frame),
        rfm["frequency"].median(),
        rfm["monetary"].median(),
        int(rfm["recency_days"].min()),
        int(rfm["recency_days"].max()),
    )
    return rfm


def _check_aggregate(rfm: pd.DataFrame) -> None:
    """Raise if the aggregate contains an impossible value."""
    if rfm["CustomerID"].duplicated().any():
        raise RFMInputError(
            "RFM output has more than one row for a customer; aggregation is defective."
        )
    if (rfm["frequency"] < 1).any():
        raise RFMInputError("RFM output contains Frequency below 1.")
    if (rfm["monetary"] <= 0).any():
        raise RFMInputError("RFM output contains non-positive Monetary.")
    if rfm["recency_days"].isna().any() or (rfm["recency_days"] < 0).any():
        raise RFMInputError(
            "RFM output contains a negative or missing Recency; check the reference date."
        )


def rfm_summary(rfm: pd.DataFrame) -> dict[str, Any]:
    """Return distribution statistics for the RFM table.

    Distributions, not only means: Monetary and Frequency are heavy-tailed, and a mean
    alone would misrepresent them.
    """

    def describe(column: str) -> dict[str, float]:
        values = rfm[column].astype(float)
        return {
            "min": round(float(values.min()), 2),
            "p25": round(float(values.quantile(0.25)), 2),
            "median": round(float(values.median()), 2),
            "p75": round(float(values.quantile(0.75)), 2),
            "p99": round(float(values.quantile(0.99)), 2),
            "max": round(float(values.max()), 2),
            "mean": round(float(values.mean()), 2),
        }

    single_invoice = int((rfm["frequency"] == 1).sum())
    return {
        "customers": len(rfm),
        "line_items": int(rfm["line_items"].sum()),
        "recency_days": describe("recency_days"),
        "frequency": describe("frequency"),
        "monetary": describe("monetary"),
        "single_invoice_customers": single_invoice,
        "single_invoice_share_pct": (
            round(single_invoice / len(rfm) * 100, 2) if len(rfm) else 0.0
        ),
    }


def write_rfm(rfm: pd.DataFrame, destination: Path | str) -> Path:
    """Write the RFM table to CSV, creating the parent directory if needed."""
    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    rfm.to_csv(target, index=False)
    return target
