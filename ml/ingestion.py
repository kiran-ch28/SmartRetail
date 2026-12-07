"""Load the raw retail transaction file and validate its structure.

This module is the only place that reads the raw CSV. It validates structure and types
and produces an :class:`IngestionSummary`; it applies **no** business rules. Cleaning
belongs to :mod:`ml.quality`, so raw input and cleaned output stay separate.

Malformed *structure* (missing columns, unreadable file) raises :class:`IngestionError`.
Malformed *values* (an unparseable date or a non-numeric amount) do not crash the run:
they are coerced to null, counted in the summary, and excluded later by a counted rule
in :mod:`ml.quality`.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from ml import config

LOGGER = logging.getLogger(__name__)


class IngestionError(ValueError):
    """The raw file is missing, unreadable, or lacks required structure."""


@dataclass(frozen=True)
class IngestionSummary:
    """What was read, before any business rule is applied."""

    path: str
    rows: int
    columns: tuple[str, ...]
    first_invoice_date: str | None
    last_invoice_date: str | None
    unparseable_dates: int
    malformed_quantities: int
    malformed_prices: int
    missing_by_column: dict[str, int]

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable representation."""
        return {
            "path": self.path,
            "rows": self.rows,
            "columns": list(self.columns),
            "first_invoice_date": self.first_invoice_date,
            "last_invoice_date": self.last_invoice_date,
            "unparseable_dates": self.unparseable_dates,
            "malformed_quantities": self.malformed_quantities,
            "malformed_prices": self.malformed_prices,
            "missing_by_column": self.missing_by_column,
        }


def _require_file(path: Path) -> None:
    if not path.exists():
        raise IngestionError(
            f"Raw dataset not found at {path}. Run `python -m ml.download` first; "
            "the file is not committed to the repository."
        )
    if not path.is_file():
        raise IngestionError(f"Raw dataset path is not a file: {path}")
    if path.stat().st_size == 0:
        raise IngestionError(f"Raw dataset is empty (0 bytes): {path}")


def _read_csv(path: Path) -> pd.DataFrame:
    try:
        frame = pd.read_csv(
            path,
            dtype={column: "string" for column in config.TEXT_COLUMNS},
            low_memory=False,
        )
    except pd.errors.EmptyDataError as error:
        raise IngestionError(f"Raw dataset has no readable rows: {path}") from error
    except pd.errors.ParserError as error:
        raise IngestionError(
            f"Raw dataset could not be parsed as CSV ({path}): {error}"
        ) from error
    except UnicodeDecodeError as error:
        raise IngestionError(
            f"Raw dataset is not valid text ({path}); expected a CSV file: {error}"
        ) from error
    return frame


def _validate_structure(frame: pd.DataFrame, path: Path) -> None:
    if frame.empty:
        raise IngestionError(f"Raw dataset contains no records: {path}")

    missing = [c for c in config.REQUIRED_COLUMNS if c not in frame.columns]
    if missing:
        raise IngestionError(
            f"Raw dataset is missing required column(s) {missing} in {path}. "
            f"Found columns: {list(frame.columns)}"
        )


def _parse_types(
    frame: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Coerce amounts and dates, counting values that could not be parsed."""
    parsed = frame.copy()

    parsed["Quantity"] = pd.to_numeric(parsed["Quantity"], errors="coerce")
    parsed["UnitPrice"] = pd.to_numeric(parsed["UnitPrice"], errors="coerce")
    parsed["InvoiceDate"] = pd.to_datetime(
        parsed["InvoiceDate"],
        format=config.INVOICE_DATE_FORMAT,
        errors="coerce",
    )

    malformed = {
        "malformed_quantities": int(parsed["Quantity"].isna().sum()),
        "malformed_prices": int(parsed["UnitPrice"].isna().sum()),
        "unparseable_dates": int(parsed["InvoiceDate"].isna().sum()),
    }
    return parsed, malformed


def load_transactions(
    path: Path | str = config.RAW_CSV_PATH,
) -> tuple[pd.DataFrame, IngestionSummary]:
    """Load and structurally validate the raw transaction file.

    Args:
        path: Location of the raw CSV. Defaults to the configured raw path.

    Returns:
        A typed :class:`pandas.DataFrame` of raw line items and an
        :class:`IngestionSummary`. The frame still contains invalid records; they are
        removed only by :func:`ml.quality.apply_quality_rules`.

    Raises:
        IngestionError: The file is missing, empty, unparseable, or lacks a required
            column.
    """
    source = Path(path)
    _require_file(source)

    raw = _read_csv(source)
    _validate_structure(raw, source)

    frame, malformed = _parse_types(raw)
    missing_by_column = {
        column: int(count) for column, count in frame.isna().sum().items() if count
    }

    summary = IngestionSummary(
        path=str(source),
        rows=len(frame),
        columns=tuple(str(c) for c in frame.columns),
        first_invoice_date=(
            frame["InvoiceDate"].min().isoformat()
            if frame["InvoiceDate"].notna().any()
            else None
        ),
        last_invoice_date=(
            frame["InvoiceDate"].max().isoformat()
            if frame["InvoiceDate"].notna().any()
            else None
        ),
        unparseable_dates=malformed["unparseable_dates"],
        malformed_quantities=malformed["malformed_quantities"],
        malformed_prices=malformed["malformed_prices"],
        missing_by_column=missing_by_column,
    )

    LOGGER.info(
        "Ingested %d rows with %d columns; date range %s to %s; "
        "%d unparseable dates, %d malformed quantities, %d malformed prices",
        summary.rows,
        len(summary.columns),
        summary.first_invoice_date,
        summary.last_invoice_date,
        summary.unparseable_dates,
        summary.malformed_quantities,
        summary.malformed_prices,
    )
    return frame, summary
