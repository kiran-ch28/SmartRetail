# STABILITY VERIFICATION

**Phase:** 7 — stability verification of the Phase 6 segmentation.

**Status:** implemented and executed. Every number in this document was produced by a run of
`python -m ml.stability` on 2026-12-06 against the Phase 5 RFM table
(`data/processed/customer_rfm.csv`, 4,338 customers) and the Phase 6 assignments
(`data/processed/clustered_customers.csv`). Nothing here is projected, estimated or copied
from another source.

---

## 1. Why stability verification is necessary

Clustering is a search over an objective function, not a measurement of an objective fact.
K-Means starts from random initial centroids and stops at a local optimum; which optimum it
finds depends on the initialisation, and which customers sit near a boundary depends on the
sample used to fit the scaler and the centroids. Two runs that look identical in a report can
differ in the customers assigned to each segment.

Business action is taken per customer. If a retention budget is spent on "lapsed, low value"
customers, then those customers must actually be lapsed and low value. A segmentation that
moves materially under a different random seed or a different sample of the same population
cannot carry that weight, however good its silhouette score is. Internal validation measures
answer "how compact and separated are these clusters in this run"; they do not answer "would
this segmentation reappear if the run were repeated". Stability verification answers the
second question, and it is the distinguishing requirement of this project.

Phase 6 selected a configuration. Phase 7 asks whether that selection is a property of the
customer base or a property of one particular fit.

## 2. What instability means in customer segmentation

Instability is not one phenomenon. Four kinds are distinguished here, because they have
different causes and different remedies:

| Kind | What changes between runs | Typical cause |
|---|---|---|
| Initialisation instability | Cluster boundaries shift because K-Means converged to a different local optimum | Random initial centroids, near-tied centroids, elongated clusters |
| Sampling instability | Boundaries shift because the fitted scaler and centroids saw a different sample | Small clusters, extreme customers, features with heavy tails |
| Preprocessing instability | Assignments shift because the scaling itself changed | Scaler fitted on a different population; log/capping choices |
| Sub-population instability | A segment is stable overall but unstable for a group of customers | A group that sits across a boundary, or a segment that barely exists inside that group |

An unstable segment is not necessarily a wrong one; it is an unreliable one. The honest
response is to describe which segments are robust and which are sensitive, and to constrain
claims about the sensitive ones. A negative stability result is a valid project outcome
(PROJECT_SPEC §9).

## 3. The Phase 6 reference model

Phase 7 evaluates a fixed model; it does not re-select it.

| Item | Value |
|---|---|
| Algorithm | K-Means (`sklearn.cluster.KMeans`) |
| Clusters | `k = 3` |
| Initialisation | `k-means++`, `n_init = 10` |
| Seed | 42 |
| Features | Recency (`recency_days`), Frequency (`frequency`), Monetary (`monetary`) |
| Transformations | `log1p` on Frequency and Monetary; Recency untransformed |
| Scaling | `StandardScaler` |
| Fit population | All 4,338 customers |

Phase 6 internal validation for this configuration: silhouette **0.4157**, Davies–Bouldin
**0.8249**, Calinski–Harabasz **4393.73**, inertia 4299.20.

Measured reference assignments (from `cluster_profiles.csv`):

| Cluster | Customers | Share | Mean recency (days) | Mean frequency | Mean monetary (£) | Phase 6 proposed label |
|---|---|---|---|---|---|---|
| 0 | 2,038 | 46.98 % | 54.3 | 2.05 | 612.67 | moderately recent, moderate frequency, mid-value |
| 1 | 980 | 22.59 % | 254.7 | 1.39 | 397.03 | lapsed, infrequent, low value |
| 2 | 1,320 | 30.43 % | 29.6 | 9.84 | 5,492.04 | recent, frequent, high value |

These labels are measured heuristics from Phase 6, not validated business categories. Cluster
identifiers 0/1/2 are arbitrary integers produced by K-Means; every comparison in Phase 7 is
label-invariant or label-matched for exactly that reason.

## 4. Experimental methodology

The protocol was fixed in code (`StabilityProtocol` in `ml/stability.py`) before any
experiment was run. The full protocol is serialised into `stability_report.json` together with
a SHA-256 fingerprint of its canonical JSON form, and every output row can be traced to it.

Rules applied to every repetition, without exception:

