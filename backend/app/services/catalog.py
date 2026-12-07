"""Build the nine read-only API payloads from validated project artifacts.

The frontend's TypeScript contracts are the source of shape. Every number here comes from
the Phase 5-7 CSV/JSON outputs; the only derived values are presentation aggregates that
the frontend fixture generator also derives (shares, band cross-tabs, insight sentences).
"""

from __future__ import annotations

import json
import logging
import math
import threading
from dataclasses import dataclass
from typing import Any

from ..config import Settings
from ..errors import ArtifactError
from ..repositories.artifacts import ArtifactRepository, ArtifactSnapshot
from ..schemas import (
    ActivityBand,
    BandComposition,
    ClusterStabilityRow,
    ClusterSummary,
    Customer,
    CustomerPage,
    DashboardSummary,
    DatasetMeta,
    DatasetSource,
    Insight,
    MethodologyData,
    RfmStat,
    Segment,
    StabilityBundle,
    StabilityCheckRecord,
    StabilityExperiment,
    StabilityHeadline,
    StabilityProtocol,
    StabilityReport,
    StabilitySummaryRow,
    StabilityThresholds,
)
from ..utils.formatting import amount, money, pct

logger = logging.getLogger(__name__)

BAND_META: tuple[dict[str, Any], ...] = (
    {
        "name": "single_invoice",
        "label": "1 invoice",
        "minFrequency": 1,
        "maxFrequency": 1,
        "short": "1",
    },
    {
        "name": "occasional_2_4",
        "label": "2–4 invoices",
        "minFrequency": 2,
        "maxFrequency": 4,
        "short": "2–4",
    },
    {
        "name": "regular_5_14",
        "label": "5–14 invoices",
        "minFrequency": 5,
        "maxFrequency": 14,
        "short": "5–14",
    },
    {
        "name": "frequent_15_plus",
        "label": "15+ invoices",
        "minFrequency": 15,
        "maxFrequency": None,
        "short": "15+",
    },
)

GROUP_LABELS = {
    "seed": "Random seed",
    "bootstrap": "Bootstrap",
    "subsample_80": "Subsample 80%",
    "subsample_50": "Subsample 50%",
    "activity_band:single_invoice": "Band: 1 invoice",
    "activity_band:occasional_2_4": "Band: 2–4 invoices",
    "activity_band:regular_5_14": "Band: 5–14 invoices",
    "activity_band:frequent_15_plus": "Band: 15+ invoices",
}

VERDICT_LABELS = {
    "stable": "Stable",
    "stable_with_failed_repetitions": "Stable, with failed repetitions",
    "partially_stable": "Partially stable",
    "unstable": "Unstable",
}


def _group_of(experiment_type: str) -> str:
    if experiment_type in {"seed", "bootstrap"}:
        return experiment_type
    if experiment_type.startswith("subsample_"):
        return "subsample"
    return "band"


def _optional_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(number) else number


def _optional_int(value: Any) -> int | None:
    number = _optional_float(value)
    return None if number is None else int(number)


def _stat(series: Any) -> RfmStat:
    """Population quartiles using the same linear interpolation as the frontend."""

    return RfmStat(
        mean=round(float(series.mean()), 2),
        median=round(float(series.median()), 2),
        p25=round(float(series.quantile(0.25)), 2),
        p75=round(float(series.quantile(0.75)), 2),
    )


def _customer_records(snapshot: ArtifactSnapshot) -> list[dict[str, Any]]:
    assignments = {
        int(row.CustomerID): (int(row.cluster), str(row.segment))
        for row in snapshot.clustered.itertuples(index=False)
    }
    records: list[dict[str, Any]] = []
    for row in snapshot.rfm.itertuples(index=False):
        customer_id = int(row.CustomerID)
        assignment = assignments.get(customer_id)
        if assignment is None:
            raise ArtifactError(f"Customer {customer_id} has no cluster assignment.")
        records.append(
            {
                "customerId": customer_id,
                "recencyDays": int(row.recency_days),
                "frequency": int(row.frequency),
                "monetary": float(row.monetary),
                "lineItems": int(row.line_items),
                "firstPurchaseDate": str(row.first_purchase_date)[:10],
                "lastPurchaseDate": str(row.last_purchase_date)[:10],
                "cluster": assignment[0],
                "segment": assignment[1],
            }
        )
    records.sort(key=lambda item: item["customerId"])
    return records


