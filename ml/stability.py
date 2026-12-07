"""Phase 7 stability verification: protocol, sampling and repeated fitting.

The Phase 6 model is fixed (k-means, k=3, seed 42, ``log1p`` on Frequency and Monetary,
z-score scaling) and is **not** re-selected here. Phase 7 asks a different question: if the
same procedure were run again — with another seed, on a bootstrap sample, on a subsample —
would customers land in the same segments?

Three rules make the answer trustworthy:

1. **The scaler is refitted inside every repetition**, on that repetition's sample only.
   Reusing the Phase 6 scaler would let information from the full population shape each
   repeat and inflate agreement. It is also why the fitted pipeline is a pair
   (scaler, model) rather than a model alone.
2. **Repetitions are compared on a common population.** After fitting on a sample, every
   repetition assigns the whole reference population (or the whole band, for the
   activity-band experiment), so agreement is measured on the same customers every time.
3. **Comparison is label-invariant.** ARI and NMI ignore cluster numbering; Jaccard is
   computed only after Hungarian matching (see :mod:`ml.agreement`).

The activity-band experiment refits on bootstrap samples of the full population and scores
agreement only among the band's members. Fitting inside the band would instead ask whether
that band supports three clusters of its own — a different question, and one that would be
compared against global reference labels.

This module also defines the sampling schedule. Seeds are derived deterministically from
the base seed and the experiment type, so a stopped run can be resumed without changing
any already-computed result.
"""

from __future__ import annotations

import hashlib
import json
import logging
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from ml import config
from ml.agreement import (
    AgreementError,
    JaccardDetail,
    compare_partitions,
)
from ml.features import FeatureConfig, load_rfm, transform_features

LOGGER = logging.getLogger(__name__)

#: The Phase 6 solution under test. Changing any of these changes what is being verified.
SELECTED_ALGORITHM = "kmeans"
SELECTED_N_CLUSTERS = 3
KMEANS_N_INIT = 10
BASE_SEED = 42

SEED_EXPERIMENT = "seed"
BOOTSTRAP_EXPERIMENT = "bootstrap"
SUBSAMPLE_EXPERIMENT = "subsample"
BAND_EXPERIMENT = "activity_band"

EXPERIMENT_COLUMNS: tuple[str, ...] = (
    "protocol_fingerprint",
    "experiment_type",
    "repetition",
    "seed",
    "sample_size",
    "unique_customers",
    "evaluated_customers",
    "status",
    "error",
    "fitted_clusters",
    "ari",
    "nmi",
    "mean_jaccard",
    "median_jaccard",
    "min_jaccard",
    "cluster_sizes",
    "runtime_seconds",
)

CLUSTER_COLUMNS: tuple[str, ...] = (
    "protocol_fingerprint",
    "experiment_type",
    "repetition",
    "cluster",
    "matched_cluster",
    "jaccard",
    "reference_size",
    "matched_size",
    "overlap",
)


class StabilityError(RuntimeError):
    """The stability experiment cannot run as specified."""


