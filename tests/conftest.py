"""Shared fixtures for the pipeline tests.

The synthetic frame below deliberately contains one example of every rule, in a size
small enough that each expected count can be reasoned about by hand:

===============  ==================================================
rows             12
missing CustomerID  1  (row 5)
cancellation     1  (row 6, also negative quantity and negative price)
negative qty     1  (row 7, not a cancellation)
non-positive price  2  (row 6, already a cancellation; row 8, zero price)
exact duplicate  1  (row 9, copy of row 1)
duplicate InvoiceNo+StockCode  3  (rows 9, 10 and 11; rows 10 and 11 are
                 legitimate split lines that must be kept)
missing Description  1  (row 12, kept)
===============  ==================================================

Sequential removals: 1 + 0 + 1 + 1 + 1 + 1 = 5, leaving 7 rows for 5 customers.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

COLUMNS = [
    "InvoiceNo",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "UnitPrice",
    "CustomerID",
    "Country",
]


def _rows() -> list[dict[str, object]]:
    return [
        {
            "InvoiceNo": "INV001",
            "StockCode": "A1",
            "Description": "Widget",
            "Quantity": 2,
            "InvoiceDate": "12/1/2011 10:00",
            "UnitPrice": 10.0,
            "CustomerID": "C001",
            "Country": "United Kingdom",
        },
        {
            "InvoiceNo": "INV001",
            "StockCode": "A2",
            "Description": "Gadget",
            "Quantity": 1,
            "InvoiceDate": "12/1/2011 10:00",
            "UnitPrice": 5.0,
            "CustomerID": "C001",
            "Country": "United Kingdom",
        },
        {
            "InvoiceNo": "INV002",
            "StockCode": "A1",
            "Description": "Widget",
            "Quantity": 3,
            "InvoiceDate": "11/1/2011 09:00",
            "UnitPrice": 10.0,
            "CustomerID": "C002",
            "Country": "United Kingdom",
        },
        {
            "InvoiceNo": "INV003",
            "StockCode": "B1",
            "Description": "Thing",
            "Quantity": 1,
            "InvoiceDate": "10/1/2011 09:00",
            "UnitPrice": 7.5,
            "CustomerID": "C003",
            "Country": "France",
        },
        # 5. missing CustomerID
        {
            "InvoiceNo": "INV004",
            "StockCode": "C1",
            "Description": "Thing",
            "Quantity": 2,
            "InvoiceDate": "12/2/2011 11:00",
            "UnitPrice": 4.0,
            "CustomerID": None,
            "Country": "United Kingdom",
        },
        # 6. cancellation: negative quantity and negative price
        {
            "InvoiceNo": "CINV005",
            "StockCode": "A1",
            "Description": "Widget",
            "Quantity": -1,
            "InvoiceDate": "12/2/2011 12:00",
            "UnitPrice": -10.0,
            "CustomerID": "C001",
            "Country": "United Kingdom",
        },
        # 7. negative quantity without a cancellation
        {
            "InvoiceNo": "INV006",
            "StockCode": "D1",
            "Description": "Thing",
            "Quantity": -2,
            "InvoiceDate": "12/3/2011 09:00",
            "UnitPrice": 3.0,
            "CustomerID": "C004",
            "Country": "United Kingdom",
        },
        # 8. zero price
        {
            "InvoiceNo": "INV007",
            "StockCode": "E1",
            "Description": "Freebie",
            "Quantity": 5,
            "InvoiceDate": "12/3/2011 10:00",
            "UnitPrice": 0.0,
            "CustomerID": "C005",
            "Country": "United Kingdom",
        },
        # 9. exact duplicate of row 1
        {
            "InvoiceNo": "INV001",
            "StockCode": "A1",
            "Description": "Widget",
            "Quantity": 2,
            "InvoiceDate": "12/1/2011 10:00",
            "UnitPrice": 10.0,
            "CustomerID": "C001",
            "Country": "United Kingdom",
        },
        # 10. legitimate split line: same invoice and stock code, different quantity
        {
            "InvoiceNo": "INV001",
            "StockCode": "A1",
            "Description": "Widget",
            "Quantity": 7,
            "InvoiceDate": "12/1/2011 10:00",
            "UnitPrice": 10.0,
            "CustomerID": "C001",
            "Country": "United Kingdom",
        },
        # 11. second legitimate split line on another invoice
        {
            "InvoiceNo": "INV002",
            "StockCode": "A1",
            "Description": "Widget",
            "Quantity": 2,
            "InvoiceDate": "11/1/2011 09:00",
            "UnitPrice": 10.0,
            "CustomerID": "C002",
            "Country": "United Kingdom",
        },
        # 12. missing Description, kept because Description is not used for RFM
        {
            "InvoiceNo": "INV009",
            "StockCode": "F1",
            "Description": None,
            "Quantity": 2,
            "InvoiceDate": "12/5/2011 09:00",
            "UnitPrice": 3.0,
            "CustomerID": "C007",
            "Country": "United Kingdom",
        },
    ]


@pytest.fixture
def raw_frame() -> pd.DataFrame:
    """Unparsed frame, exactly as it would be read from the CSV."""
    return pd.DataFrame(_rows(), columns=COLUMNS)


@pytest.fixture
def raw_csv(tmp_path: Path, raw_frame: pd.DataFrame) -> Path:
    """Write the synthetic frame to a temporary CSV."""
    target = tmp_path / "data.csv"
    raw_frame.to_csv(target, index=False)
    return target


@pytest.fixture
def cleaned_frame(raw_csv: Path) -> pd.DataFrame:
    """Cleaned transaction lines produced by the real ingestion and quality stages."""
    from ml.ingestion import load_transactions
    from ml.quality import apply_quality_rules

    frame, _ = load_transactions(raw_csv)
    cleaned, _ = apply_quality_rules(frame)
    return cleaned


@pytest.fixture
def rfm_frame() -> pd.DataFrame:
    """A small, strictly valid RFM table mirroring the Phase 5 output schema."""
    rows = [
        ("C001", 5, 12, 5000.00, "2011-12-05 10:00:00", "2011-12-05 10:00:00", 80),
        ("C002", 10, 10, 4000.00, "2011-01-02 09:00:00", "2011-12-01 09:00:00", 70),
        ("C003", 120, 3, 800.00, "2011-02-02 09:00:00", "2011-08-12 09:00:00", 20),
        ("C004", 200, 2, 400.00, "2011-03-02 09:00:00", "2011-05-24 09:00:00", 12),
        ("C005", 300, 1, 150.00, "2011-02-14 09:00:00", "2011-02-14 09:00:00", 6),
        ("C006", 350, 1, 90.00, "2011-01-14 09:00:00", "2011-01-14 09:00:00", 3),
    ]
    return pd.DataFrame(
        rows,
        columns=[
            "CustomerID",
            "recency_days",
            "frequency",
            "monetary",
            "first_purchase_date",
            "last_purchase_date",
            "line_items",
        ],
    )