1. A fresh pipeline is constructed from the repetition's own sample: transform → fit
   `StandardScaler` on the sample → fit K-Means on the scaled sample.
2. The Phase 6 scaler is never used, and the Phase 6 model is never refitted on a resample.
3. The Phase 6 assignments are the fixed reference partition. They are read from
   `clustered_customers.csv` and validated positionally against `customer_rfm.csv`; a
   misalignment raises instead of producing a silent mismatch.
4. Every repetition's result is recorded, including failures (with the error text and no
   metrics). Nothing is dropped silently.
5. Seeds are derived deterministically from the base seed and the experiment type, so a
   stopped run resumes without changing any already-computed result.
6. Results are appended to disk after each repetition, so an interrupted run loses at most
   one repetition.

The fixed model configuration was not varied: same algorithm, `k`, initialisation and
`n_init` in every repetition. Phase 7 measures robustness of the Phase 6 solution; it does not
search for a better one.

## 5. Why the scaler is refitted in every repetition

The scaler stores the mean and standard deviation of the fitting population. If the Phase 6
scaler (fitted on all 4,338 customers) were reused inside a bootstrap or subsample
repetition, every repetition would carry information about customers it was not allowed to
see. Two things would then be wrong:

- **Leakage.** The repetition's clustering would be computed on values standardised with
  statistics from the held-out customers, so the "resample" would not be an independent
  refit.
- **Understated instability.** Standardisation would be identical across repetitions, hiding
  the contribution of scaling to boundary movement — one of the four kinds of instability in
  §2. A stability study that reuses the global scaler measures the clustering step only.

Phase 7 therefore refits transform and scaler inside each repetition, and this is enforced by
construction: `fit_pipeline()` accepts only the repetition's sample and returns a pipeline
whose scaler was fitted on that sample. The behaviour is covered by
`test_scaler_is_refitted_on_the_repetition_sample`, which asserts that a global scaler and a
sample scaler produce different means and scales, and by `test_transform_features_returns_unscaled_values`,
which prevents the earlier Phase 6 refactor from reintroducing pre-scaled inputs.

## 6. The four experiments

### A. Random-seed stability

10 repetitions on the complete population, seeds 42–51. The sample is the full table, so only
the initialisation changes: this isolates K-Means initialisation variance. Each repetition
fits its own scaler (identical data, so identical scaler) and its own model, then the complete
population is compared with the reference partition.

### B. Bootstrap stability

50 repetitions, customers sampled **with replacement**, 4,338 draws each. Multiplicity is
preserved during fitting: a customer drawn three times contributes three rows to the scaler
fit and to the K-Means fit, which is what a bootstrap estimate of sampling variability
requires. After fitting, the fitted pipeline assigns the **complete reference population**,
and that full assignment is compared with the reference partition. Records include the seed,
the sample size, and the number of *unique* customers in the sample (mean 2,738, i.e. 63.1 %
of 4,338 — the expected distinct-count of a bootstrap).

### C. Subsample stability

50 repetitions at 80 % and 50 repetitions at 50 %, sampled **without replacement**
(3,470 and 2,169 customers). The fresh pipeline is fitted only on the subsample, then assigns
the complete reference population for comparison. This tests whether segment boundaries depend
on a small number of customers; the 80 % case is the realistic "some customers are missing"
scenario.

### D. Activity-band stability

Bands were defined from the original Frequency distribution **before** any band result was
computed:

| Band | Frequency range | Customers |
|---|---|---|
| `single_invoice` | exactly 1 | 1,493 |
| `occasional_2_4` | 2–4 | 1,731 |
| `regular_5_14` | 5–14 | 924 |
| `frequent_15_plus` | ≥ 15 | 190 |

30 repetitions per band. Each repetition bootstraps the **full population**, fits the pipeline
on that bootstrap, assigns all customers, and then scores agreement **only on the band's
members** against the reference labels restricted to those members.

This design choice matters and is documented rather than hidden. An earlier prototype fitted
K-Means *inside* each band and scored against global reference labels; that produced ARI
values of 0.03–0.46 even though the global segmentation was demonstrably stable. The reason is
that a band-local 3-cluster model answers a different question — "does this band support three
clusters of its own?" — and compares it to a partition defined on the whole population. The
current design asks the question the project actually claims: *when the global pipeline is
refitted, does it reproduce within this activity band?* The prototype was discarded before any
final result was recorded.