@dataclass(frozen=True)
class ActivityBand:
    """A Frequency band defined before the experiment, not after seeing results."""

    name: str
    minimum: int
    maximum: int | None

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable representation."""
        return {
            "name": self.name,
            "min_frequency": self.minimum,
            "max_frequency": self.maximum,
        }


#: Bands follow the observed shape of Frequency (median 2) and are fixed in advance:
#: single-invoice customers, occasional buyers, regular buyers, and frequent buyers.
ACTIVITY_BANDS: tuple[ActivityBand, ...] = (
    ActivityBand("single_invoice", 1, 1),
    ActivityBand("occasional_2_4", 2, 4),
    ActivityBand("regular_5_14", 5, 14),
    ActivityBand("frequent_15_plus", 15, None),
)


@dataclass(frozen=True)
class StabilityProtocol:
    """Everything that defines the experiment, recorded with the results."""

    n_clusters: int = SELECTED_N_CLUSTERS
    kmeans_n_init: int = KMEANS_N_INIT
    base_seed: int = BASE_SEED
    seed_repetitions: int = 10
    bootstrap_repetitions: int = 50
    subsample_repetitions: int = 50
    subsample_fractions: tuple[float, float] = (0.8, 0.5)
    band_repetitions: int = 30

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable description of the protocol."""
        return {
            "algorithm": SELECTED_ALGORITHM,
            "n_clusters": self.n_clusters,
            "init": "k-means++",
            "n_init": self.kmeans_n_init,
            "base_seed": self.base_seed,
            "features": ["recency_days", "frequency", "monetary"],
            "transform": {"frequency": "log1p", "monetary": "log1p"},
            "scaling": "StandardScaler refitted inside every repetition",
            "seed_repetitions": self.seed_repetitions,
            "bootstrap_repetitions": self.bootstrap_repetitions,
            "subsample_repetitions": self.subsample_repetitions,
            "subsample_fractions": list(self.subsample_fractions),
            "band_repetitions": self.band_repetitions,
            "activity_bands": [band.as_dict() for band in ACTIVITY_BANDS],
            "seed_scheme": (
                "seed: base+repetition; bootstrap: base+1000+repetition; "
                "subsample f: base+2000+round(f*100)*10+repetition; "
                "band b: base+4000+b*1000+repetition"
            ),
        }

    @property
    def fingerprint(self) -> str:
        """Stable hash of the protocol, used to detect mixed result files."""
        encoded = json.dumps(self.as_dict(), sort_keys=True).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()[:16]


@dataclass(frozen=True)
class StabilityThresholds:
    """Acceptance criteria agreed before the experiment runs.

    The thresholds are interpretation aids, not tuning targets: they are recorded in the
    output and applied unchanged. ``acceptable_mean_ari`` is the floor below which the
    segmentation is reported as unstable; ``minimum_cluster_jaccard`` prevents a good
    pooled average from hiding one collapsing segment.
    """

    strong_mean_ari: float = 0.75
    acceptable_mean_ari: float = 0.60
    seed_mean_ari: float = 0.90
    minimum_p05_ari: float = 0.55
    minimum_cluster_jaccard: float = 0.60

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable representation."""
        return {
            "strong_mean_ari": self.strong_mean_ari,
            "acceptable_mean_ari": self.acceptable_mean_ari,
            "seed_mean_ari": self.seed_mean_ari,
            "minimum_p05_ari": self.minimum_p05_ari,
            "minimum_cluster_jaccard": self.minimum_cluster_jaccard,
        }


@dataclass(frozen=True)
class FittedPipeline:
    """A scaler and model fitted together on one sample."""

    scaler: StandardScaler
    model: KMeans

    def assign(self, transformed: np.ndarray) -> np.ndarray:
        """Assign labels to transformed (unscaled) rows using this repetition's scaler."""
        return self.model.predict(self.scaler.transform(transformed)).astype(int)


@dataclass(frozen=True)
class ExperimentPlan:
    """One repetition: which customers to fit on, and which to score."""

    experiment_type: str
    repetition: int
    seed: int
    sample_indices: np.ndarray
    evaluation_indices: np.ndarray


@dataclass(frozen=True)
class RepetitionRecord:
    """Measured outcome of one repetition."""

    experiment_type: str
    repetition: int
    seed: int
    sample_size: int
    unique_customers: int
    evaluated_customers: int
    status: str
    error: str | None
    fitted_clusters: int | None
    ari: float | None
    nmi: float | None
    mean_jaccard: float | None
    median_jaccard: float | None
    min_jaccard: float | None
    cluster_sizes: str
    runtime_seconds: float

    def as_row(self, fingerprint: str) -> dict[str, Any]:
        """Return a CSV-ready row."""
        return {
            "protocol_fingerprint": fingerprint,
            "experiment_type": self.experiment_type,
            "repetition": self.repetition,
            "seed": self.seed,
            "sample_size": self.sample_size,
            "unique_customers": self.unique_customers,
            "evaluated_customers": self.evaluated_customers,
            "status": self.status,
            "error": self.error,
            "fitted_clusters": self.fitted_clusters,
            "ari": None if self.ari is None else round(self.ari, 6),
            "nmi": None if self.nmi is None else round(self.nmi, 6),
            "mean_jaccard": (
                None if self.mean_jaccard is None else round(self.mean_jaccard, 6)
            ),
            "median_jaccard": (
                None if self.median_jaccard is None else round(self.median_jaccard, 6)
            ),
            "min_jaccard": (
                None if self.min_jaccard is None else round(self.min_jaccard, 6)
            ),
            "cluster_sizes": self.cluster_sizes,
            "runtime_seconds": round(self.runtime_seconds, 4),
        }


