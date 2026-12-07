"""Tests for :mod:`ml.rfm`."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from ml.rfm import (
    RFM_COLUMNS,
    RFMInputError,
    _check_aggregate,
    compute_rfm,
    rfm_summary,
    validate_rfm_input,
    write_rfm,
)


def test_computes_one_row_per_customer(cleaned_frame: pd.DataFrame) -> None:
    rfm = compute_rfm(cleaned_frame)

    # C004 and C005 have only invalid transactions, so they have no RFM row.
    assert len(rfm) == 4
    assert list(rfm.columns) == list(RFM_COLUMNS)
    assert not rfm["CustomerID"].duplicated().any()
    assert rfm["CustomerID"].tolist() == sorted(rfm["CustomerID"].tolist())


def test_frequency_counts_distinct_invoices_not_lines(
    cleaned_frame: pd.DataFrame,
) -> None:
    rfm = compute_rfm(cleaned_frame).set_index("CustomerID")

    # C001 has three retained lines but only one invoice; C002 has two lines
    # across one invoice.
    assert rfm.at["C001", "frequency"] == 1
    assert rfm.at["C001", "line_items"] == 3
    assert rfm.at["C002", "frequency"] == 1
    assert rfm.at["C002", "line_items"] == 2


def test_monetary_sums_quantity_times_price(cleaned_frame: pd.DataFrame) -> None:
    rfm = compute_rfm(cleaned_frame).set_index("CustomerID")

    assert rfm.at["C001", "monetary"] == 95.0  # 2*10 + 1*5 + 7*10
    assert rfm.at["C002", "monetary"] == 50.0  # 3*10 + 2*10
    assert rfm.at["C003", "monetary"] == 7.5
    assert rfm.at["C007", "monetary"] == 6.0


def test_recency_counts_days_from_the_reference_date(
    cleaned_frame: pd.DataFrame,
) -> None:
    rfm = compute_rfm(cleaned_frame).set_index("CustomerID")

    # Reference date is 2011-12-10; last purchases are 12-01 10:00, 11-01 09:00,
    # 10-01 09:00 and 12-05 09:00. Recency is whole days, so the partial day is
    # discarded rather than rounded up.
    assert rfm.at["C001", "recency_days"] == 8
    assert rfm.at["C002", "recency_days"] == 38
    assert rfm.at["C003", "recency_days"] == 69
    assert rfm.at["C007", "recency_days"] == 4


def test_recency_follows_an_explicit_reference_date(
    cleaned_frame: pd.DataFrame,
) -> None:
    rfm = compute_rfm(cleaned_frame, reference_date=date(2011, 12, 11))
    rfm = rfm.set_index("CustomerID")

    assert rfm.at["C001", "recency_days"] == 9
    assert rfm.at["C007", "recency_days"] == 5


def test_default_reference_date_is_the_phase_5_decision(
    cleaned_frame: pd.DataFrame,
) -> None:
    from ml import config

    assert config.REFERENCE_DATE == date(2011, 12, 10)
    assert (
        compute_rfm(cleaned_frame)["recency_days"].tolist()
        == compute_rfm(cleaned_frame, config.REFERENCE_DATE)["recency_days"].tolist()
    )


def test_keeps_first_and_last_purchase_dates(cleaned_frame: pd.DataFrame) -> None:
    rfm = compute_rfm(cleaned_frame).set_index("CustomerID")

    assert rfm.at["C001", "first_purchase_date"] == pd.Timestamp("2011-12-01 10:00")
    assert rfm.at["C001", "last_purchase_date"] == pd.Timestamp("2011-12-01 10:00")


@pytest.mark.parametrize(
    "mutate, expected",
    [
        (lambda f: f.assign(CustomerID=None), "missing_customer_id"),
        (lambda f: f.assign(Quantity=-1), "non_positive_quantity"),
        (lambda f: f.assign(UnitPrice=0.0), "non_positive_unit_price"),
        (lambda f: f.assign(InvoiceNo="C" + f["InvoiceNo"]), "cancellation_invoice"),
    ],
)
def test_rejects_invalid_transactions_instead_of_filtering(
    cleaned_frame: pd.DataFrame, mutate, expected: str
) -> None:
    invalid = mutate(cleaned_frame)

    with pytest.raises(RFMInputError) as error:
        compute_rfm(invalid)

    assert expected in str(error.value)
    assert "ml.quality" in str(error.value)


def test_rejects_unparseable_dates(cleaned_frame: pd.DataFrame) -> None:
    invalid = cleaned_frame.assign(InvoiceDate=pd.NaT)

    with pytest.raises(RFMInputError) as error:
        compute_rfm(invalid)

    assert "unparseable_invoice_date" in str(error.value)


def test_rejects_an_empty_frame() -> None:
    with pytest.raises(RFMInputError):
        compute_rfm(pd.DataFrame())


def test_rejects_a_missing_column(cleaned_frame: pd.DataFrame) -> None:
    with pytest.raises(RFMInputError) as error:
        validate_rfm_input(cleaned_frame.drop(columns=["UnitPrice"]))

    assert "UnitPrice" in str(error.value)


def test_rejects_an_impossible_aggregate() -> None:
    broken = pd.DataFrame(
        {
            "CustomerID": ["C001", "C001"],
            "frequency": [1, 1],
            "monetary": [1.0, 1.0],
            "recency_days": [0, 0],
        }
    )

    with pytest.raises(RFMInputError):
        _check_aggregate(broken)


def test_rejects_negative_recency() -> None:
    broken = pd.DataFrame(
        {
            "CustomerID": ["C001"],
            "frequency": [1],
            "monetary": [1.0],
            "recency_days": [-1],
        }
    )

    with pytest.raises(RFMInputError):
        _check_aggregate(broken)


def test_summary_describes_distributions(cleaned_frame: pd.DataFrame) -> None:
    rfm = compute_rfm(cleaned_frame)
    summary = rfm_summary(rfm)

    assert summary["customers"] == 4
    assert summary["line_items"] == 7
    assert summary["frequency"]["max"] == 1.0
    assert summary["monetary"]["max"] == 95.0
    assert summary["recency_days"]["min"] == 4.0
    assert summary["single_invoice_customers"] == 4
    assert summary["single_invoice_share_pct"] == 100.0


def test_writes_the_rfm_table(cleaned_frame: pd.DataFrame, tmp_path: Path) -> None:
    rfm = compute_rfm(cleaned_frame)
    destination = write_rfm(rfm, tmp_path / "nested" / "rfm.csv")

    written = pd.read_csv(destination)
    assert list(written.columns) == list(RFM_COLUMNS)
    assert len(written) == len(rfm)