`frequent_15_plus` contains 190 customers, which is sufficient for three-cluster evaluation in
principle, but in the Phase 6 reference partition those 190 customers are **all** in cluster 2
(see §10). That band therefore contains no reference boundary to reproduce, and its agreement
score is degenerate rather than evidence of quality.

## 7. ARI, NMI and Jaccard in plain language

All three compare two partitions of the same customers. None requires the cluster numbers to
agree, which is essential because they never do.

**Adjusted Rand Index (ARI).** Count every pair of customers. A pair is *consistent* if both
partitions put the two customers together, or both keep them apart. The Rand Index is the
fraction of consistent pairs; the *adjusted* version corrects for the number of agreements
expected by chance given the two cluster-size distributions. ARI is 1.0 for identical
partitions, about 0.0 for chance-level agreement, and can be negative for worse-than-chance
agreement. It is the primary metric here because it is chance-corrected and symmetric.

**Normalised Mutual Information (NMI).** Measures how much knowing a customer's cluster in one
partition reduces uncertainty about its cluster in the other, normalised to [0, 1]. It does not
assume equal cluster sizes, so it complements ARI when segments are unbalanced — as they are
here (2,038 / 980 / 1,320).

**Jaccard similarity (per cluster, after matching).** For a reference cluster and its matched
repetition cluster, Jaccard is the number of shared customers divided by the number of
customers in either cluster. 1.0 means the two sets are identical; 0.0 means no overlap. ARI
and NMI are pooled over all customers, so three stable clusters plus one unstable cluster can
still produce a high pooled score. Per-cluster Jaccard exposes that failure mode: it is
reported per cluster, then summarised as mean, median and minimum.

Mean and minimum Jaccard are reported, but conclusions use the **mean per cluster**, not the
single worst repetition, because one repetition with a very small cluster can produce a zero
Jaccard on that cluster while the segmentation as a whole is unchanged (see §10).

## 8. Cluster-label matching and why it is necessary

K-Means assigns labels 0, 1, 2 in an order determined by initialisation, so the same three
segments can appear as (0, 1, 2) in one run and (2, 0, 1) in the next. Comparing "cluster 0"
across runs without matching would compare different segments and report disagreement where
there is none.

Phase 7 therefore computes a one-to-one assignment between reference clusters and repetition
clusters that maximises total customer overlap, using the Hungarian algorithm
(`scipy.optimize.linear_sum_assignment` on the overlap matrix). ARI and NMI need no matching —
they are permutation-invariant by construction and are computed directly — but per-cluster
Jaccard does, and is computed only after matching.

Empty and missing clusters are handled explicitly:

- If a repetition produces fewer than three clusters, the repetition is recorded with status
  `degraded` and its fitted cluster count, rather than being silently treated as a normal
  result.
- If a reference cluster has no members in the evaluated population (for example a segment
  absent from an activity band), its row is written with `reference_size = 0` and
  `jaccard = NULL`, and counted in `not_evaluated_repetitions`. This is deliberately *not*
  recorded as zero overlap: absence is structural, not disagreement.
- If a reference cluster has members but its matched repetition cluster is empty or the
  Hungarian assignment leaves it unmatched, its row is written with Jaccard 0 and counted in
  `missing_match_repetitions`.

## 9. Parameters, seeds and pre-registered thresholds

### Protocol (recorded in `stability_report.json → protocol`)

| Parameter | Value |
|---|---|
| Algorithm / `k` / init / `n_init` | K-Means / 3 / `k-means++` / 10 |
| Base seed | 42 |
| Seed repetitions | 10 |
| Bootstrap repetitions | 50 |
| Subsample repetitions | 50 at 0.8, 50 at 0.5 |
| Activity-band repetitions | 30 per band |
| **Total repetitions** | **280** |
| Protocol fingerprint | SHA-256 of the canonical protocol JSON, stored in the report |

### Seed scheme