def _segments(
    snapshot: ArtifactSnapshot, population: dict[str, RfmStat]
) -> list[Segment]:
    profiles = snapshot.profiles
    stability_rows = snapshot.cluster_stability
    segments: list[Segment] = []
    for row in profiles.itertuples(index=False):
        cluster = int(row.cluster)
        recency_mean = float(row.recency_mean)
        frequency_mean = float(row.frequency_mean)
        monetary_mean = float(row.monetary_mean)
        recency_delta = recency_mean - float(population["recency"].mean or 0.0)
        characteristics = [
            f"Recency averages {amount(recency_mean, 1)} days, "
            + (
                f"{amount(abs(recency_delta), 1)} days more recent"
                if recency_delta <= 0
                else f"{amount(recency_delta, 1)} days less recent"
            )
            + f" than the population average of {amount(population['recency'].mean or 0.0, 1)} days.",
            (
                f"Frequency averages {amount(frequency_mean)} invoices per customer, "
                f"{amount(frequency_mean / float(population['frequency'].mean or 1.0))}× "
                f"the population average of {amount(population['frequency'].mean or 0.0)}."
            ),
            (
                f"Monetary averages {money(monetary_mean)} per customer, "
                f"{amount(monetary_mean / float(population['monetary'].mean or 1.0))}× "
                f"the population average of {money(population['monetary'].mean or 0.0)}."
            ),
        ]

        relevant = stability_rows[
            (stability_rows["cluster"].astype(int) == cluster)
            & stability_rows["experiment_type"].isin(
                ["seed", "bootstrap", "subsample_80", "subsample_50"]
            )
        ]
        means = [
            value
            for value in (_optional_float(item) for item in relevant["mean_jaccard"])
            if value is not None
        ]
        minima = [
            value
            for value in (_optional_float(item) for item in relevant["min_jaccard"])
            if value is not None
        ]
        mean_jaccard = round(sum(means) / len(means), 4) if means else None
        min_jaccard = round(min(minima), 4) if minima else None

        segments.append(
            Segment(
                cluster=cluster,  # type: ignore[arg-type]
                name=str(row.proposed_label),
                description=str(row.description),
                customers=int(row.customers),
                sharePct=float(row.share_pct),
                revenue=float(row.monetary_total),
                revenueSharePct=float(row.monetary_share_pct),
                recency=RfmStat(
                    mean=float(row.recency_mean),
                    median=float(row.recency_median),
                    p25=float(row.recency_p25),
                    p75=float(row.recency_p75),
                ),
                frequency=RfmStat(
                    mean=float(row.frequency_mean),
                    median=float(row.frequency_median),
                    p25=float(row.frequency_p25),
                    p75=float(row.frequency_p75),
                ),
                monetary=RfmStat(
                    mean=float(row.monetary_mean),
                    median=float(row.monetary_median),
                    p25=float(row.monetary_p25),
                    p75=float(row.monetary_p75),
                ),
                characteristics=characteristics,
                stability={
                    "meanJaccard": mean_jaccard,
                    "minJaccard": min_jaccard,
                },
            )
        )
    segments.sort(key=lambda segment: int(segment.cluster))
    if len(segments) != 3:
        raise ArtifactError(
            "The processed profiles do not yield exactly three segments."
        )
    return segments


def _protocol(report: dict[str, Any]) -> StabilityProtocol:
    protocol = report["protocol"]
    return StabilityProtocol(
        algorithm=str(protocol["algorithm"]),
        nClusters=int(protocol["n_clusters"]),
        init=str(protocol["init"]),
        nInit=int(protocol["n_init"]),
        baseSeed=int(protocol["base_seed"]),
        features=[str(feature) for feature in protocol["features"]],
        transform={
            str(key): str(value) for key, value in protocol["transform"].items()
        },
        scaling=str(protocol["scaling"]),
        seedRepetitions=int(protocol["seed_repetitions"]),
        bootstrapRepetitions=int(protocol["bootstrap_repetitions"]),
        subsampleRepetitions=int(protocol["subsample_repetitions"]),
        subsampleFractions=[float(value) for value in protocol["subsample_fractions"]],
        bandRepetitions=int(protocol["band_repetitions"]),
        activityBands=[
            {
                "name": str(band["name"]),
                "minFrequency": int(band["min_frequency"]),
                "maxFrequency": (
                    None
                    if band["max_frequency"] is None
                    else int(band["max_frequency"])
                ),
            }
            for band in protocol["activity_bands"]
        ],
        seedScheme=str(protocol["seed_scheme"]),
    )