def band_membership(frequency: pd.Series) -> dict[str, np.ndarray]:
    """Return the customer indices belonging to each predefined activity band.

    Args:
        frequency: Customer-level Frequency values.

    Returns:
        Mapping from band name to positional indices.

    Raises:
        StabilityError: An activity band has fewer than two customers.
    """
    values = pd.to_numeric(frequency, errors="raise").to_numpy()
    membership: dict[str, np.ndarray] = {}
    for band in ACTIVITY_BANDS:
        upper = band.maximum if band.maximum is not None else np.inf
        indices = np.flatnonzero((values >= band.minimum) & (values <= upper))
        if len(indices) < 2:
            raise StabilityError(
                f"Activity band {band.name!r} has {len(indices)} customers; at least two "
                "are required. Report the band as insufficient rather than merging it."
            )
        membership[band.name] = indices
    return membership


def _seed_for(
    protocol: StabilityProtocol,
    experiment_type: str,
    repetition: int,
    *,
    fraction: float | None = None,
    band_index: int = 0,
) -> int:
    """Return the deterministic seed for one repetition (scheme in the protocol record)."""
    if experiment_type == SEED_EXPERIMENT:
        return protocol.base_seed + repetition
    if experiment_type == BOOTSTRAP_EXPERIMENT:
        return protocol.base_seed + 1000 + repetition
    if experiment_type == SUBSAMPLE_EXPERIMENT:
        if fraction is None:
            raise StabilityError("Subsample repetitions need a sampling fraction.")
        return protocol.base_seed + 2000 + round(fraction * 100) * 10 + repetition
    if experiment_type == BAND_EXPERIMENT:
        return protocol.base_seed + 4000 + band_index * 1000 + repetition
    raise StabilityError(f"Unknown experiment type {experiment_type!r}.")


def bootstrap_indices(size: int, rng: np.random.Generator) -> np.ndarray:
    """Sample ``size`` customers with replacement, preserving multiplicity."""
    if size < 2:
        raise StabilityError(f"Bootstrap needs at least 2 customers; got {size}.")
    return rng.integers(0, size, size=size, dtype=np.int64)


def subsample_indices(
    size: int, fraction: float, rng: np.random.Generator
) -> np.ndarray:
    """Sample ``fraction`` of customers without replacement."""
    if not 0.0 < fraction < 1.0:
        raise StabilityError(f"Subsample fraction must be in (0, 1); got {fraction}.")
    count = max(2, int(np.floor(size * fraction)))
    if count >= size:
        raise StabilityError(
            f"Subsample of {fraction:.0%} from {size} customers is not a subsample."
        )
    return rng.choice(size, size=count, replace=False)


def fit_pipeline(
    transformed_sample: np.ndarray,
    n_clusters: int,
    n_init: int,
    seed: int,
) -> FittedPipeline:
    """Fit a fresh scaler and k-means model on one sample.

    Args:
        transformed_sample: Rows of transformed (unscaled) features for this repetition.
        n_clusters: Fixed at 3 for Phase 7.
        n_init: Number of k-means initialisations.
        seed: Seed for k-means initialisation.

    Returns:
        The fitted scaler and model.

    Raises:
        StabilityError: The sample is too small or has fewer distinct rows than clusters.
    """
    sample = np.asarray(transformed_sample, dtype=float)
    if sample.ndim != 2:
        raise StabilityError("Sample must be a two-dimensional array.")
    if len(sample) < n_clusters:
        raise StabilityError(
            f"Sample has {len(sample)} rows but {n_clusters} clusters are required."
        )
    if len(np.unique(sample, axis=0)) < n_clusters:
        raise StabilityError(
            f"Sample has fewer than {n_clusters} distinct feature rows; the cluster count "
            "cannot be fitted."
        )
    if not np.isfinite(sample).all():
        raise StabilityError("Sample contains non-finite feature values.")

    scaler = StandardScaler().fit(sample)
    scaled = scaler.transform(sample)
    model = KMeans(
        n_clusters=n_clusters,
        init="k-means++",
        n_init=n_init,
        random_state=seed,
    ).fit(scaled)
    return FittedPipeline(scaler=scaler, model=model)


