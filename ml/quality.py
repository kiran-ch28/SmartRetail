"""Apply the documented data-quality rules and count every exclusion.

Rules come from ``docs/DATASET_RESEARCH.md`` §5.2 and ``docs/PROJECT_SPEC.md`` §7.

Two counts are reported for each rule, because they answer different questions:

``rows_violating``
    Rows that break the rule in the **raw** file, measured independently. These are
    comparable with the Phase 4 figures.

``rows_removed``
    Rows this rule actually removes **in sequence**, after earlier rules have already
    removed some of the same rows. Summing these gives exactly
    ``rows_in - rows_out``, so nothing is counted twice.

Reporting only the second number would understate a rule; reporting only the first would
double count. Both are published, and the totals are asserted to reconcile.

No row is dropped silently: every exclusion lands in the report, and every retained row
stays in the cleaned output.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from ml import config

LOGGER = logging.getLogger(__name__)

EXCLUDE = "exclude"
REPORT_ONLY = "report_only"


@dataclass(frozen=True)
class RuleResult:
    """Outcome of one data-quality rule."""

    name: str
    description: str
    action: str
    rows_violating: int
    rows_removed: int
    rows_remaining: int
    baseline_key: str | None = None
    baseline_expected: int | None = None

    @property
    def matches_baseline(self) -> bool | None:
        """Return whether the raw-file count equals the Phase 4 figure, if any."""
        if self.baseline_expected is None:
            return None
        return self.rows_violating == self.baseline_expected

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable representation."""
        return {
            "name": self.name,
            "description": self.description,
            "action": self.action,
            "rows_violating": self.rows_violating,
            "rows_removed": self.rows_removed,
            "rows_remaining": self.rows_remaining,
            "baseline_key": self.baseline_key,
            "baseline_expected": self.baseline_expected,
            "matches_baseline": self.matches_baseline,
        }


@dataclass(frozen=True)
class _Rule:
    """A data-quality rule and how its two counts are measured."""

    name: str
    description: str
    action: str
    baseline_key: str | None
    #: Rows breaking the rule anywhere in the whole input, so this count is
    #: independent of rule order and comparable with the Phase 4 figures.
    global_mask: Callable[[], pd.Series]
    #: Rows this rule removes now, i.e. rows that both break it and are still
    #: remaining. For exact duplicates this must differ from ``global_mask``:
    #: removing an earlier line can promote a later copy, so duplicates have to be
    #: found among the rows that remain, not among all rows.
    removal_mask: Callable[[], pd.Series] | None = None