def _thresholds(report: dict[str, Any]) -> StabilityThresholds:
    thresholds = report["thresholds"]
    return StabilityThresholds(
        strongMeanAri=float(thresholds["strong_mean_ari"]),
        acceptableMeanAri=float(thresholds["acceptable_mean_ari"]),
        seedMeanAri=float(thresholds["seed_mean_ari"]),
        minimumP05Ari=float(thresholds["minimum_p05_ari"]),
        minimumClusterJaccard=float(thresholds["minimum_cluster_jaccard"]),
    )


def _stability(
    snapshot: ArtifactSnapshot, customers: list[dict[str, Any]]
) -> StabilityBundle:
    report_json = snapshot.stability_report
    assessment = report_json["assessment"]
    protocol = _protocol(report_json)
    thresholds = _thresholds(report_json)

    checks = {
        str(name): StabilityCheckRecord(
            value=float(check["value"]),
            threshold=float(check["threshold"]),
            passed=bool(check["passed"]),
        )
        for name, check in assessment["checks"].items()
    }
    report = StabilityReport(
        generatedAt=str(report_json["generated_at"]),
        protocolFingerprint=str(report_json["protocol_fingerprint"]),
        dataset={
            "referenceCustomers": int(report_json["dataset"]["reference_customers"]),
            "activityBandSizes": {
                str(name): int(value)
                for name, value in report_json["dataset"]["activity_band_sizes"].items()
            },
        },
        protocol=protocol,
        thresholds=thresholds,
        assessment={
            "verdict": assessment["verdict"],
            "failedChecks": [str(value) for value in assessment["failed_checks"]],
            "checks": checks,
            "pooled": {
                "experimentTypes": [
                    str(value) for value in assessment["pooled"]["experiment_types"]
                ],
                "meanAri": float(assessment["pooled"]["mean_ari"]),
                "worstP05Ari": float(assessment["pooled"]["worst_p05_ari"]),
                "minimumClusterMeanJaccard": float(
                    assessment["pooled"]["minimum_cluster_mean_jaccard"]
                ),
                "worstBandMeanAri": float(assessment["pooled"]["worst_band_mean_ari"]),
            },
            "repetitionHealth": {
                "failed": int(assessment["repetition_health"]["failed"]),
                "degraded": int(assessment["repetition_health"]["degraded"]),
                "recorded": int(assessment["repetition_health"]["recorded"]),
                "expected": int(assessment["repetition_health"]["expected"]),
            },
        },
        runtimesSeconds={
            str(name): float(value)
            for name, value in report_json.get("runtimes_seconds", {}).items()
        },
        notes=[str(note) for note in report_json.get("notes", [])],
    )

    summary = [
        StabilitySummaryRow(
            experimentType=str(row.experiment_type),
            label=GROUP_LABELS.get(str(row.experiment_type), str(row.experiment_type)),
            group=_group_of(str(row.experiment_type)),  # type: ignore[arg-type]
            expected=int(row.repetitions_expected),
            recorded=int(row.repetitions_recorded),
            successful=int(row.successful),
            degraded=int(row.degraded),
            failed=int(row.failed),
            meanAri=float(row.mean_ari),
            medianAri=float(row.median_ari),
            stdAri=float(row.std_ari),
            minAri=float(row.min_ari),
            maxAri=float(row.max_ari),
            p05Ari=float(row.p05_ari),
            p95Ari=float(row.p95_ari),
            meanNmi=float(row.mean_nmi),
            medianNmi=float(row.median_nmi),
            meanJaccard=float(row.mean_jaccard),
            minJaccard=float(row.min_jaccard),
            meanSampleSize=float(row.mean_sample_size),
            meanUniqueCustomers=float(row.mean_unique_customers),
            meanEvaluatedCustomers=float(row.mean_evaluated_customers),
            totalRuntimeSeconds=float(row.total_runtime_seconds),
        )
        for row in snapshot.stability_summary.itertuples(index=False)
    ]

    experiments = [
        StabilityExperiment(
            experimentType=str(row.experiment_type),
            repetition=int(row.repetition),
            seed=int(row.seed),
            sampleSize=int(row.sample_size),
            uniqueCustomers=int(row.unique_customers),
            evaluatedCustomers=int(row.evaluated_customers),
            status=str(row.status),  # type: ignore[arg-type]
            fittedClusters=_optional_int(row.fitted_clusters),
            ari=_optional_float(row.ari),
            nmi=_optional_float(row.nmi),
            meanJaccard=_optional_float(row.mean_jaccard),
            minJaccard=_optional_float(row.min_jaccard),
        )
        for row in snapshot.stability_experiments.itertuples(index=False)
    ]

    cluster_stability = [
        ClusterStabilityRow(
            experimentType=str(row.experiment_type),
            cluster=int(row.cluster),  # type: ignore[arg-type]
            repetitions=int(row.repetitions),
            meanJaccard=_optional_float(row.mean_jaccard),
            medianJaccard=_optional_float(row.median_jaccard),
            minJaccard=_optional_float(row.min_jaccard),
            meanOverlapShare=_optional_float(row.mean_overlap_share),
            referenceSize=int(row.reference_size),
            missingMatchRepetitions=int(row.missing_match_repetitions),
            notEvaluatedRepetitions=int(row.not_evaluated_repetitions),
        )
        for row in snapshot.cluster_stability.itertuples(index=False)
    ]

    bands: list[ActivityBand] = []
    band_counts: dict[str, list[int]] = {}
    for band in BAND_META:
        matching = [
            customer
            for customer in customers
            if customer["frequency"] >= band["minFrequency"]
            and (
                band["maxFrequency"] is None
                or customer["frequency"] <= band["maxFrequency"]
            )
        ]
        bands.append(
            ActivityBand(
                name=str(band["name"]),
                label=str(band["label"]),
                minFrequency=int(band["minFrequency"]),
                maxFrequency=band["maxFrequency"],
                customers=len(matching),
            )
        )
        band_counts[str(band["name"])] = [
            sum(1 for customer in matching if customer["cluster"] == cluster)
            for cluster in (0, 1, 2)
        ]

    composition = [
        BandComposition(
            band=str(band["name"]),
            label=str(band["label"]),
            counts=band_counts[str(band["name"])],
        )
        for band in BAND_META
    ]

    if len(experiments) != int(report.assessment.repetitionHealth.recorded):
        raise ArtifactError(
            "Stability experiment rows do not match the recorded repetition count."
        )
    return StabilityBundle(
        report=report,
        summary=summary,
        experiments=experiments,
        clusterStability=cluster_stability,
        bands=bands,
        bandComposition=composition,
    )


