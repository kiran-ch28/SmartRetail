"""Dataset location, reference date and the verified Phase 4 baseline.

Every path is derived from the repository root, which is located from this file's own
position, so no absolute path is hardcoded and the pipeline runs on any machine.

The baseline figures in :data:`EXPECTED_BASELINE` are measurements from Phase 4
(`docs/DATASET_RESEARCH.md`), used as regression checks. They are expectations to be
compared against, never targets to be forced: a deviation must be investigated and
reported, not adjusted away.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

# --- Location -----------------------------------------------------------------

REPO_ROOT: Path = Path(__file__).resolve().parents[1]
DATA_DIR: Path = REPO_ROOT / "data"
RAW_DIR: Path = DATA_DIR / "raw"
PROCESSED_DIR: Path = DATA_DIR / "processed"

# --- Primary dataset (Phase 4 decision) --------------------------------------

DATASET_NAME: str = "UCI Online Retail (ID 352)"
DATASET_URL: str = "https://archive.ics.uci.edu/static/public/352/data.csv"
DATASET_DOI: str = "10.24432/C5BW33"
DATASET_LICENCE: str = "CC BY 4.0"

#: Raw download. ``data/raw/*`` is already git-ignored, so this file is never committed.
RAW_CSV_PATH: Path = RAW_DIR / "data.csv"
#: Provenance record written next to the raw file (also inside the ignored directory).
RAW_MANIFEST_PATH: Path = RAW_DIR / "download_manifest.json"

# --- Generated outputs (``data/processed/*`` is git-ignored) -------------------

CLEAN_TRANSACTIONS_PATH: Path = PROCESSED_DIR / "transactions_clean.csv"
CUSTOMER_RFM_PATH: Path = PROCESSED_DIR / "customer_rfm.csv"
QUALITY_REPORT_PATH: Path = PROCESSED_DIR / "data_quality_report.json"
RUN_MANIFEST_PATH: Path = PROCESSED_DIR / "run_manifest.json"

# --- Phase 6 clustering outputs (``data/processed/*`` is git-ignored) ----------

CLUSTERED_CUSTOMERS_PATH: Path = PROCESSED_DIR / "clustered_customers.csv"
CLUSTER_PROFILES_PATH: Path = PROCESSED_DIR / "cluster_profiles.csv"
EXPERIMENTS_PATH: Path = PROCESSED_DIR / "clustering_experiments.csv"
SELECTED_MODEL_PATH: Path = PROCESSED_DIR / "selected_model.json"

#: Fitted scaler and model. ``ml/models/`` is git-ignored, so binaries are never committed.
MODEL_ARTIFACT_DIR: Path = REPO_ROOT / "ml" / "models"
MODEL_ARTIFACT_PATH: Path = MODEL_ARTIFACT_DIR / "selected_model.joblib"

# --- Phase 7 stability outputs (``data/processed/*`` is git-ignored) -----------

STABILITY_EXPERIMENTS_PATH: Path = PROCESSED_DIR / "stability_experiments.csv"
STABILITY_SUMMARY_PATH: Path = PROCESSED_DIR / "stability_summary.csv"
#: Aggregated per-cluster Jaccard, one row per experiment type and cluster.
STABILITY_CLUSTER_PATH: Path = PROCESSED_DIR / "cluster_stability.csv"
#: Raw per-repetition cluster rows; kept separately so aggregation cannot overwrite them.
STABILITY_CLUSTER_DETAILS_PATH: Path = PROCESSED_DIR / "stability_cluster_details.csv"
STABILITY_REPORT_PATH: Path = PROCESSED_DIR / "stability_report.json"

# --- RFM snapshot -------------------------------------------------------------

REFERENCE_DATE: date = date(2011, 12, 10)
"""Fixed snapshot date: one day after the last verified transaction (2011-12-09 12:50).

A fixed date is a deliberate decision, not an oversight. Deriving the snapshot from each
sample would move every Recency value between stability repetitions and make agreement
between runs meaningless. See ``docs/DATASET_RESEARCH.md`` §5.2.
"""

# --- Required schema ----------------------------------------------------------

REQUIRED_COLUMNS: tuple[str, ...] = (
    "InvoiceNo",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "UnitPrice",
    "CustomerID",
    "Country",
)

#: Read as text so identifiers keep leading zeros and are never rendered as floats.
TEXT_COLUMNS: tuple[str, ...] = ("InvoiceNo", "StockCode", "CustomerID")

#: The source's date format, stated explicitly so parsing never guesses per row.
INVOICE_DATE_FORMAT: str = "%m/%d/%Y %H:%M"


@dataclass(frozen=True)
class Baseline:
    """Phase 4 measurements used as regression expectations.

    ``global_*`` fields are independent counts over the whole raw file, so each matches
    the Phase 4 figure directly. Sequential removal counts are necessarily smaller,
    because a row already excluded for one reason is not counted again for another.
    """

    raw_rows: int
    missing_customer_id: int
    cancellation_invoice: int
    negative_quantity_without_c: int
    non_positive_unit_price: int
    exact_duplicate_rows: int
    missing_description: int
    duplicate_invoice_stockcode: int
    valid_rows_before_dedup: int
    valid_customers: int
    valid_invoices: int


EXPECTED_BASELINE: Baseline = Baseline(
    raw_rows=541_909,
    missing_customer_id=135_080,
    cancellation_invoice=9_288,
    negative_quantity_without_c=1_336,
    non_positive_unit_price=2_517,
    exact_duplicate_rows=5_268,
    missing_description=1_454,
    duplicate_invoice_stockcode=10_684,
    valid_rows_before_dedup=397_884,
    valid_customers=4_338,
    valid_invoices=18_532,
)