def build_experiments(
    protocol: StabilityProtocol,
    n_customers: int,
    bands: dict[str, np.ndarray],
) -> list[ExperimentPlan]:
    """Enumerate every repetition in the protocol, with deterministic seeds.

    Args:
        protocol: Experiment protocol.
        n_customers: Size of the reference population.
        bands: Activity-band membership from :func:`band_membership`.

    Returns:
        The full list of repetitions, in execution order.
    """
    plans: list[ExperimentPlan] = []
    all_indices = np.arange(n_customers)

    for repetition in range(protocol.seed_repetitions):
        plans.append(
            ExperimentPlan(
                experiment_type=SEED_EXPERIMENT,
                repetition=repetition,
                seed=_seed_for(protocol, SEED_EXPERIMENT, repetition),
                sample_indices=all_indices,
                evaluation_indices=all_indices,
            )
        )

    for repetition in range(protocol.bootstrap_repetitions):
        seed = _seed_for(protocol, BOOTSTRAP_EXPERIMENT, repetition)
        sample = bootstrap_indices(n_customers, np.random.default_rng(seed))
        plans.append(
            ExperimentPlan(
                experiment_type=BOOTSTRAP_EXPERIMENT,
                repetition=repetition,
                seed=seed,
                sample_indices=sample,
                evaluation_indices=all_indices,
            )
        )

    for fraction in protocol.subsample_fractions:
        label = f"subsample_{round(fraction * 100)}"
        for repetition in range(protocol.subsample_repetitions):
            seed = _seed_for(
                protocol, SUBSAMPLE_EXPERIMENT, repetition, fraction=fraction
            )
            sample = subsample_indices(
                n_customers, fraction, np.random.default_rng(seed)
            )
            plans.append(
                ExperimentPlan(
                    experiment_type=label,
                    repetition=repetition,
                    seed=seed,
                    sample_indices=sample,
                    evaluation_indices=all_indices,
                )
            )

    for band_index, (name, members) in enumerate(bands.items()):
        for repetition in range(protocol.band_repetitions):
            seed = _seed_for(
                protocol, BAND_EXPERIMENT, repetition, band_index=band_index
            )
            # The pipeline is refitted on a bootstrap of the FULL population, then
            # scored only on the band's members. Fitting inside the band would answer a
            # different question ("does this band support three clusters of its own?") and
            # would be compared against global reference labels, which is not the claim
            # under test. This design asks: when the global segmentation is refitted, does
            # it reproduce *within this activity band*?
            sample = bootstrap_indices(n_customers, np.random.default_rng(seed))
            plans.append(
                ExperimentPlan(
                    experiment_type=f"{BAND_EXPERIMENT}:{name}",
                    repetition=repetition,
                    seed=seed,
                    sample_indices=sample,
                    evaluation_indices=members,
                )
            )

    LOGGER.info("Planned %d stability repetitions", len(plans))
    return plans