def _insights(
    segments: list[Segment],
    customers: list[dict[str, Any]],
    stability: StabilityBundle,
    summary_rows: list[StabilitySummaryRow],
) -> list[Insight]:
    by_cluster = {int(segment.cluster): segment for segment in segments}
    try:
        high_value = by_cluster[2]
        lapsed = by_cluster[1]
        moderate = by_cluster[0]
    except KeyError as exc:  # pragma: no cover - guarded by catalogue validation
        raise ArtifactError("Segment 0, 1 or 2 is missing from the profiles.") from exc

    total_revenue = sum(customer["monetary"] for customer in customers)
    single_invoice = [customer for customer in customers if customer["frequency"] == 1]
    single_invoice_revenue = sum(customer["monetary"] for customer in single_invoice)
    regular = next(
        row
        for row in summary_rows
        if row.experimentType == "activity_band:regular_5_14"
    )
    frequent = next(
        row
        for row in summary_rows
        if row.experimentType == "activity_band:frequent_15_plus"
    )
    frequent_band = next(
        band for band in stability.bands if band.name == "frequent_15_plus"
    )
    regular_counts = next(
        item.counts for item in stability.bandComposition if item.band == "regular_5_14"
    )
    assessment = stability.report.assessment
    mean_recency = sum(customer["recencyDays"] for customer in customers) / len(
        customers
    )

    return [
        Insight(
            id="revenue-concentration",
            category="revenue",
            severity="positive",
            title="Revenue is concentrated in the high-value segment",
            statement=(
                f"{high_value.name} holds {high_value.customers:,} customers "
                f"({pct(high_value.sharePct)} of the base) and {money(high_value.revenue)} "
                f"of {money(total_revenue)} customer revenue "
                f"({pct(high_value.revenueSharePct)})."
            ),
            interpretation=(
                "A large share of revenue depends on a comparatively small group of customers, "
                "so changes in their behaviour move the total more than changes anywhere else. "
                "This is a reading of the measured shares, not a tested causal claim."
            ),
            suggestedAction=(
                "Treat this segment as the priority for retention monitoring. Any intervention "
                "should be evaluated against a comparison group before its effect is claimed."
            ),
            evidence=[
                {
                    "label": "Segment revenue and share",
                    "source": "data/processed/cluster_profiles.csv",
                },
                {
                    "label": "Customer-level monetary values",
                    "source": "data/processed/customer_rfm.csv",
                },
            ],
        ),
        Insight(
            id="lapsed-segment",
            category="retention",
            severity="attention",
            title="One segment has not purchased for months",
            statement=(
                f"{lapsed.customers:,} customers ({pct(lapsed.sharePct)}) form the "
                f'"{lapsed.name}" segment: mean recency '
                f"{amount(lapsed.recency.mean or 0.0, 1)} days, median "
                f"{amount(lapsed.recency.median or 0.0, 1)} days, against a population mean "
                f"of {amount(mean_recency, 1)} days."
            ),
            interpretation=(
                "The segment is defined by absence of recent activity. Whether these customers "
                "are genuinely lost or simply seasonal buyers is not established by RFM "
                "features alone."
            ),
            suggestedAction=(
                "Consider a separate reactivation experiment for this segment rather than "
                "mixing it into general campaigns."
            ),
            evidence=[
                {
                    "label": "Segment recency profile",
                    "source": "data/processed/cluster_profiles.csv",
                },
                {
                    "label": "Reference date 2011-12-10",
                    "source": "docs/PROJECT_SPEC.md §7",
                },
            ],
        ),
        Insight(
            id="single-invoice",
            category="frequency",
            severity="attention",
            title="A third of customers have made exactly one purchase",
            statement=(
                f"{len(single_invoice):,} customers "
                f"({pct((len(single_invoice) / len(customers)) * 100)}) have a frequency of "
                f"exactly 1 invoice, contributing {money(single_invoice_revenue)} "
                f"({pct((single_invoice_revenue / total_revenue) * 100)} of revenue)."
            ),
            interpretation=(
                "For these customers Frequency carries little information and Monetary equals a "
                "single basket. Segment membership is still measured, but repeat-purchase "
                "behaviour cannot be inferred from one observation."
            ),
            suggestedAction=(
                "Report single-purchase customers as a distinct behavioural group when "
                "interpreting segments, and avoid frequency-based claims about them."
            ),
            evidence=[
                {
                    "label": "Frequency distribution",
                    "source": "data/processed/customer_rfm.csv",
                },
                {
                    "label": "Band definition and size",
                    "source": "data/processed/stability_report.json",
                },
            ],
        ),
        Insight(
            id="frequency-spread",
            category="frequency",
            severity="info",
            title="Purchase frequency separates the segments sharply",
            statement=(
                f"Mean frequency is {amount(high_value.frequency.mean or 0.0)} invoices in "
                f'"{high_value.name}", {amount(moderate.frequency.mean or 0.0)} in '
                f'"{moderate.name}" and {amount(lapsed.frequency.mean or 0.0)} in '
                f'"{lapsed.name}".'
            ),
            interpretation=(
                "Frequency is the most visibly separated dimension in the measured profiles, "
                "which is consistent with the scaler giving it substantial weight after the "
                "log transform."
            ),
            evidence=[
                {
                    "label": "Segment frequency profiles",
                    "source": "data/processed/cluster_profiles.csv",
                },
                {
                    "label": "Transformed feature skewness",
                    "source": "data/processed/selected_model.json",
                },
            ],
        ),
        Insight(
            id="stability-result",
            category="stability",
            severity="positive",
            title="The segmentation reproduced across 280 repetitions",
            statement=(
                f"{assessment.repetitionHealth.recorded} of "
                f"{assessment.repetitionHealth.expected} repetitions completed with "
                f"{assessment.repetitionHealth.failed} failures and "
                f"{assessment.repetitionHealth.degraded} degraded fits. Pooled mean ARI is "
                f"{amount(assessment.pooled.meanAri, 4)}, worst 5th-percentile ARI is "
                f"{amount(assessment.pooled.worstP05Ari, 4)}, and the lowest mean per-cluster "
                f"Jaccard is {amount(assessment.pooled.minimumClusterMeanJaccard, 4)}. "
                f"The verdict under the pre-registered thresholds is "
                f'"{VERDICT_LABELS[assessment.verdict]}".'
            ),
            interpretation=(
                "Under thresholds fixed before the experiment ran, the same three-segment "
                "structure reappears across seeds, bootstrap samples and subsamples. That "
                "supports segment-level use of this partition; it does not show that the "
                "segments predict business outcomes."
            ),
            evidence=[
                {
                    "label": "Per-experiment agreement",
                    "source": "data/processed/stability_summary.csv",
                },
                {
                    "label": "Verdict and thresholds",
                    "source": "data/processed/stability_report.json",
                },
                {
                    "label": "Full protocol",
                    "source": "docs/STABILITY_VERIFICATION.md",
                },
            ],
        ),
        Insight(
            id="band-sensitivity",
            category="stability",
            severity="attention",
            title="Agreement is weakest where segments are thinly represented",
            statement=(
                f"The 5–14 invoice band has mean ARI {amount(regular.meanAri, 3)} "
                f"(minimum {amount(regular.minAri, 3)}) across {regular.recorded} repetitions. "
                f"Inside that band, clusters 0 and 1 contain only {regular_counts[0]} and "
                f"{regular_counts[1]} customers. The 15+ band has mean ARI "
                f"{amount(frequent.meanAri, 3)}, but its {frequent_band.customers} customers "
                f"all belong to cluster 2, so no boundary exists there to reproduce."
            ),
            interpretation=(
                "Lower agreement in the 5–14 band reflects small reference-cluster support "
                "inside the band rather than a broken global segment. The 15+ band result is "
                "degenerate and should not be quoted as evidence of stability."
            ),
            suggestedAction=(
                "When reporting segment stability by activity level, state the within-band "
                "segment counts alongside the agreement score."
            ),
            evidence=[
                {
                    "label": "Band agreement statistics",
                    "source": "data/processed/stability_summary.csv",
                },
                {
                    "label": "Per-cluster band overlap",
                    "source": "data/processed/cluster_stability.csv",
                },
                {
                    "label": "Band × cluster composition",
                    "source": "data/processed/clustered_customers.csv",
                },
            ],
        ),
        Insight(
            id="stability-caveat",
            category="caveat",
            severity="info",
            title="Stability is not the same as business value",
            statement=(
                f"The verdict is based on {len(assessment.checks)} pre-registered checks "
                "covering seed agreement, pooled agreement, tail agreement, per-cluster overlap "
                "and band agreement."
            ),
            interpretation=(
                "A stable segmentation is reproducible, not necessarily useful or predictive. "
                "No outcome such as revenue lift, churn reduction or campaign response has been "
                "measured in this project."
            ),
            evidence=[
                {
                    "label": "Assessment checks",
                    "source": "data/processed/stability_report.json",
                },
                {
                    "label": "Limitations",
                    "source": "docs/STABILITY_VERIFICATION.md §13",
                },
            ],
        ),
    ]