| Experiment | Seeds used | Observed range |
|---|---|---|
| Random seed | `42 + repetition` | 42–51 |
| Bootstrap | `1042 + repetition` | 1042–1091 |
| Subsample 80 % | `2842 + repetition` | 2842–2891 |
| Subsample 50 % | `2542 + repetition` | 2542–2591 |
| Band `single_invoice` | `4042 + repetition` | 4042–4071 |
| Band `occasional_2_4` | `5042 + repetition` | 5042–5071 |
| Band `regular_5_14` | `6042 + repetition` | 6042–6071 |
| Band `frequent_15_plus` | `7042 + repetition` | 7042–7071 |

Seeds appear in `stability_experiments.csv`, so every recorded metric is reproducible from the
file alone.

### Thresholds — fixed before the experiment, not adjusted afterwards

Declared in `StabilityThresholds` before the run; the same values are written into the report.

| Criterion | Threshold | Why this value |
|---|---|---|
| Seed mean ARI | ≥ 0.90 | Seed variation should be small for a well-separated K-Means solution; a lower value means the initialisation is choosing materially different partitions. |
| Pooled mean ARI (bootstrap + both subsamples) | ≥ 0.75 for *stable*; ≥ 0.60 for *partially stable*; below 0.60 *unstable* | 0.75 is a level at which segment membership is mostly preserved (roughly, most customers keep their segment); 0.60 is the floor below which segment-level action is not defensible. |
| Worst 5th-percentile ARI | ≥ 0.55 | Guards against a good mean produced by a few good repetitions and a long weak tail. |
| Minimum mean per-cluster Jaccard | ≥ 0.60 | A segment that keeps fewer than ~60 % of its members on average is not a stable segment even if pooled ARI is high. |
| Worst activity-band mean ARI | ≥ 0.60 | Prevents a stable pooled result from hiding a band where the segmentation does not reproduce. |
| Failed repetitions | 0 | A failure is a defect in the experiment, not a stability result; it must be explained, not averaged away. |

Verdict logic (`assess_stability` in `ml/stability_report.py`): **stable** when every check
passes; **stable_with_failed_repetitions** when the only failure is recorded failed
repetitions; **partially_stable** when the pooled mean and 5th percentile are at least the
minimum acceptable values but other checks fail; **unstable** otherwise.

## 10. Measured results

### 10.1 Per-experiment agreement (all 280 repetitions recorded, 0 failed, 0 degraded)