def run_repetition(
    plan: ExperimentPlan,
    transformed: np.ndarray,
    reference_labels: np.ndarray,
    protocol: StabilityProtocol,
) -> tuple[RepetitionRecord, tuple[JaccardDetail, ...]]:
    """Fit one repetition and compare its assignments with the reference.

    A failure is recorded as a row with ``status="failed"`` and the error message; it is
    never dropped. ``status="degraded"`` means the fit produced a different number of
    distinct clusters than requested, which is reported and counted separately.

    Args:
        plan: The repetition to run.
        transformed: All customers' transformed (unscaled) features.
        reference_labels: Phase 6 cluster assignment for every customer.
        protocol: Experiment protocol.

    Returns:
        The record and its per-cluster Jaccard details (empty when the run failed).
    """
    started = time.perf_counter()
    try:
        pipeline = fit_pipeline(
            transformed[plan.sample_indices],
            n_clusters=protocol.n_clusters,
            n_init=protocol.kmeans_n_init,
            seed=plan.seed,
        )
        candidate = pipeline.assign(transformed[plan.evaluation_indices])
        comparison = compare_partitions(
            reference_labels[plan.evaluation_indices], candidate
        )
        # Cluster count of the fitted model, not of the evaluated subset: a band may not
        # contain every cluster, which is not degradation of the fit.
        fitted_model_clusters = len(np.unique(pipeline.model.labels_))
    except (StabilityError, AgreementError, ValueError, np.linalg.LinAlgError) as error:
        LOGGER.warning(
            "Repetition %s/%d failed: %s", plan.experiment_type, plan.repetition, error
        )
        return (
            RepetitionRecord(
                experiment_type=plan.experiment_type,
                repetition=plan.repetition,
                seed=plan.seed,
                sample_size=len(plan.sample_indices),
                unique_customers=len(np.unique(plan.sample_indices)),
                evaluated_customers=len(plan.evaluation_indices),
                status="failed",
                error=str(error),
                fitted_clusters=None,
                ari=None,
                nmi=None,
                mean_jaccard=None,
                median_jaccard=None,
                min_jaccard=None,
                cluster_sizes="[]",
                runtime_seconds=time.perf_counter() - started,
            ),
            (),
        )

    fitted_clusters = fitted_model_clusters
    status = "ok" if fitted_clusters == protocol.n_clusters else "degraded"
    sizes = np.unique(candidate, return_counts=True)[1].tolist()

    record = RepetitionRecord(
        experiment_type=plan.experiment_type,
        repetition=plan.repetition,
        seed=plan.seed,
        sample_size=len(plan.sample_indices),
        unique_customers=len(np.unique(plan.sample_indices)),
        evaluated_customers=len(plan.evaluation_indices),
        status=status,
        error=None,
        fitted_clusters=fitted_clusters,
        ari=float(comparison["ari"]),
        nmi=float(comparison["nmi"]),
        mean_jaccard=comparison["mean_jaccard"],
        median_jaccard=comparison["median_jaccard"],
        min_jaccard=comparison["min_jaccard"],
        cluster_sizes=json.dumps([int(size) for size in sizes]),
        runtime_seconds=time.perf_counter() - started,
    )

    # A reference cluster with no members in the evaluated population is recorded with
    # ``jaccard=None`` (not zero): its absence is structural, e.g. a segment that does not
    # occur in a particular activity band. Omitting it would hide that fact.
    details = comparison["details"]
    evaluated_clusters = {detail.cluster for detail in details}
    absent = tuple(
        JaccardDetail(
            cluster=int(cluster),
            matched_cluster=None,
            jaccard=None,
            reference_size=0,
            matched_size=0,
            overlap=0,
        )
        for cluster in sorted({int(label) for label in np.unique(reference_labels)})
        if int(cluster) not in evaluated_clusters
    )
    return record, details + absent