def _methodology(
    snapshot: ArtifactSnapshot,
    protocol: StabilityProtocol,
    thresholds: StabilityThresholds,
) -> MethodologyData:
    selected_json = snapshot.selected_model
    selected = selected_json["selected"]
    preprocessing = selected_json["preprocessing"]

    experiments = []
    for row in snapshot.experiments.itertuples(index=False):
        try:
            sizes = json.loads(str(row.cluster_sizes))
        except (TypeError, ValueError):
            sizes = []
        if not isinstance(sizes, list):
            sizes = []
        inertia = _optional_float(row.inertia)
        experiments.append(
            {
                "algorithm": str(row.algorithm),
                "parameters": str(row.parameters),
                "nClusters": int(row.n_clusters),
                "silhouette": float(row.silhouette),
                "daviesBouldin": float(row.davies_bouldin),
                "calinskiHarabasz": float(row.calinski_harabasz),
                # The frontend contract represents inertia as a number. Agglomerative
                # candidates have no meaningful inertia and the Phase 6 report stores a
                # blank; the presentation layer has always shown those as 0.
                "inertia": 0.0 if inertia is None else inertia,
                "runtimeSeconds": float(row.runtime_seconds),
                "clusterSizes": [int(value) for value in sizes],
                "smallestShare": float(row.smallest_share),
                "eligible": str(row.eligible).strip().lower() == "true",
                "meanRank": _optional_float(row.mean_rank),
            }
        )

    quality = snapshot.quality_report
    return MethodologyData(
        selectedModel={
            "generatedAt": str(selected_json["generated_at"]),
            "algorithm": str(selected["algorithm"]),
            "nClusters": int(selected["n_clusters"]),
            "randomState": int(selected_json["random_state"]),
            "parameters": selected["parameters"],
            "metrics": {
                "silhouette": float(selected["metrics"]["silhouette"]),
                "daviesBouldin": float(selected["metrics"]["davies_bouldin"]),
                "calinskiHarabasz": float(selected["metrics"]["calinski_harabasz"]),
            },
            "candidates": {
                "algorithms": [
                    str(value)
                    for value in selected_json["candidate_models"]["algorithms"]
                ],
                "kValues": [
                    int(value)
                    for value in selected_json["candidate_models"]["k_values"]
                ],
            },
            "preprocessing": {
                "transform": {
                    str(key): str(value)
                    for key, value in preprocessing["transform"].items()
                },
                "scaling": str(preprocessing["scaling"]),
                "skewnessBefore": {
                    str(key): float(value)
                    for key, value in preprocessing["skewness_before"].items()
                },
                "skewnessAfter": {
                    str(key): float(value)
                    for key, value in preprocessing["skewness_after"].items()
                },
            },
        },
        experiments=experiments,  # type: ignore[arg-type]
        quality={
            "rowsIn": int(quality["rows_in"]),
            "rowsOut": int(quality["rows_out"]),
            "rowsRemoved": int(quality["rows_removed"]),
            "retainedSharePct": float(quality["rows_retained_share_pct"]),
            "reconciled": bool(quality["reconciled"]),
            "rules": [
                {
                    "name": str(rule["name"]),
                    "description": str(rule["description"]),
                    "action": str(rule["action"]),
                    "rowsViolating": int(rule["rows_violating"]),
                    "rowsRemoved": int(rule["rows_removed"]),
                    "rowsRemaining": int(rule["rows_remaining"]),
                }
                for rule in quality["rules"]
            ],
        },
        protocol=protocol,
        thresholds=thresholds,
    )


