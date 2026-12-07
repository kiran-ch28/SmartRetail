"""Integration tests that run the real pipeline against the official dataset.

The raw file is not committed, so these tests are skipped when it is absent. They are
the only tests that read the real 541,909 rows, and they are the regression check
against the Phase 4 verified figures.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from ml import config
from ml.pipeline import run_pipeline

requires_dataset = pytest.mark.skipif(
    not config.RAW_CSV_PATH.is_file(),
    reason=(
        "Official dataset absent; run `python -m ml.download` to enable the "
        "integration tests."
    ),
)


@requires_dataset
def test_pipeline_matches_the_phase_4_baseline(tmp_path: Path) -> None:
    result = run_pipeline(processed_dir=tmp_path, download_if_missing=False)

    # Raw structure.
    assert result.ingestion.rows == 541_909 == config.EXPECTED_BASELINE.raw_rows
    assert result.ingestion.unparseable_dates == 0
    assert result.ingestion.malformed_quantities == 0
    assert result.ingestion.malformed_prices == 0

    # Every raw-file count matches Phase 4, and every rule knows it does.
    report = result.quality
    for rule in report.rules:
        assert rule.matches_baseline is not False, (
            f"Rule {rule.name} reports {rule.rows_violating} rows but Phase 4 "
            f"recorded {rule.baseline_expected}; investigate the difference."
        )

    # Sequential removals are smaller than the raw counts for overlapping rules,
    # but they still add up exactly.
    assert report.rows_removed == sum(
        rule.rows_removed for rule in report.rules if rule.action == "exclude"
    )
    assert report.reconciled is True

    # 397,884 valid rows before deduplication, minus the duplicates removed in
    # sequence, gives the retained row count.
    duplicate_rule = next(
        rule for rule in report.rules if rule.name == "exact_duplicate_row"
    )
    assert (
        config.EXPECTED_BASELINE.valid_rows_before_dedup - duplicate_rule.rows_removed
        == report.rows_out
        == 392_692
    )


@requires_dataset
def test_pipeline_produces_every_output(tmp_path: Path) -> None:
    result = run_pipeline(processed_dir=tmp_path, download_if_missing=False)

    for path in (
        result.cleaned_path,
        result.rfm_path,
        result.quality_report_path,
        result.run_manifest_path,
    ):
        assert Path(path).is_file(), f"missing output: {path}"

    quality = json.loads(Path(result.quality_report_path).read_text(encoding="utf-8"))
    assert quality["rows_in"] == 541_909
    assert quality["reconciled"] is True

    manifest = json.loads(Path(result.run_manifest_path).read_text(encoding="utf-8"))
    assert manifest["reference_date"] == "2011-12-10"
    assert manifest["row_counts"] == {
        "raw": 541_909,
        "retained": 392_692,
        "removed": 149_217,
    }
    assert manifest["source"]["sha256"] == (
        "a2f79bbdd4463df6db8a3f5a50b9c980ae8f645a370bf5e2c0d6097f9e817b05"
    )
    assert manifest["source"]["bytes"] == 45_038_760


@requires_dataset
def test_rfm_output_has_one_valid_row_per_customer(tmp_path: Path) -> None:
    result = run_pipeline(processed_dir=tmp_path, download_if_missing=False)
    rfm = pd.read_csv(result.rfm_path)

    assert len(rfm) == 4_338 == config.EXPECTED_BASELINE.valid_customers
    assert not rfm["CustomerID"].isna().any()
    assert not rfm["CustomerID"].duplicated().any()
    assert (rfm["recency_days"] >= 0).all()
    assert (rfm["frequency"] >= 1).all()
    assert (rfm["monetary"] > 0).all()
    assert rfm["recency_days"].max() <= 373
    assert int(rfm["frequency"].sum()) == config.EXPECTED_BASELINE.valid_invoices
    assert rfm["line_items"].sum() == result.quality.rows_out


@requires_dataset
def test_cleaned_output_has_no_excluded_transactions(tmp_path: Path) -> None:
    result = run_pipeline(processed_dir=tmp_path, download_if_missing=False)
    cleaned = pd.read_csv(result.cleaned_path)

    assert len(cleaned) == result.quality.rows_out
    assert cleaned["CustomerID"].notna().all()
    assert (cleaned["Quantity"] > 0).all()
    assert (cleaned["UnitPrice"] > 0).all()
    assert not cleaned["InvoiceNo"].astype("string").str.startswith("C").any()
    assert not cleaned.duplicated().any()
    assert cleaned["InvoiceNo"].nunique() == 18_532
    assert cleaned["CustomerID"].nunique() == 4_338


@requires_dataset
def test_raw_file_is_never_modified(tmp_path: Path) -> None:
    from ml.download import sha256_of

    before = sha256_of(config.RAW_CSV_PATH)
    before_size = config.RAW_CSV_PATH.stat().st_size

    run_pipeline(processed_dir=tmp_path, download_if_missing=False)

    assert sha256_of(config.RAW_CSV_PATH) == before
    assert config.RAW_CSV_PATH.stat().st_size == before_size == 45_038_760


@requires_dataset
def test_a_second_run_reproduces_the_outputs(tmp_path: Path) -> None:
    first = run_pipeline(processed_dir=tmp_path / "first", download_if_missing=False)
    second = run_pipeline(processed_dir=tmp_path / "second", download_if_missing=False)

    for first_path, second_path in (
        (first.cleaned_path, second.cleaned_path),
        (first.rfm_path, second.rfm_path),
        (first.quality_report_path, second.quality_report_path),
    ):
        assert Path(first_path).read_bytes() == Path(second_path).read_bytes(), (
            f"outputs differ between runs: {first_path}"
        )

    # Manifests carry a timestamp and different output directories, so compare
    # everything the run actually computed.
    first_manifest = json.loads(Path(first.run_manifest_path).read_text("utf-8"))
    second_manifest = json.loads(Path(second.run_manifest_path).read_text("utf-8"))
    for manifest in (first_manifest, second_manifest):
        manifest.pop("generated_at")
        manifest.pop("outputs")
    assert first_manifest == second_manifest