class StabilityWriter:
    """Append results after every repetition and resume without overwriting them.

    The protocol fingerprint guards against mixing runs: pointing a new protocol at an
    existing result file raises instead of silently overwriting measured results.
    """

    def __init__(
        self,
        experiments_path: Path,
        clusters_path: Path,
        fingerprint: str,
        resume: bool = True,
    ) -> None:
        self.experiments_path = experiments_path
        self.clusters_path = clusters_path
        self.fingerprint = fingerprint
        self.completed: set[tuple[str, int]] = set()

        if experiments_path.exists() and experiments_path.stat().st_size > 0:
            existing = pd.read_csv(experiments_path, usecols=["protocol_fingerprint"])
            fingerprints = set(existing["protocol_fingerprint"].unique())
            if fingerprints != {fingerprint}:
                raise StabilityError(
                    f"{experiments_path} contains results from a different protocol "
                    f"({sorted(fingerprints)}). Write to a new output directory rather "
                    "than overwriting measured results."
                )
            if not resume:
                raise StabilityError(
                    f"{experiments_path} already exists and resume=False. Existing "
                    "results are never overwritten; choose a new output directory."
                )
            frame = pd.read_csv(
                experiments_path, usecols=["experiment_type", "repetition"]
            )
            self.completed = set(
                zip(
                    frame["experiment_type"],
                    frame["repetition"].astype(int),
                    strict=True,
                )
            )
            LOGGER.info(
                "Resuming: %d repetitions already recorded in %s",
                len(self.completed),
                experiments_path,
            )

        self.experiments_path.parent.mkdir(parents=True, exist_ok=True)
        self.clusters_path.parent.mkdir(parents=True, exist_ok=True)

    def is_complete(self, experiment_type: str, repetition: int) -> bool:
        """Return whether this repetition is already recorded."""
        return (experiment_type, repetition) in self.completed

    def append(
        self, record: RepetitionRecord, details: tuple[JaccardDetail, ...]
    ) -> None:
        """Write one repetition and its cluster rows immediately."""
        row = pd.DataFrame(
            [record.as_row(self.fingerprint)], columns=list(EXPERIMENT_COLUMNS)
        )
        header = (
            not self.experiments_path.exists()
            or self.experiments_path.stat().st_size == 0
        )
        row.to_csv(self.experiments_path, mode="a", header=header, index=False)

        if details:
            cluster_rows = pd.DataFrame(
                [
                    {
                        "protocol_fingerprint": self.fingerprint,
                        "experiment_type": record.experiment_type,
                        "repetition": record.repetition,
                        "cluster": detail.cluster,
                        "matched_cluster": detail.matched_cluster,
                        "jaccard": (
                            None if detail.jaccard is None else round(detail.jaccard, 6)
                        ),
                        "reference_size": detail.reference_size,
                        "matched_size": detail.matched_size,
                        "overlap": detail.overlap,
                    }
                    for detail in details
                ],
                columns=list(CLUSTER_COLUMNS),
            )
            cluster_header = (
                not self.clusters_path.exists()
                or self.clusters_path.stat().st_size == 0
            )
            cluster_rows.to_csv(
                self.clusters_path, mode="a", header=cluster_header, index=False
            )

        self.completed.add((record.experiment_type, record.repetition))


@dataclass(frozen=True)
class StabilityRun:
    """Completed experiment tables plus the protocol that produced them."""

    experiments: pd.DataFrame
    clusters: pd.DataFrame
    protocol: StabilityProtocol
    thresholds: StabilityThresholds
    reference_size: int
    band_sizes: dict[str, int]
    paths: dict[str, str]
    runtimes: dict[str, float]


def load_reference(
    rfm: pd.DataFrame,
    reference_path: Path | str = config.CLUSTERED_CUSTOMERS_PATH,
) -> np.ndarray:
    """Load the Phase 6 reference assignments and verify they align with the RFM table.

    Args:
        rfm: Customer RFM table, in the order used for features.
        reference_path: ``clustered_customers.csv`` from Phase 6.

    Returns:
        Reference cluster labels aligned by position with ``rfm``.

    Raises:
        StabilityError: The file is missing, misaligned, or lacks a cluster column.
    """
    path = Path(reference_path)
    if not path.is_file():
        raise StabilityError(
            f"Reference assignments not found at {path}. Run `python -m ml.model_selection` "
            "first; Phase 7 verifies the model that produced them."
        )
    reference = pd.read_csv(path)
    if "cluster" not in reference.columns or "CustomerID" not in reference.columns:
        raise StabilityError(f"{path} must contain CustomerID and cluster columns.")
    if len(reference) != len(rfm):
        raise StabilityError(
            f"Reference has {len(reference)} customers but RFM has {len(rfm)}."
        )
    if not np.array_equal(
        reference["CustomerID"].to_numpy(), rfm["CustomerID"].to_numpy()
    ):
        raise StabilityError(
            "Reference assignments are not aligned with the RFM table; refusing to compare "
            "customers by position."
        )
    if reference["cluster"].isna().any():
        raise StabilityError("Reference assignments contain missing cluster labels.")
    return reference["cluster"].to_numpy(dtype=int)