def _meta(
    snapshot: ArtifactSnapshot, settings: Settings, customer_count: int
) -> DatasetMeta:
    manifest = snapshot.manifest
    quality = snapshot.quality_report
    doi = str(manifest["dataset_doi"])
    return DatasetMeta(
        projectTitle=(
            "Stability-Verified Customer Segmentation for Retail Using Machine Learning"
        ),
        mode="api",
        modeLabel="Live API · Phase 5–7 processed outputs",
        generatedAt=snapshot.generated_at,
        appVersion=settings.app_version,
        dataset={
            "name": str(manifest["dataset"]),
            "id": 352,
            "doi": doi if doi.startswith("http") else f"https://doi.org/{doi}",
            "licence": settings.dataset_licence,
            "referenceDate": str(manifest["reference_date"]),
            "transactionsIn": int(quality["rows_in"]),
            "transactionsKept": int(quality["rows_out"]),
            "customers": customer_count,
        },
        sources=[DatasetSource(**source) for source in snapshot.sources],
        runs={
            "modelGeneratedAt": str(snapshot.selected_model["generated_at"]),
            "stabilityGeneratedAt": str(snapshot.stability_report["generated_at"]),
            "protocolFingerprint": str(
                snapshot.stability_report["protocol_fingerprint"]
            ),
        },
    )


