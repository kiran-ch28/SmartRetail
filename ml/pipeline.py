"""Run the Phase 5 pipeline end to end and write its outputs.

The pipeline is: acquire → ingest → validate and clean (counting every exclusion) →
engineer RFM → write outputs. It is deterministic given the same raw file.

Outputs go to ``data/processed/`` and every one of them is git-ignored:

``transactions_clean.csv``
    Retained transaction lines, one row per invoice line.
``customer_rfm.csv``
    One row per customer: Recency, Frequency and Monetary.
``data_quality_report.json``
    Every exclusion rule, both its raw-file count and its sequential count.
``run_manifest.json``
    Counts, source checksum, reference date and package versions for the run.

Nothing here clusters, scales or models: Phase 5 stops at customer-level features.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import pandas as pd

from ml import config
from ml.download import DownloadResult, ensure_dataset
from ml.ingestion import IngestionSummary, load_transactions
from ml.quality import QualityReport, apply_quality_rules, write_quality_report
from ml.rfm import compute_rfm, rfm_summary, write_rfm

LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class PipelineResult:
    """Everything the run produced and observed."""

    download: DownloadResult
    ingestion: IngestionSummary
    quality: QualityReport
    rfm: pd.DataFrame
    rfm_statistics: dict[str, Any]
    cleaned_path: str
    rfm_path: str
    quality_report_path: str
    run_manifest_path: str

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable summary, without per-customer values."""
        return {
            "download": self.download.as_dict(),
            "ingestion": self.ingestion.as_dict(),
            "quality": self.quality.as_dict(),
            "rfm_statistics": self.rfm_statistics,
            "outputs": {
                "cleaned_transactions": self.cleaned_path,
                "customer_rfm": self.rfm_path,
                "quality_report": self.quality_report_path,
                "run_manifest": self.run_manifest_path,
            },
        }


def _package_versions() -> dict[str, str]:
    """Record the versions the outputs were produced with."""
    import numpy
    import pandas

    return {"numpy": numpy.__version__, "pandas": pandas.__version__}


def _write_run_manifest(result: PipelineResult, destination: Path) -> None:
    payload = {
        "generated_at": datetime.now(UTC).isoformat(),
        "dataset": config.DATASET_NAME,
        "dataset_doi": config.DATASET_DOI,
        "reference_date": config.REFERENCE_DATE.isoformat(),
        "source": result.download.as_dict(),
        "row_counts": {
            "raw": result.ingestion.rows,
            "retained": result.quality.rows_out,
            "removed": result.quality.rows_removed,
        },
        "customers": result.rfm_statistics["customers"],
        "exclusions_reconciled": result.quality.reconciled,
        "package_versions": _package_versions(),
        "outputs": {
            "cleaned_transactions": result.cleaned_path,
            "customer_rfm": result.rfm_path,
            "quality_report": result.quality_report_path,
        },
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def run_pipeline(
    raw_path: Path | str = config.RAW_CSV_PATH,
    processed_dir: Path | str = config.PROCESSED_DIR,
    reference_date: date = config.REFERENCE_DATE,
    download_if_missing: bool = True,
) -> PipelineResult:
    """Run acquisition, ingestion, cleaning and RFM engineering, writing all outputs.

    Args:
        raw_path: Raw CSV location. Defaults to the configured raw path.
        processed_dir: Directory for generated outputs. Defaults to ``data/processed``.
        reference_date: RFM snapshot date. Defaults to the fixed configured date.
        download_if_missing: Acquire the official file when the raw CSV is absent.

    Returns:
        A :class:`PipelineResult` describing the run.

    Raises:
        ml.download.DownloadError: Acquisition failed.
        ml.ingestion.IngestionError: The raw file is unusable.
        ml.rfm.RFMInputError: Invalid rows survived cleaning (a defect).
    """
    raw = Path(raw_path)
    out_dir = Path(processed_dir)

    if download_if_missing and not raw.exists():
        LOGGER.info("Raw dataset missing; acquiring it before processing")
        ensure_dataset(destination=raw)

    # 1. Acquisition provenance (recorded even when the file already existed).
    download = ensure_dataset(destination=raw)

    # 2. Ingestion: structure and types, no business rules.
    raw_frame, ingestion = load_transactions(raw)

    # 3. Validation and cleaning, counting every exclusion.
    cleaned, quality = apply_quality_rules(raw_frame)

    # 4. Customer-level features.
    rfm = compute_rfm(cleaned, reference_date=reference_date)
    statistics = rfm_summary(rfm)

    # 5. Outputs (all inside a git-ignored directory).
    cleaned_path = out_dir / config.CLEAN_TRANSACTIONS_PATH.name
    rfm_path = out_dir / config.CUSTOMER_RFM_PATH.name
    quality_path = out_dir / config.QUALITY_REPORT_PATH.name
    manifest_path = out_dir / config.RUN_MANIFEST_PATH.name

    out_dir.mkdir(parents=True, exist_ok=True)
    cleaned.to_csv(cleaned_path, index=False)
    write_rfm(rfm, rfm_path)
    write_quality_report(quality, quality_path)

    result = PipelineResult(
        download=download,
        ingestion=ingestion,
        quality=quality,
        rfm=rfm,
        rfm_statistics=statistics,
        cleaned_path=str(cleaned_path),
        rfm_path=str(rfm_path),
        quality_report_path=str(quality_path),
        run_manifest_path=str(manifest_path),
    )
    _write_run_manifest(result, manifest_path)

    LOGGER.info(
        "Pipeline finished: %d raw rows, %d retained, %d customers",
        ingestion.rows,
        quality.rows_out,
        statistics["customers"],
    )
    return result


def main() -> None:
    """Run the pipeline with the project defaults and print a summary."""
    logging.basicConfig(
        level=logging.INFO, format="%(levelname)s %(name)s: %(message)s"
    )
    result = run_pipeline()

    report = result.quality.as_dict()
    print(
        json.dumps(
            {
                "rows": {
                    "raw": report["rows_in"],
                    "retained": report["rows_out"],
                    "removed": report["rows_removed"],
                    "reconciled": report["reconciled"],
                },
                "rules": [
                    {
                        "name": rule["name"],
                        "action": rule["action"],
                        "rows_violating": rule["rows_violating"],
                        "rows_removed": rule["rows_removed"],
                        "baseline_expected": rule["baseline_expected"],
                        "matches_baseline": rule["matches_baseline"],
                    }
                    for rule in report["rules"]
                ],
                "rfm": result.rfm_statistics,
                "outputs": {
                    "cleaned": result.cleaned_path,
                    "rfm": result.rfm_path,
                    "quality_report": result.quality_report_path,
                    "run_manifest": result.run_manifest_path,
                },
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
