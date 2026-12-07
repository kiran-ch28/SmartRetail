"""Tests for :mod:`ml.ingestion`."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from ml.ingestion import IngestionError, load_transactions


def test_loads_all_rows_and_columns(raw_csv: Path) -> None:
    frame, summary = load_transactions(raw_csv)

    assert summary.rows == 12
    assert len(frame) == summary.rows
    assert list(frame.columns) == list(summary.columns)
    assert summary.columns == (
        "InvoiceNo",
        "StockCode",
        "Description",
        "Quantity",
        "InvoiceDate",
        "UnitPrice",
        "CustomerID",
        "Country",
    )


def test_parses_invoice_dates_and_reports_the_range(raw_csv: Path) -> None:
    frame, summary = load_transactions(raw_csv)

    assert pd.api.types.is_datetime64_any_dtype(frame["InvoiceDate"])
    assert summary.first_invoice_date == "2011-10-01T09:00:00"
    assert summary.last_invoice_date == "2011-12-05T09:00:00"
    assert summary.unparseable_dates == 0


def test_parses_amounts_as_numbers(raw_csv: Path) -> None:
    frame, _ = load_transactions(raw_csv)

    assert pd.api.types.is_numeric_dtype(frame["Quantity"])
    assert pd.api.types.is_numeric_dtype(frame["UnitPrice"])
    # 2+1+3+1+2-1-2+5+2+7+2+2, including the deliberately invalid rows.
    assert float(frame["Quantity"].sum()) == 24.0
    # 10+5+10+7.5+4-10+3+0+10+10+10+3
    assert float(frame["UnitPrice"].sum()) == 62.5


def test_counts_null_values_by_column(raw_csv: Path) -> None:
    _, summary = load_transactions(raw_csv)

    assert summary.missing_by_column == {"Description": 1, "CustomerID": 1}
    assert summary.malformed_quantities == 0
    assert summary.malformed_prices == 0


def test_preserves_identifiers_that_look_numeric(tmp_path: Path) -> None:
    source = tmp_path / "ids.csv"
    pd.DataFrame(
        [
            {
                "InvoiceNo": "536365",
                "StockCode": "10002",
                "Description": "Postage",
                "Quantity": 1,
                "InvoiceDate": "12/1/2010 8:26",
                "UnitPrice": 1.0,
                "CustomerID": "00178",
                "Country": "United Kingdom",
            }
        ]
    ).to_csv(source, index=False)

    frame, _ = load_transactions(source)

    # Leading zeros survive and no identifier becomes a float.
    assert frame.at[0, "CustomerID"] == "00178"
    assert frame.at[0, "StockCode"] == "10002"
    assert frame.at[0, "InvoiceNo"] == "536365"
    assert isinstance(frame.at[0, "CustomerID"], str)


def test_reports_unparseable_date_without_crashing(tmp_path: Path) -> None:
    source = tmp_path / "bad_date.csv"
    pd.DataFrame(
        [
            {
                "InvoiceNo": "INV001",
                "StockCode": "A1",
                "Description": "Widget",
                "Quantity": 1,
                "InvoiceDate": "not-a-date",
                "UnitPrice": 1.0,
                "CustomerID": "C001",
                "Country": "United Kingdom",
            }
        ]
    ).to_csv(source, index=False)

    frame, summary = load_transactions(source)

    assert summary.unparseable_dates == 1
    assert summary.rows == 1
    assert not frame["InvoiceDate"].notna().any()


def test_reports_malformed_amounts_without_crashing(tmp_path: Path) -> None:
    source = tmp_path / "bad_amount.csv"
    pd.DataFrame(
        [
            {
                "InvoiceNo": "INV001",
                "StockCode": "A1",
                "Description": "Widget",
                "Quantity": "many",
                "InvoiceDate": "12/1/2011 10:00",
                "UnitPrice": "free",
                "CustomerID": "C001",
                "Country": "United Kingdom",
            }
        ]
    ).to_csv(source, index=False)

    frame, summary = load_transactions(source)

    assert summary.malformed_quantities == 1
    assert summary.malformed_prices == 1
    assert len(frame) == summary.rows


def test_missing_required_column_names_the_column(tmp_path: Path) -> None:
    source = tmp_path / "missing_column.csv"
    pd.DataFrame([{"InvoiceNo": "INV001"}]).to_csv(source, index=False)

    with pytest.raises(IngestionError) as error:
        load_transactions(source)

    message = str(error.value)
    assert "missing required column" in message
    assert "Country" in message


def test_missing_file_explains_how_to_get_it(tmp_path: Path) -> None:
    with pytest.raises(IngestionError) as error:
        load_transactions(tmp_path / "absent.csv")

    message = str(error.value)
    assert "not found" in message
    assert "ml.download" in message


def test_empty_file_is_rejected(tmp_path: Path) -> None:
    source = tmp_path / "empty.csv"
    source.write_text("", encoding="utf-8")

    with pytest.raises(IngestionError):
        load_transactions(source)


def test_header_only_file_is_rejected(tmp_path: Path) -> None:
    source = tmp_path / "header_only.csv"
    source.write_text(
        "InvoiceNo,StockCode,Description,Quantity,InvoiceDate,UnitPrice,"
        "CustomerID,Country\n",
        encoding="utf-8",
    )

    with pytest.raises(IngestionError) as error:
        load_transactions(source)

    assert "no records" in str(error.value)