@dataclass(frozen=True, slots=True)
class Catalog:
    meta: DatasetMeta
    dashboard: DashboardSummary
    segments: list[Segment]
    customers: list[dict[str, Any]]
    customers_by_id: dict[int, dict[str, Any]]
    stability: StabilityBundle
    insights: list[Insight]
    methodology: MethodologyData


def build_catalog(snapshot: ArtifactSnapshot, settings: Settings) -> Catalog:
    customers = _customer_records(snapshot)
    population = {
        "recency": _stat(snapshot.rfm["recency_days"]),
        "frequency": _stat(snapshot.rfm["frequency"]),
        "monetary": _stat(snapshot.rfm["monetary"]),
    }
    segments = _segments(snapshot, population)
    segment_customers = sum(segment.customers for segment in segments)
    if segment_customers != len(customers):
        raise ArtifactError(
            "Segment customer counts do not sum to the customer-level record count."
        )
    clustered_counts = snapshot.clustered["cluster"].value_counts().to_dict()
    for segment in segments:
        if int(clustered_counts.get(int(segment.cluster), 0)) != segment.customers:
            raise ArtifactError(
                f"Segment {segment.cluster} count does not reconcile with clustered customers."
            )

    stability = _stability(snapshot, customers)
    methodology = _methodology(
        snapshot, stability.report.protocol, stability.report.thresholds
    )
    insights = _insights(segments, customers, stability, stability.summary)

    total_revenue = round(float(snapshot.rfm["monetary"].sum()), 2)
    profile_revenue = round(sum(segment.revenue for segment in segments), 2)
    if abs(total_revenue - profile_revenue) > 0.05:
        raise ArtifactError("Segment revenue does not sum to customer revenue.")

    dashboard = DashboardSummary(
        customers=len(customers),
        segments=len(segments),
        totalRevenue=total_revenue,
        averageRevenue=population["monetary"].mean or 0.0,
        medianRevenue=population["monetary"].median or 0.0,
        algorithm="K-Means",
        clusters=3,
        stability=StabilityHeadline(
            verdict=stability.report.assessment.verdict,
            verdictLabel=VERDICT_LABELS[stability.report.assessment.verdict],
            recorded=stability.report.assessment.repetitionHealth.recorded,
            expected=stability.report.assessment.repetitionHealth.expected,
            failed=stability.report.assessment.repetitionHealth.failed,
            degraded=stability.report.assessment.repetitionHealth.degraded,
            pooledMeanAri=stability.report.assessment.pooled.meanAri,
            worstP05Ari=stability.report.assessment.pooled.worstP05Ari,
            worstBandMeanAri=stability.report.assessment.pooled.worstBandMeanAri,
            minClusterMeanJaccard=(
                stability.report.assessment.pooled.minimumClusterMeanJaccard
            ),
        ),
        referenceDate=snapshot.manifest["reference_date"],
        clusterSizes=[
            ClusterSummary(
                cluster=segment.cluster,
                name=segment.name,
                customers=segment.customers,
                sharePct=segment.sharePct,
                revenue=segment.revenue,
                revenueSharePct=segment.revenueSharePct,
            )
            for segment in segments
        ],
        rfm=population,
    )

    return Catalog(
        meta=_meta(snapshot, settings, len(customers)),
        dashboard=dashboard,
        segments=segments,
        customers=customers,
        customers_by_id={customer["customerId"]: customer for customer in customers},
        stability=stability,
        insights=insights,
        methodology=methodology,
    )


