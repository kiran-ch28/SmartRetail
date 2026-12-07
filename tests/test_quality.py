"""Tests for :mod:`ml.quality`."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from ml.quality import (
    EXCLUDE,
    REPORT_ONLY,
    QualityReport,
    apply_quality_rules,
    write_quality_report,
)


def _rule(report: QualityReport, name: str):
    matches = [rule for rule in report.rules if rule.name == name]
    assert len(matches) == 1, f"expected exactly one rule named {name}"
    return matches[0]


def test_counts_every_rule_on_the_synthetic_frame(raw_frame: pd.DataFrame) -> None:
    cleaned, report = apply_quality_rules(raw_frame)

    assert report.rows_in == 12
    assert report.rows_out == len(cleaned) == 7
    assert report.rows_removed == 5

    expected = {
        "missing_customer_id": (1, 1),
        "unparseable_record": (0, 0),
        "cancellation_invoice": (1, 1),
        "negative_quantity_without_c": (1, 1),
        "non_positive_unit_price": (2, 1),
        "exact_duplicate_row": (1, 1),
        "duplicate_invoice_stockcode": (3, 0),
        "missing_description": (1, 0),
    }
    for name, (violating, removed) in expected.items():
        rule = _rule(report, name)
        assert rule.rows_violating == violating, f"{name} global count"
        assert rule.rows_removed == removed, f"{name} sequential count"


def test_non_positive_price_counts_two_but_removes_one(
    raw_frame: pd.DataFrame,
) -> None:
    _, report = apply_quality_rules(raw_frame)
    rule = _rule(report, "non_positive_unit_price")

    # The negative price belongs to the cancellation already removed above it.
    assert rule.rows_violating == 2
    assert rule.rows_removed == 1
    assert rule.action == EXCLUDE


def test_report_reconciles_without_double_counting(
    raw_frame: pd.DataFrame,
) -> None:
    _, report = apply_quality_rules(raw_frame)

    sequential = sum(
        rule.rows_removed for rule in report.rules if rule.action == EXCLUDE
    )
    assert sequential == report.rows_in - report.rows_out
    assert report.reconciled is True


def test_each_row_is_attributed_to_one_exclusion_at_most(
    raw_frame: pd.DataFrame,
) -> None:
    cleaned, report = apply_quality_rules(raw_frame)

    # 5 rows disappear in total, and the sequential counts add up to exactly 5,
    # so no row is attributed to two exclusion rules.
    assert sum(rule.rows_removed for rule in report.rules) == 5
    assert len(raw_frame) - len(cleaned) == 5


def test_duplicate_whose_earlier_copy_is_excluded_is_not_removed_twice() -> None:
    rows = [
        {
            "InvoiceNo": "INV001",
            "StockCode": "A1",
            "Description": "Widget",
            "Quantity": 1,
            "InvoiceDate": "12/1/2011 10:00",
            "UnitPrice": 1.0,
            "CustomerID": None,
            "Country": "United Kingdom",
        }
        for _ in range(2)
    ]
    frame = pd.DataFrame(rows)

    cleaned, report = apply_quality_rules(frame)

    assert len(cleaned) == 0
    assert _rule(report, "missing_customer_id").rows_removed == 2
    # Both copies are already excluded, so the duplicate rule removes nothing...
    assert _rule(report, "exact_duplicate_row").rows_violating == 1
    assert _rule(report, "exact_duplicate_row").rows_removed == 0
    # ...and the totals still reconcile.
    assert report.rows_removed == 2
    assert report.reconciled is True


def test_exact_duplicate_counts_are_measured_independently() -> None:
    """The raw-file count must not be reduced by earlier rules."""
    base = {
        "InvoiceNo": "INV001",
        "StockCode": "A1",
        "Description": "Widget",
        "Quantity": 1,
        "InvoiceDate": "12/1/2011 10:00",
        "UnitPrice": 1.0,
        "CustomerID": "C001",
        "Country": "United Kingdom",
    }
    frame = pd.DataFrame([base, base, base])

    _, report = apply_quality_rules(frame)
    rule = _rule(report, "exact_duplicate_row")

    assert rule.rows_violating == 2
    assert rule.rows_removed == 2


def test_missing_description_rows_are_kept(cleaned_frame: pd.DataFrame) -> None:
    # Description is not used for RFM, so the row survives cleaning.
    assert "C007" in set(cleaned_frame["CustomerID"])


def test_legitimate_split_lines_are_kept(cleaned_frame: pd.DataFrame) -> None:
    split = cleaned_frame.loc[
        (cleaned_frame["InvoiceNo"] == "INV001") & (cleaned_frame["StockCode"] == "A1")
    ]
    # Two distinct quantities for the same invoice and stock code survive.
    assert sorted(split["Quantity"].tolist()) == [2, 7]


def test_report_only_rules_never_remove_rows(raw_frame: pd.DataFrame) -> None:
    _, report = apply_quality_rules(raw_frame)

    report_only = [rule for rule in report.rules if rule.action == REPORT_ONLY]
    assert {rule.name for rule in report_only} == {
        "duplicate_invoice_stockcode",
        "missing_description",
    }
    assert all(rule.rows_removed == 0 for rule in report_only)


def test_cleaning_twice_removes_nothing_further(
    raw_frame: pd.DataFrame,
) -> None:
    cleaned, _ = apply_quality_rules(raw_frame)

    again, second = apply_quality_rules(cleaned)

    assert len(again) == len(cleaned)
    assert second.rows_removed == 0
    assert second.reconciled is True


def test_duplicate_pairs_survive_as_reported(
    raw_frame: pd.DataFrame,
) -> None:
    cleaned, report = apply_quality_rules(raw_frame)

    # Report-only duplicates are counted after cleaning, so the figure matches the
    # retained output rather than the raw file.
    assert report.duplicate_invoice_stockcode_after_cleaning == (
        cleaned.duplicated(subset=["InvoiceNo", "StockCode"], keep="first").sum()
    )


def test_report_is_json_serialisable(cleaned_frame, tmp_path: Path) -> None:
    _, report = apply_quality_rules(cleaned_frame)

    destination = write_quality_report(report, tmp_path / "nested" / "report.json")
    payload = json.loads(destination.read_text(encoding="utf-8"))

    assert payload["rows_in"] == payload["rows_out"]
    assert payload["reconciled"] is True
    assert isinstance(payload["rules"], list)
    assert len(payload["rules"]) == 8


def test_missing_input_column_is_rejected() -> None:
    with pytest.raises(ValueError) as error:
        apply_quality_rules(pd.DataFrame({"InvoiceNo": ["INV001"]}))

    assert "load_transactions" in str(error.value)