| Experiment | Reps | Mean ARI | Median ARI | SD | Min | p05 | p95 | Mean NMI | Mean Jaccard | Min cluster Jaccard | Runtime (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Random seed | 10 | 0.9986 | 0.9993 | 0.0013 | 0.9962 | 0.9966 | 0.9997 | 0.9968 | 0.9991 | 0.9978 | 0.35 |
| Bootstrap | 50 | 0.9750 | 0.9774 | 0.0118 | 0.9493 | 0.9517 | 0.9918 | 0.9590 | 0.9844 | 0.9694 | 1.49 |
| Subsample 80 % | 50 | 0.9872 | 0.9878 | 0.0082 | 0.9638 | 0.9734 | 0.9971 | 0.9778 | 0.9922 | 0.9784 | 1.44 |
| Subsample 50 % | 50 | 0.9738 | 0.9751 | 0.0104 | 0.9454 | 0.9560 | 0.9908 | 0.9580 | 0.9839 | 0.9676 | 1.38 |
| Band: single invoice | 30 | 0.9857 | 0.9827 | 0.0097 | 0.9655 | 0.9746 | 1.0000 | 0.9708 | 0.9841 | 0.6626 | 0.96 |
| Band: occasional 2–4 | 30 | 0.9466 | 0.9464 | 0.0249 | 0.8935 | 0.9000 | 0.9838 | 0.9129 | 0.9576 | 0.9157 | 0.97 |
| Band: regular 5–14 | 30 | 0.9330 | 0.9443 | 0.0559 | 0.7773 | 0.8188 | 0.9988 | 0.8695 | 0.8913 | 0.7619 | 0.89 |
| Band: frequent ≥ 15 | 30 | 1.0000 | 1.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.84 |

Runtime column = sum of the per-repetition `runtime_seconds` each repetition recorded for
fitting and comparison: **8.32 s** in total. Wall-clock time for the whole command, including
incremental CSV writes and the summary/report, was **9.33 s** (`runtimes_seconds` in the JSON
report). The low cost is why all required repetition counts were completed without reduction.

### 10.2 Per-cluster Jaccard after Hungarian matching

Reference sizes: cluster 0 = 2,038; cluster 1 = 980; cluster 2 = 1,320.

| Experiment | Cluster 0 | Cluster 1 | Cluster 2 |
|---|---|---|---|
| Random seed | 0.9991 (min 0.9975) | 0.9991 (min 0.9990) | 0.9992 (min 0.9970) |
| Bootstrap | 0.9837 (min 0.9672) | 0.9845 (min 0.9622) | 0.9851 (min 0.9614) |
| Subsample 80 % | 0.9917 (min 0.9765) | 0.9933 (min 0.9732) | 0.9917 (min 0.9750) |
| Subsample 50 % | 0.9831 (min 0.9650) | 0.9860 (min 0.9616) | 0.9827 (min 0.9614) |
| Band: single invoice | 0.9931 (min 0.9833) | 0.9925 (min 0.9821) | **0.9667 (min 0.0000)** |
| Band: occasional 2–4 | 0.9783 (min 0.9561) | 0.9592 (min 0.9014) | 0.9352 (min 0.8415) |
| Band: regular 5–14 | **0.8470 (min 0.6129)** | **0.8323 (min 0.6000)** | 0.9947 (min 0.9844) |
| Band: frequent ≥ 15 | not present | not present | 1.0000 |

### 10.3 Band composition of the reference partition (measured, not assumed)

| Band | Cluster 0 | Cluster 1 | Cluster 2 |
|---|---|---|---|
| Single invoice (1,493) | 778 | 714 | **1** |
| Occasional 2–4 (1,731) | 1,229 | 256 | 246 |
| Regular 5–14 (924) | **31** | **10** | 883 |
| Frequent ≥ 15 (190) | 0 | 0 | 190 |

This table explains the band results more directly than ARI does. The frequent band contains
only cluster-2 customers, so there is no boundary inside it to reproduce: ARI 1.0 there is
degenerate. The regular band's clusters 0 and 1 have only 31 and 10 members inside the band,
which is why their Jaccards (0.85, 0.83) are the lowest in the study and their worst
repetitions reach 0.60–0.61.

### 10.4 Verdict computed by the pre-registered rule

| Check | Value | Threshold | Passed |
|---|---|---|---|
| Seed mean ARI | 0.9986 | ≥ 0.90 | yes |
| Pooled mean ARI (bootstrap + subsamples) | 0.9787 | ≥ 0.75 | yes |
| Worst p05 ARI | 0.9517 | ≥ 0.55 | yes |
| Minimum mean per-cluster Jaccard | 0.9827 | ≥ 0.60 | yes |
| Worst band mean ARI | 0.9330 | ≥ 0.60 | yes |
| Failed repetitions | 0 | 0 | yes |

**Verdict: `stable`**, with no failed checks. Repetition health: 280 recorded, 280 expected,
0 failed, 0 degraded.

### 10.5 Visualisations

No plots were generated. `matplotlib` is not installed in the project environment, and the
brief permits visualisations "if useful" while DEVELOPMENT_RULES §9 forbids adding a
dependency that is not needed. The tables in §10 carry the same information: agreement
distributions are fully described by min/p05/median/p95/max and SD, and the band analysis is
a cross-tabulation. Adding a plotting library would be a presentation change, not an
analytical one, and is recorded here as a deliberate limitation rather than an omission.

## 11. Interpretation: which segments are robust, which are sensitive

**Robust.**

- The three-segment structure is a property of the customer base, not of one fit. Across 10
  seeds, 150 resamples and 120 band repetitions, the worst pooled ARI is 0.945 and the mean
  per-cluster Jaccard never falls below 0.962 for the whole-population experiments.
- All three segments are individually stable at whole-population level: mean Jaccard 0.983–0.993
  for each cluster under bootstrap and both subsamples. No segment is carried by a handful of
  extreme customers; the 50 % subsample barely differs from the 80 % subsample (mean ARI 0.9738
  vs 0.9872).
- The largest, most valuable segment (cluster 2, 1,320 customers, 81.6 % of revenue) is the most
  reproducible: it is 100 % intact inside the frequent band and has the highest per-cluster
  Jaccard in every whole-population experiment.

**Sensitive.**

- **Mid-activity customers are the weakest area.** The regular band (5–14 invoices) has the
  lowest mean ARI (0.933), the largest spread (SD 0.056, min 0.777) and the lowest cluster
  Jaccards (0.85 and 0.83 for clusters 0 and 1). The cause is visible in §10.3: only 31 and 10
  of those clusters' members fall in this band, so a handful of customers changing side moves
  Jaccard by several points. This is a statement about small within-band support, not about a
  defective global segment.
- **Tiny in-band segment memberships are unstable by arithmetic.** The single-invoice band
  contains exactly one cluster-2 customer. In 1 of 30 repetitions that customer was matched
  elsewhere, dropping that cluster's Jaccard to 0 for that repetition; the mean stays 0.967.
  A Jaccard on a one-member set can only be 0 or 1 and should not be read as a reliability
  signal.
- **The frequent band cannot be evaluated for boundary stability.** It contains one segment
  only, so its perfect agreement is structural. It is evidence that cluster 2 is homogeneous
  among frequent buyers, not evidence that the segmentation is stable there — there is no
  boundary to be stable.

**What is not claimed.** A pooled ARI of 0.979 does not mean every customer would keep their
segment under resampling. It means the partition as a whole is reproduced closely. At the
individual-customer level, the bootstrap minimum of 0.945 implies a small number of boundary
customers do move, and the regular-band results show where. Segment-level decisions (campaign
targeting by segment) are supported; customer-level decisions that hinge on a single
individual's segment near a boundary are not, and should be treated as probabilistic.

## 12. Failed experiments and corrections

No repetition failed: all 280 recorded `ok`, with three fitted clusters each. Four defects
were found and fixed **during implementation, before the recorded run**; they are documented
because hiding them would misrepresent the process.

1. **Band experiment design was wrong in the first prototype.** It fitted K-Means inside each
   band and compared to global reference labels, producing ARI 0.03–0.46 for the regular band
   despite a stable global solution. Diagnosis: the comparison was between a band-local
   partition and a global partition, not a reproduction test. Corrected to bootstrap the full
   population and score within the band (§6D). The prototype numbers were discarded and are
   not reported as results.
2. **`degraded` status was computed from the evaluated subset.** A band that does not contain
   all three segments was marked `degraded` even though the model had fitted three clusters.
   Corrected to use the fitted model's cluster count; band coverage is now reported separately
   through `not_evaluated_repetitions`.
3. **Filename collision destroyed cluster detail rows.** The per-repetition cluster file and
   the aggregated cluster summary both used `cluster_stability.csv`; the summary overwrote 840
   detail rows. Fixed by splitting the outputs: `stability_cluster_details.csv` (raw, written
   incrementally) and `cluster_stability.csv` (aggregated). The experiment was then re-run from
   scratch with the same protocol and seeds, producing the numbers in §10.
4. **Two unit tests asserted behaviour the code did not promise** — a specific winner of a
   Hungarian tie, and a protocol-mismatch check against a file that had never been written.
   The tests were corrected; the production code was not changed to satisfy them.

## 13. Limitations and threats to validity

- **One dataset, one retailer, one year.** UCI Online Retail (352) is a single UK giftware
  wholesaler in 2010–11. Stability here is stability *for this population*. A different
  retailer, country or period may produce different boundaries.
- **Stability is conditional on `k = 3`.** Phase 7 verifies the selected solution. It does not
  test whether a different `k` would be more stable; Phase 6 already fixed `k` by a
  pre-declared rule, and varying it now would change the question.
- **ARI depends on cluster sizes.** With segments of 2,038/980/1,320, ARI penalises movement in
  the small cluster more heavily than its share suggests. NMI is reported alongside for this
  reason, and per-cluster Jaccard gives the direct view.
- **Bootstrap repetitions are not independent samples of the population.** They resample the
  same 4,338 customers, so they measure sensitivity to which customers are included, not
  sampling error in a wider population.
- **Bootstrap multiplicity weights some customers heavily.** That is correct for a bootstrap,
  but it means a single extreme customer can influence a repetition's centroids more than in
  the original fit.
- **Band scoring is conditional on a full-population refit.** It measures reproduction of the
  global segmentation within a band, not the stability of a segmentation designed for that
  band. This is the intended claim, but it should not be quoted as "segmentation is stable for
  frequent customers" in isolation.
- **Thresholds are judgement-based.** 0.75/0.60/0.55/0.60 are defensible conventions, not
  derived from a power analysis. They were fixed before the run and not tuned afterwards; a
  different set would change the verdict label, though not the measured values.
- **No visualisation.** See §10.5.
- **Deterministic seed derivation is not a substitute for independent replication** on another
  dataset or a later time window.
- **Only one preprocessing variant was tested.** `log1p` plus `StandardScaler` was the Phase 6
  choice; capping Monetary at the 99th percentile, mentioned as a sensitivity check in
  DATASET_RESEARCH §5.2, was not run in Phase 7.

## 14. Reproduction

Prerequisites: Python 3.12 virtual environment with `requirements.txt` installed, and the
Phase 5 and Phase 6 outputs present. From the repository root:

```bash
# 1. Phase 5: download (checksum-verified), clean, build RFM
./.venv/Scripts/python.exe -m ml.download
./.venv/Scripts/python.exe -m ml.pipeline

# 2. Phase 6: cluster, evaluate, select k=3 / seed 42, write the reference assignments
./.venv/Scripts/python.exe -m ml.model_selection

# 3. Phase 7: run (or resume) all 280 stability repetitions, then write summaries
./.venv/Scripts/python.exe -m ml.stability
```

Expected end state after step 3:

| File | Rows (excluding header) |
|---|---|
| `data/processed/stability_experiments.csv` | 280 (10 + 50 + 50 + 50 + 4 × 30) |
| `data/processed/stability_cluster_details.csv` | 840 (3 rows per repetition) |
| `data/processed/stability_summary.csv` | 8 experiment types |
| `data/processed/cluster_stability.csv` | 24 (8 types × 3 clusters) |
| `data/processed/stability_report.json` | protocol, thresholds, assessment, runtimes |

Re-running the command resumes: completed `(experiment_type, repetition)` pairs are skipped,
and the writer refuses to append if the protocol fingerprint differs or if results exist and
`resume=False`. That prevents a changed protocol from being mixed into measured results.

To verify the implementation:

```bash
./.venv/Scripts/python.exe -m pytest -q          # 144 tests
./.venv/Scripts/python.exe -m ruff check ml tests
./.venv/Scripts/python.exe -m ruff format --check ml tests
```

All generated files are under `data/processed/`, which is git-ignored (`.gitignore` line 223,
`data/processed/*`). No fitted stability model is stored: only the scaler/centroids needed for
a repetition's assignment are held in memory, because the metrics and assignments are what the
study reports, not the models.

## 15. Presentation in the frontend (Phase 9)

The Phase 9 dashboard displays these results read-only. It does not re-run repetitions, re-match
clusters or recompute any agreement statistic; it formats values that are present in the Phase 7
outputs.

| Frontend surface | Source | Behaviour |
|---|---|---|
| Verdict panel | `stability_report.json → assessment.verdict` | Displays the recorded verdict, never a client-side judgement. |
| Acceptance checks | `assessment.checks` | Shows measured value, recorded threshold and the recorded pass flag. Thresholds are labelled project-defined, not industry standards. |
| Experiment summary | `stability_summary.csv` | All eight families, including repetitions recorded/expected, ARI, NMI, Jaccard and runtime. |
| Per-cluster Jaccard | `cluster_stability.csv` | `NULL` values render as “Not evaluated”, never as zero. |
| Band composition | `clustered_customers.csv` counts | Each band’s cluster counts are shown beside its ARI, so thin support is visible. |
| Protocol | `stability_report.json → protocol` | Fingerprint (copyable), seed scheme, repetitions, group runtimes. |
| Caveats | Written from §11–§13 | Includes the degenerate 15+ band and the distinction between stability and business value. |

The 15+ invoice band is explicitly described in the interface as degenerate because all 190 of its
customers belong to cluster 2. The 5–14 band is shown alongside its 31 / 10 / 883 cluster counts so
its lower agreement can be read with its limited support in view. ARI, NMI and Jaccard each have a
plain-language explanation and an accessible information popover.

The frontend runs on fixtures generated from these files (`npm run fixtures`) and states that it is
in local demo mode. Architecture, screenshots and limitations are in
[`FRONTEND_GUIDE.md`](FRONTEND_GUIDE.md); the implementation log is
[`PROJECT_SPEC.md`](PROJECT_SPEC.md) §16.