class AnalyticsService:
    """Thread-safe cache of the shaped catalogue, rebuilt when artifacts change."""

    def __init__(self, repository: ArtifactRepository, settings: Settings) -> None:
        self._repository = repository
        self._settings = settings
        self._lock = threading.RLock()
        self._catalog: Catalog | None = None
        self._fingerprint: tuple[tuple[str, int, int], ...] | None = None

    def catalog(self) -> Catalog:
        snapshot = self._repository.snapshot()
        with self._lock:
            if self._catalog is None or snapshot.fingerprint != self._fingerprint:
                self._catalog = build_catalog(snapshot, self._settings)
                self._fingerprint = snapshot.fingerprint
                logger.info(
                    "Catalogue ready: %d customers, verdict %s, %d insights",
                    len(self._catalog.customers),
                    self._catalog.stability.report.assessment.verdict,
                    len(self._catalog.insights),
                )
            return self._catalog

    def customer_page(
        self,
        *,
        search: str,
        cluster: int | None,
        sort_by: str,
        sort_dir: str,
        page: int,
        page_size: int,
    ) -> CustomerPage:
        catalog = self.catalog()
        needle = search.strip().lower()
        filtered = [
            customer
            for customer in catalog.customers
            if (cluster is None or customer["cluster"] == cluster)
            and (
                not needle
                or needle in str(customer["customerId"])
                or needle in customer["segment"].lower()
            )
        ]

        if sort_by == "customerId":
            filtered.sort(
                key=lambda customer: customer["customerId"], reverse=sort_dir == "desc"
            )
        else:
            field = {
                "recency": "recencyDays",
                "frequency": "frequency",
                "monetary": "monetary",
            }.get(sort_by)
            if field is None:
                raise ValueError(f"Unsupported sort field '{sort_by}'.")
            # Input is already ordered by customerId, and Python's sort is stable, so ties
            # keep ascending customer IDs in both directions — matching the browser provider.
            filtered.sort(
                key=lambda customer: customer[field], reverse=sort_dir == "desc"
            )

        safe_size = max(1, page_size)
        page_count = max(1, math.ceil(len(filtered) / safe_size))
        safe_page = min(max(1, page), page_count)
        start = (safe_page - 1) * safe_size
        items = [
            Customer(**customer) for customer in filtered[start : start + safe_size]
        ]
        return CustomerPage(
            items=items,
            total=len(filtered),
            page=safe_page,
            pageSize=safe_size,
            pageCount=page_count,
        )

    def customer(self, customer_id: int) -> Customer | None:
        record = self.catalog().customers_by_id.get(customer_id)
        return None if record is None else Customer(**record)