@dataclass(frozen=True)
class QualityReport:
    """Complete record of what the quality stage did."""

    rows_in: int
    rows_out: int
    rules: tuple[RuleResult, ...]
    duplicate_invoice_stockcode_after_cleaning: int

    @property
    def rows_removed(self) -> int:
        """Total rows removed across all exclusion rules."""
        return self.rows_in - self.rows_out

    @property
    def reconciled(self) -> bool:
        """Whether the sequential removals add up exactly, with no double counting."""
        sequential = sum(
            rule.rows_removed for rule in self.rules if rule.action == EXCLUDE
        )
        return sequential == self.rows_removed

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable representation."""
        return {
            "rows_in": self.rows_in,
            "rows_out": self.rows_out,
            "rows_removed": self.rows_removed,
            "rows_retained_share_pct": (
                round(self.rows_out / self.rows_in * 100, 2) if self.rows_in else 0.0
            ),
            "reconciled": self.reconciled,
            "duplicate_invoice_stockcode_after_cleaning": (
                self.duplicate_invoice_stockcode_after_cleaning
            ),
            "rules": [rule.as_dict() for rule in self.rules],
        }


def _is_cancellation(frame: pd.DataFrame) -> pd.Series:
    """Return a mask of cancellation invoices (``InvoiceNo`` beginning with ``C``)."""
    return (
        frame["InvoiceNo"]
        .astype("string")
        .str.strip()
        .str.upper()
        .str.startswith("C")
        .fillna(False)
        .astype(bool)
    )


def _duplicate_mask(frame: pd.DataFrame, remaining: pd.Series) -> pd.Series:
    """Return a mask of exact duplicate rows *among the currently remaining rows*."""
    mask = pd.Series(False, index=frame.index)
    subset = frame.loc[remaining]
    if not subset.empty:
        mask.loc[subset.index] = subset.duplicated(keep="first")
    return mask


def apply_quality_rules(
    frame: pd.DataFrame,
) -> tuple[pd.DataFrame, QualityReport]:
    """Apply the documented rules and return the cleaned rows plus an audit report.

    Args:
        frame: Raw line items as returned by :func:`ml.ingestion.load_transactions`.

    Returns:
        The retained rows with a reset index, and a :class:`QualityReport` accounting
        for every removed row.

    Raises:
        ValueError: The frame is empty or lacks a column the rules depend on.
    """
    required = {
        "InvoiceNo",
        "StockCode",
        "Quantity",
        "UnitPrice",
        "CustomerID",
        "Description",
    }
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError(
            f"Quality rules need column(s) {missing}; apply them to the output of "
            "ml.ingestion.load_transactions."
        )

    rows_in = len(frame)
    remaining = pd.Series(True, index=frame.index)
    cancellations = _is_cancellation(frame)

    rules: list[_Rule] = [
        _Rule(
            "missing_customer_id",
            "Row has no CustomerID and cannot support customer-level RFM.",
            EXCLUDE,
            "missing_customer_id",
            lambda: frame["CustomerID"].isna(),
        ),
        _Rule(
            "unparseable_record",
            "InvoiceDate or an amount could not be parsed into a usable value.",
            EXCLUDE,
            None,
            lambda: (
                frame["InvoiceDate"].isna()
                | frame["Quantity"].isna()
                | frame["UnitPrice"].isna()
            ),
        ),
        _Rule(
            "cancellation_invoice",
            "InvoiceNo begins with C: the transaction is a cancellation.",
            EXCLUDE,
            "cancellation_invoice",
            lambda: cancellations,
        ),
        _Rule(
            "negative_quantity_without_c",
            "Quantity is not positive on a non-cancellation invoice "
            "(adjustment, damage or stock correction).",
            EXCLUDE,
            "negative_quantity_without_c",
            lambda: (frame["Quantity"] < 0) & ~cancellations,
        ),
        _Rule(
            "non_positive_unit_price",
            "UnitPrice is zero or negative, so the line has no valid monetary value.",
            EXCLUDE,
            "non_positive_unit_price",
            lambda: frame["UnitPrice"] <= 0,
        ),
        _Rule(
            "exact_duplicate_row",
            "Row is an exact duplicate of an earlier line and is dropped once.",
            EXCLUDE,
            "exact_duplicate_rows",
            lambda: frame.duplicated(keep="first"),
            lambda: _duplicate_mask(frame, remaining),
        ),
        _Rule(
            "duplicate_invoice_stockcode",
            "Same InvoiceNo and StockCode appears on several lines. These may be "
            "legitimate split lines, so they are KEPT and only reported.",
            REPORT_ONLY,
            "duplicate_invoice_stockcode",
            lambda: frame.duplicated(subset=["InvoiceNo", "StockCode"], keep="first"),
        ),
        _Rule(
            "missing_description",
            "Description is empty. Not used for RFM, so the row is KEPT and reported.",
            REPORT_ONLY,
            "missing_description",
            lambda: frame["Description"].isna(),
        ),
    ]

    results: list[RuleResult] = []
    for rule in rules:
        violating_global = rule.global_mask()
        removal_mask = rule.removal_mask or rule.global_mask
        violating_now = removal_mask() & remaining
        rows_violating = int(violating_global.sum())
        rows_removed = int(violating_now.sum()) if rule.action == EXCLUDE else 0

        if rule.action == EXCLUDE:
            remaining &= ~violating_now

        expected = (
            getattr(config.EXPECTED_BASELINE, rule.baseline_key)
            if rule.baseline_key is not None
            else None
        )
        results.append(
            RuleResult(
                name=rule.name,
                description=rule.description,
                action=rule.action,
                rows_violating=rows_violating,
                rows_removed=rows_removed,
                rows_remaining=int(remaining.sum()),
                baseline_key=rule.baseline_key,
                baseline_expected=expected,
            )
        )
        LOGGER.info(
            "Quality rule %-30s action=%-11s violating=%-7d removed=%-7d remaining=%d",
            rule.name,
            rule.action,
            rows_violating,
            rows_removed,
            int(remaining.sum()),
        )

    cleaned = frame.loc[remaining].reset_index(drop=True)
    duplicate_pairs_after = int(
        cleaned.duplicated(subset=["InvoiceNo", "StockCode"], keep="first").sum()
    )

    report = QualityReport(
        rows_in=rows_in,
        rows_out=len(cleaned),
        rules=tuple(results),
        duplicate_invoice_stockcode_after_cleaning=duplicate_pairs_after,
    )

    if not report.reconciled:
        raise AssertionError(
            "Quality report does not reconcile: sequential removals "
            f"{sum(r.rows_removed for r in results)} != {report.rows_removed}. "
            "A rule is double counting rows."
        )

    LOGGER.info(
        "Quality stage retained %d of %d rows (%.2f%%); every removal accounted for",
        report.rows_out,
        report.rows_in,
        report.rows_out / report.rows_in * 100 if report.rows_in else 0.0,
    )
    return cleaned, report


def write_quality_report(report: QualityReport, destination: Path | str) -> Path:
    """Write the quality report to JSON, creating the parent directory if needed."""
    import json

    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(report.as_dict(), indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
    )
    return target