def run_stability(
    rfm_path: Path | str = config.CUSTOMER_RFM_PATH,
    reference_path: Path | str = config.CLUSTERED_CUSTOMERS_PATH,
    output_dir: Path | str = config.PROCESSED_DIR,
    protocol: StabilityProtocol | None = None,
    thresholds: StabilityThresholds | None = None,
    resume: bool = True,
) -> StabilityRun:
    """Run (or resume) the complete Phase 7 stability experiment.

    Args:
        rfm_path: Customer RFM table from Phase 5.
        reference_path: Phase 6 assignments to compare against.
        output_dir: Directory for the generated outputs (git-ignored).
        protocol: Experiment protocol; defaults to the documented Phase 7 protocol.
        thresholds: Acceptance criteria; defaults to the documented thresholds.
        resume: Skip repetitions already recorded under the same protocol fingerprint.

    Returns:
        The completed tables and metadata.

    Raises:
        StabilityError: Inputs are invalid or an existing result file conflicts.
    """
    active_protocol = protocol or StabilityProtocol()
    active_thresholds = thresholds or StabilityThresholds()

    rfm = load_rfm(rfm_path)
    _, transformed_frame = transform_features(rfm, FeatureConfig())
    transformed = transformed_frame.to_numpy(dtype=float)
    reference_labels = load_reference(rfm, reference_path)

    bands = band_membership(rfm["frequency"])
    band_sizes = {name: len(indices) for name, indices in bands.items()}
    plans = build_experiments(active_protocol, len(rfm), bands)

    out_dir = Path(output_dir)
    experiments_path = out_dir / config.STABILITY_EXPERIMENTS_PATH.name
    clusters_path = out_dir / config.STABILITY_CLUSTER_DETAILS_PATH.name
    writer = StabilityWriter(
        experiments_path, clusters_path, active_protocol.fingerprint, resume=resume
    )

    runtimes: dict[str, float] = {}
    executed = 0
    for plan in plans:
        if writer.is_complete(plan.experiment_type, plan.repetition):
            continue
        started = time.perf_counter()
        record, details = run_repetition(
            plan, transformed, reference_labels, active_protocol
        )
        writer.append(record, details)
        runtimes[plan.experiment_type] = (
            runtimes.get(plan.experiment_type, 0.0) + time.perf_counter() - started
        )
        executed += 1
        if executed % 25 == 0:
            LOGGER.info(
                "Completed %d/%d repetitions", len(writer.completed), len(plans)
            )

    experiments = pd.read_csv(experiments_path)
    clusters = (
        pd.read_csv(clusters_path)
        if clusters_path.exists()
        else pd.DataFrame(columns=list(CLUSTER_COLUMNS))
    )

    return StabilityRun(
        experiments=experiments,
        clusters=clusters,
        protocol=active_protocol,
        thresholds=active_thresholds,
        reference_size=len(rfm),
        band_sizes=band_sizes,
        paths={
            "experiments": str(experiments_path),
            "cluster_details": str(clusters_path),
        },
        runtimes={key: round(value, 2) for key, value in runtimes.items()},
    )


def main() -> None:
    """Run the Phase 7 experiment (resuming if possible) and print the verdict."""
    logging.basicConfig(
        level=logging.INFO, format="%(levelname)s %(name)s: %(message)s"
    )
    from ml.stability_report import write_stability_outputs

    run = run_stability()
    report = write_stability_outputs(
        experiments=run.experiments,
        clusters=run.clusters,
        protocol=run.protocol.as_dict(),
        thresholds=run.thresholds.as_dict(),
        reference_size=run.reference_size,
        band_sizes=run.band_sizes,
        runtimes=run.runtimes,
    )
    print(
        json.dumps(
            {
                "verdict": report["assessment"]["verdict"],
                "failed_checks": report["assessment"]["failed_checks"],
                "experiment_summary": report["experiment_summary"],
                "outputs": report["outputs"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
