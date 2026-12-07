# PROJECT_SPEC

**Project title:** Stability-Verified Customer Segmentation for Retail Using Machine Learning

**Document status:** Planning baseline. Written during Phase 3 (knowledge base); updated in
Phase 4 with the dataset decision, in Phase 5 with the implemented ingestion, cleaning and
RFM pipeline, in Phase 6 with clustering and model selection, and in Phase 7 with the
executed stability experiment. Intended behaviour is described throughout; nothing is
implemented unless it appears in
[Planned versus implemented](#11-planned-versus-implemented). Stability numbers live in
[`STABILITY_VERIFICATION.md`](STABILITY_VERIFICATION.md).

---

## 1. Problem statement

Retail businesses accumulate transactional records but rarely convert them into a
defensible picture of *who their customers are*. Segmentation is routinely attempted with
ad-hoc clustering: a single run, an arbitrary number of clusters, no check that the
segments would survive a different random seed or a different sample of the same
population. Such segments are often presented to stakeholders as fact when they may be
artefacts of one arbitrary configuration.

The problem this project addresses is twofold:

1. **Analytical** — derive customer segments from retail transaction data using RFM
   (Recency, Frequency, Monetary) features and machine-learning clustering.
2. **Epistemic** — verify that those segments are *stable* before they are used to justify
   business action, and report the evidence for that stability alongside the segments.

## 2. Motivation and objectives

Customer segments drive retention campaigns, loyalty tiers, assortment decisions and
marketing spend. A segment that shifts materially when the model is re-run with a
different seed cannot safely carry that weight, and unstable segments are a common,
under-reported failure mode in applied segmentation work.

Objectives, in priority order:

| # | Objective |
|---|---|
| O1 | Turn raw retail transaction data into a validated, leakage-free analytical dataset. |
| O2 | Engineer RFM features with explicit, documented definitions. |
| O3 | Produce customer segments via clustering, with the number of clusters and algorithm justified rather than assumed. |
| O4 | Evaluate cluster quality using internal validation measures and business interpretability. |
| O5 | Quantify segment stability across random seeds, resampled data and subsamples. |
| O6 | Translate segments into actionable, plainly worded retail insights. |
| O7 | Expose segments and their stability evidence through an API and a dashboard. |

## 3. Core features and expected outcomes

### Features (intended)

- Ingestion and profiling of retail transaction data.
- Data quality validation (missing values, duplicates, negative or zero amounts,
  impossible timestamps, identifier integrity).
- RFM feature construction at customer level.
- Clustering with comparison across candidate algorithms and cluster counts.
- Cluster quality evaluation and segment profiling.
- Stability verification across seeds, bootstrap resamples and subsamples.
- Read-only API exposing segments, metrics and stability results.
- Dashboard visualising segment distribution, RFM profiles and stability evidence.

### Expected outcomes

- A reproducible pipeline that maps a transaction dataset to labelled customer segments.
- A documented statement of how stable those segments are, with the method and
  configuration that produced it.
- Segment profiles expressed in business terms (e.g. "high value, recently active") that
  are traceable back to measured RFM values.

No outcome in this section carries a promised metric value. Target thresholds are to be
agreed before the corresponding experiment and recorded when measured; see
[Success criteria](#12-success-criteria).

## 4. Functional requirements

| ID | Requirement |
|---|---|
| FR-1 | The system shall accept a retail transaction dataset and report its schema, row counts and quality issues before analysis. |
| FR-2 | The system shall reject or explicitly flag records that cannot yield valid RFM values, and shall record how many were affected. |
| FR-3 | The system shall compute Recency, Frequency and Monetary values per customer using definitions fixed in configuration and documented in output. |
| FR-4 | The system shall support at least two clustering algorithms and a configurable candidate range of cluster counts. |
| FR-5 | The system shall select a cluster configuration using documented evaluation criteria, not a hard-coded constant. |
| FR-6 | The system shall assign every analysed customer to exactly one segment and persist the assignment. |
| FR-7 | The system shall compute cluster-quality metrics and persist them with the run configuration. |
| FR-8 | The system shall run stability experiments across at least: multiple random seeds, bootstrap resamples, and subsamples of the customer population. |
| FR-9 | The system shall report stability as a quantified comparison between runs (segment-label agreement and per-cluster overlap), not as a pass/fail assertion alone. |
| FR-10 | The system shall expose segments, segment profiles and stability results through a read-only HTTP API. |
| FR-11 | The system shall present segments and stability evidence in a dashboard. |
| FR-12 | The system shall make every reported figure traceable to the run configuration that produced it. |
| FR-13 | The system shall keep secrets and credentials out of source control and out of API responses. |

## 5. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-1 | **Reproducibility** — a run is defined by its configuration and seed; the same inputs and configuration must yield the same outputs. |
| NFR-2 | **Determinism where claimed** — any stochastic step must have its seed recorded and exposed. |
| NFR-3 | **Traceability** — metrics are stored with the configuration, dataset fingerprint and code version that produced them. |
| NFR-4 | **Portability** — Python 3.12 on Windows, Linux or in Docker; no dependence on a specific machine's paths. |
| NFR-5 | **Maintainability** — typed, documented, lint-clean Python; modular separation of data, ML and API concerns. |
| NFR-6 | **Performance** — the pipeline must complete on a dataset of the size agreed for the project on a developer machine; no latency promise is made until measured. |
| NFR-7 | **Security** — no secrets in the repository; the API performs input validation and returns no stack traces or internal paths. |
| NFR-8 | **Privacy** — customer-level data is treated as personal data; only aggregated or pseudonymised outputs are exposed. |
| NFR-9 | **Testability** — core logic is unit-testable without network or database access. |
| NFR-10 | **Honest reporting** — unverified or unimplemented behaviour must be labelled as such in code, documentation and UI. |

## 6. Expected inputs and outputs

### Inputs

- A retail transaction dataset (one row per transaction or per line item) containing, at
  minimum, a customer identifier, a transaction or purchase date, and a monetary amount.
- Optional: product/category attributes, channel, store, returns indicators.
- Configuration: reference date or snapshot rule, RFM definitions, clustering candidates,
  evaluation criteria, stability experiment design, random seeds.

No dataset is bundled with this repository.

**Dataset decision (Phase 4):** the primary dataset is **UCI Online Retail (ID 352)** and the
backup is **UCI Online Retail II (ID 502)**. Full research, sources, licensing and
selection rationale are in [`DATASET_RESEARCH.md`](DATASET_RESEARCH.md). The decision was
resolved by downloading the official file and computing its statistics, not from memory.

Verified characteristics of the primary dataset (computed from the official file):

| Property | Value |
|---|---|
| Rows / columns | 541,909 line items / 8 (`InvoiceNo`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`, `UnitPrice`, `CustomerID`, `Country`) |
| Period | 2010-12-01 → 2011-12-09; UK-based giftware retailer; 91.43 % of rows United Kingdom |
| Missing `CustomerID` | 135,080 rows (24.93 %) |
| Cancellation invoices (`C…`) | 9,288 rows (all with negative quantity) |
| Zero / negative `UnitPrice` | 2,515 / 2 rows |
| Exact duplicate rows | 5,268 |
| Usable for customer-level RFM | 397,884 rows (73.42 %) → 4,338 customers, 18,532 invoices (before duplicate removal; the Phase 5 pipeline retains **392,692** rows after dropping 5,192 duplicate lines, and the same 4,338 customers / 18,532 invoices) |
| Licence | CC BY 4.0 (free download, no login) |

That 24.93 % of rows carry no customer identifier and 34.42 % of usable customers have a
single invoice are project constraints, not incidental details: they bound what any segment
claim can mean.

### Outputs

- A per-customer segment assignment table (pseudonymised customer key, RFM values,
  assigned segment).
- Segment profiles: size, share, mean/median RFM values, distinguishing characteristics.
- Cluster-quality metrics for the selected and rejected configurations.
- Stability results: agreement statistics across seeds and resamples, per-cluster overlap.
- A human-readable run record (configuration, dataset fingerprint, code version, timestamp).
- API responses and dashboard views derived from the above.

## 7. RFM definitions and calculation concepts

RFM summarises purchasing behaviour on three axes. Definitions below are the intended
starting point; each must be fixed explicitly in configuration because small wording
changes alter results.

| Dimension | Concept | Intended definition (to be fixed in config) |
|---|---|---|
| **Recency** | How recently the customer purchased | Number of days between the customer's most recent valid purchase and the analysis reference date. Lower is better. |
| **Frequency** | How often the customer purchased | Count of distinct purchase occasions (distinct order/transaction identifiers) within the analysis window, not raw line-item count. |
| **Monetary** | How much the customer spent | Total net monetary value of valid purchases within the analysis window, with returns and cancellations handled by an explicit, documented rule. |

Calculation concepts that must be decided and recorded before implementation:

- **Reference date ("snapshot").** Either a fixed date or the day after the last
  transaction in the dataset. This choice changes every Recency value and must be
  documented per run.
- **Analysis window.** Whether Frequency and Monetary cover all history or a bounded
  window (e.g. trailing 12 months), and how that interacts with Recency.
- **Unit of aggregation.** Customer-level, with a documented rule for duplicate customer
  identifiers, guest checkouts and merged accounts.
- **Invalid records.** Cancellations, returns, zero-value and negative-value transactions,
  and test/internal orders each need an explicit inclusion rule. Silent dropping is not
  acceptable; counts must be reported.
- **Outliers and skew.** Monetary and Frequency are typically heavy-tailed. Any
  transformation (log, rank, capping) must be chosen deliberately and recorded, because
  it changes cluster shape.
- **Scaling.** Distance-based clustering requires comparable feature scales; the scaling
  method is part of the model definition.
- **Optional RFM scoring.** Assigning per-dimension scores (e.g. quintile ranks) and
  concatenating them into an RFM cell is an accepted technique. Whether the project uses
  raw scaled values, scores, or both is an open decision to be justified, not assumed.

### RFM decisions taken in Phase 4

These follow from [`DATASET_RESEARCH.md`](DATASET_RESEARCH.md) and are binding for the
implementation; each is a decision, not a measurement.

| Decision | Value | Rationale / consequence |
|---|---|---|
| Reference date | **Fixed at 2011-12-10** | One day after the verified last transaction. A per-subsample data-derived date would move every Recency value between stability repetitions and corrupt the comparison. |
| Analysis window | Full available history of the valid subset | One year only; a trailing window is evaluated later as a sensitivity check, not as the default. |
| Missing `CustomerID` | Exclude and report the count | 135,080 rows (24.93 %) cannot support customer-keyed features. |
| Cancellations | Exclude; report the count | 9,288 `C…` rows, all carrying negative quantity. |
| Other negative quantities | Exclude; report the count | 1,336 adjustment/damage rows without a `C` prefix; never netted silently. |
| Zero / negative price | Exclude; report the count | 2,515 zero and 2 negative prices; avoids free-item inflation of Frequency. |
| Exact duplicates | Drop; report the count | 5,268 rows. |
| Duplicate `(InvoiceNo, StockCode)` | Retain by default; record the decision | 10,684 lines may be legitimate split lines; collapsing them alters quantity totals. |
| Transform | `log1p` on Monetary and Frequency, then z-score | Monetary max is ≈ 415 × its median: untransformed, a few wholesalers dominate distance. |
| Scaling | Fitted **inside each stability repetition** | Fitting on the full population pre-resampling leaks information into the stability estimate. |
| Feature form | Transformed raw RFM first; quintile scoring as a documented comparison | With median Frequency 2, quintile ranks are coarse; both forms are compared in evaluation. |

Known and accepted consequence: 4,338 usable customers, of whom 1,493 (34.42 %) have a
single invoice. Segment membership for those customers is expected to be seed- and
sample-sensitive. Stability must therefore be reported by customer activity band, not only as a
pooled figure.

## 8. Customer segmentation workflow

```
1. Acquire            → locate and load the transaction dataset
2. Validate           → schema, types, duplicates, missingness, invalid amounts/dates
3. Preprocess         → clean, handle returns/cancellations, aggregate to customer level
4. RFM engineering    → compute R, F, M per customer with fixed definitions
5. Transform          → outlier treatment, scaling, optional scoring
6. Cluster            → candidate algorithms × candidate cluster counts
7. Select             → choose configuration by documented evaluation criteria
8. Evaluate           → internal quality metrics + segment profiling
9. Verify stability   → seeds, bootstrap resamples, subsamples; quantify agreement
10. Interpret         → name and describe segments in business language
11. Serve             → persist results, expose via API, visualise in dashboard
```

Steps 1–10 form the analytical pipeline; step 11 is the delivery layer. Every step must
emit a record of what it did, so step 10's interpretation can be traced to step 6's
configuration.

## 9. Cluster evaluation and stability verification requirements

### Cluster evaluation

- **Internal validation:** at minimum silhouette and Davies–Bouldin (or Calinski–Harabasz),
  computed on the same feature space used for clustering, with the choice reported.
- **Configuration comparison:** results for all candidate algorithm/cluster-count
  combinations must be retained, not only the winner, so the selection is auditable.
- **Business interpretability:** a configuration that scores well but yields segments with
  no coherent business reading must be reported as such rather than discarded silently.
- **No single-metric selection.** The final choice must be justified against more than one
  criterion.

### Stability verification

Stability is the project's distinguishing requirement, so it must be measured, not
asserted:

| Dimension | Requirement |
|---|---|
| Seed stability | Re-run the selected configuration across multiple random seeds and quantify agreement of the resulting assignments. |
| Sample stability | Bootstrap or subsample the customer population repeatedly; measure how segment structure holds. |
| Resampling stability | Where preprocessing is stochastic or data-dependent (scaling, outlier capping), verify the pipeline, not only the clustering step. |
| Agreement measurement | Use label-invariant comparison (e.g. Adjusted Rand Index, Normalised Mutual Information) plus per-cluster overlap (e.g. Jaccard) so results are not confused by arbitrary label numbering. |
| Reporting | Report the distribution of agreement across repetitions (not only a mean), the number of repetitions, and the exact procedure used. |
| Thresholds | Acceptance thresholds are agreed before the experiment runs and recorded in the output. Values are never retro-fitted to whatever the run produced. |
| Negative results | If segments prove unstable, that finding must be reported and must block downstream claims of reliability. It is a valid project outcome. |

## 10. Scope and exclusions

### In scope

- Retail transaction data validation and preprocessing.
- RFM feature engineering.
- Machine-learning clustering and cluster evaluation.
- Cluster stability verification across seeds, samples and resampling.
- Business interpretation of segments.
- A read-only API and dashboard presenting the above.

### Out of scope

- **Demand forecasting.** Not the primary objective and not part of the core system.
  Sales prediction, inventory optimisation and supply planning are excluded.
- Real-time or streaming segmentation.
- Production authentication, authorisation and multi-tenancy.
- Payment processing, loyalty-point accounting or blockchain-based rewards.
- Personally identifying customer re-identification of any kind.

### Deferred, not mandatory

Federated learning, blockchain-based rewards and AI-assisted retention may be considered
later **only if technically justified by a stated problem**. They are not components of
the initial implementation, and no design decision may assume their presence.

## 11. Planned versus implemented

| Area | Status |
|---|---|
| Repository structure, `.gitignore`, README | **Implemented** (Phases 1–2) |
| Python 3.12 environment, `requirements.txt` | **Implemented** (Phase 2) |
| Project documentation (`docs/`) and agent briefs (`agents/`) | **Implemented** (Phase 3) |
| Dataset research and selection (`docs/DATASET_RESEARCH.md`) | **Implemented** (Phase 4) — decision recorded; no data ingested |
| Transaction data ingestion | **Implemented** (Phase 5) — `ml/download.py`, `ml/ingestion.py` |
| Data validation and preprocessing | **Implemented** (Phase 5) — `ml/quality.py`, counted exclusions |
| RFM feature engineering | **Implemented** (Phase 5) — `ml/rfm.py`, one row per customer |
| Clustering | **Implemented** (Phase 6) — `ml/features.py`, `ml/clustering.py`, `ml/model_selection.py` |
| Cluster evaluation | **Implemented** (Phase 6) — three indices, all 14 candidates retained |
| Stability verification | **Implemented and executed** (Phase 7) — `ml/agreement.py`, `ml/stability.py`, `ml/stability_report.py`; 280 repetitions, verdict `stable` |
| Segment interpretation | **Partially implemented** (Phase 6) — measured profiles and proposed labels; not validated with stakeholders |
| Frontend dashboard | **Implemented** (Phase 9, before Phase 8) — React/TypeScript app with seven pages, local fixtures derived from Phases 5–7, light/dark themes, responsive navigation; no API connected |
| Frontend data contract | **Implemented** — `DataProvider` interface, local provider, prepared API provider; 48 frontend tests |
| Backend API | **Planned** — not started |
| Tests | **Implemented (Phases 5–7, 9)** — 144 Python tests plus 48 frontend tests (Vitest), including agreement, sampling, scaler-refit, resume, fixture integrity and query tests |
| Database schema and migrations | **Planned** — not started |

Application source code exists in `ml/` (the analytical pipeline) and `frontend/` (the Phase 9
dashboard). There is still no backend or database code. The pipeline is runnable:
`python -m ml.download`, `python -m ml.pipeline`, `python -m ml.model_selection`,
`python -m ml.stability`. The frontend runs with `npm run dev` inside `frontend/`. Phase 5 results
are recorded in [`DATASET_RESEARCH.md`](DATASET_RESEARCH.md) §13, Phase 6 results in §14 of this
document, Phase 7 results in [`STABILITY_VERIFICATION.md`](STABILITY_VERIFICATION.md) and §15
below, and Phase 9 results in [`FRONTEND_GUIDE.md`](FRONTEND_GUIDE.md) and §16 below.

## 12. Success criteria

Criteria are stated as things that must be demonstrated, with thresholds set at the start
of the relevant phase rather than invented now.

| # | Criterion |
|---|---|
| SC-1 | The pipeline runs end to end on the chosen dataset from a clean environment using only `requirements.txt`. |
| SC-2 | RFM definitions and the reference-date rule are documented and applied consistently; record-level exclusions are counted and reported. |
| SC-3 | The selected clustering configuration is justified against more than one evaluation criterion, with rejected candidates retained. |
| SC-4 | Stability is quantified across seeds, bootstrap resamples and subsamples, with the procedure and repetition count reported. |
| SC-5 | The stability thresholds agreed before the experiment are met — or, if not met, the shortfall is reported and reliability claims are withdrawn. |
| SC-6 | Each segment carries a business-readable description traceable to measured RFM values. |
| SC-7 | API responses and dashboard figures are traceable to a stored run configuration. |
| SC-8 | Tests cover RFM computation, validation rules and stability statistics; `ruff` and `pytest` pass. |
| SC-9 | No secret, credential or customer-identifying value appears in the repository or in API output. |
| SC-10 | Documentation states accurately what is implemented at every point in time. |

## 13. Open decisions

Recorded so they are resolved deliberately rather than by accident:

Resolved in Phase 4 (see [`DATASET_RESEARCH.md`](DATASET_RESEARCH.md) §11):

1. ~~Source dataset and its licensing/provenance.~~ → UCI Online Retail (352), backup
   Online Retail II (502), both CC BY 4.0.
2. ~~Reference-date rule.~~ → fixed at 2011-12-10.
3. ~~Analysis window.~~ → full available history of the valid subset.
4. ~~Raw scaled features versus RFM scores.~~ → transformed raw RFM first, quintile scoring
   as a documented comparison.

Resolved in Phase 6 (see §14):

5. ~~Final algorithm and cluster-count selection criteria.~~ → k-means with `k=3`, chosen by
   a rule fixed before the run: ≥5 % minimum cluster share, then mean rank over silhouette,
   Davies–Bouldin and Calinski–Harabasz.

Resolved in Phase 7 (see §15 and [`STABILITY_VERIFICATION.md`](STABILITY_VERIFICATION.md) §9):

6. ~~Stability acceptance thresholds and repetition counts.~~ → 10 seed, 50 bootstrap, 50 + 50
   subsample, 30 per activity band (280 repetitions); thresholds: seed mean ARI ≥ 0.90,
   pooled mean ARI ≥ 0.75 (≥ 0.60 partially stable), worst p05 ARI ≥ 0.55, minimum mean
   per-cluster Jaccard ≥ 0.60, worst band mean ARI ≥ 0.60, zero failed repetitions.

Still open after Phase 7:

7. Database deployment model (local PostgreSQL versus containerised).
8. Whether customer-level results are persisted or recomputed per request.

Resolved in Phase 9 (see §16 and [`FRONTEND_GUIDE.md`](FRONTEND_GUIDE.md)):

9. ~~Implementation order of the serving layer.~~ → The project owner directed that the frontend
   be completed before the backend. Phase 9 therefore exists and Phase 8 remains pending; the
   phase numbers are retained to preserve the original plan's identifiers.
10. ~~Whether a plotting dependency is added for the dashboard's stability views.~~ → Charting uses
    Recharts in the frontend. No Python plotting dependency was added and `requirements.txt` is
    unchanged; the Phase 7 tables remain the recorded evidence.

Still open after Phase 9:

11. Exact Phase 8 response envelope, run-identifier field names and pagination metadata (the
    frontend currently types a flat contract; see FRONTEND_GUIDE.md §8.3).
12. Whether the frontend is deployed as a static bundle beside the API or served by it.

## 14. Phase 6 — Clustering & Model Selection Implementation Log

Everything in this section was **run and measured** on the Phase 5 output
(`data/processed/customer_rfm.csv`, 4,338 customers). Phase 6 stops before stability
verification, which is Phase 7 work.

### 14.1 Files created

| File | Responsibility |
|---|---|
| `ml/features.py` | Validation, `log1p` transform, z-score scaling, measured skewness |
| `ml/clustering.py` | K-Means and Ward agglomerative fitting, timing, inertia |
| `ml/evaluation.py` | Silhouette, Davies–Bouldin and Calinski–Harabasz on one shared space |
| `ml/cluster_profiles.py` | Cluster statistics from **original** RFM values, proposed labels |
| `ml/model_selection.py` | Experiment orchestration, documented selection rule, outputs |
| `tests/test_features.py`, `test_clustering.py`, `test_evaluation.py`, `test_cluster_profiles.py`, `test_model_selection.py` | 58 new tests |

`ml/config.py` gained the Phase 6 output paths and the artefact directory; no other module
was modified.

### 14.2 Feature preparation

Inputs: `recency_days`, `frequency`, `monetary` from the Phase 5 table. `CustomerID` is
carried for traceability and is **never** a feature (asserted in code and in tests).

Measured skewness on the real population, before and after transformation:

| Feature | Skewness before | Transform | Skewness after |
|---|---:|---|---:|
| Recency | 1.246 | identity | 1.246 |
| Frequency | 12.067 | `log1p` | 1.209 |
| Monetary | 19.339 | `log1p` | 0.397 |

The transforms were chosen on this evidence, not by convention: Frequency and Monetary are
extremely heavy-tailed (skewness 12.1 and 19.3), and `log1p` reduces them to 1.21 and 0.40.
Scaling is `StandardScaler` (z-score), fitted on the analysed customers and returned with
the matrix so Phase 7 can re-fit it inside each repetition. No customer was removed, and a
guard raises if preparation ever changes the row count.

### 14.3 Candidate algorithms and parameters

| Algorithm | Configuration | Why included |
|---|---|---|
| K-Means | `k=2…8`, `init="k-means++"`, `n_init=10`, `random_state=42` | Primary candidate; fast, deterministic given a seed; centroid interpretation |
| Agglomerative (Ward) | `k=2…8`, `linkage="ward"`, `metric="euclidean"` | Deterministic, no initialisation variance, different structural assumption |

Gaussian mixture was considered and skipped: with three features and 4,338 rows it adds
little over the two candidates, and its model selection would need separate justification.

### 14.4 Selection rule (fixed before the experiment ran)

1. A candidate whose smallest cluster has less than **5 %** of customers is ineligible — a
   handful of customers is not an actionable segment.
2. Among eligible candidates, each metric is ranked (silhouette high, Davies–Bouldin low,
   Calinski–Harabasz high) and the **mean rank** is used. No single metric decides.
3. Tie-break: higher silhouette, fewer clusters, then the primary algorithm (k-means) when
   measured quality is identical.

### 14.5 Measured experiment results (all 14 candidates retained)

| Algorithm | k | Silhouette | Davies–Bouldin | Calinski–Harabasz | Inertia | Runtime (s) | Cluster sizes | Eligible |
|---|---:|---:|---:|---:|---:|---:|---|---|
| kmeans | 2 | 0.4063 | 0.9153 | 3,872.96 | 6,874.05 | 0.053 | 2,518 / 1,820 | yes |
| **kmeans** | **3** | **0.4157** | **0.8249** | **4,393.73** | **4,299.20** | **0.027** | **2,038 / 980 / 1,320** | **yes** |
| kmeans | 4 | 0.3794 | 0.8599 | 4,352.85 | 3,242.94 | 0.044 | 1,377 / 573 / 938 / 1,450 | yes |
| kmeans | 5 | 0.3435 | 0.9410 | 4,023.25 | 2,760.68 | 0.041 | 1,201 / 899 / 324 / 957 / 957 | yes |
| kmeans | 6 | 0.3316 | 0.9692 | 3,837.97 | 2,396.80 | 0.046 | 946 / 324 / 1,100 / 577 / 530 / 861 | yes |
| kmeans | 7 | 0.3008 | 1.0185 | 3,613.01 | 2,167.09 | 0.048 | 205 / 886 / 564 / 960 / 517 / 652 / 554 | no (4.7 %) |
| kmeans | 8 | 0.2995 | 1.0003 | 3,485.17 | 1,961.65 | 0.061 | 403 / 359 / 576 / 653 / 824 / 462 / 173 / 888 | no (4.0 %) |
| agglomerative | 2 | 0.3826 | 0.9564 | 3,554.87 | — | 0.401 | 2,515 / 1,823 | yes |
| agglomerative | 3 | 0.3649 | 0.8556 | 3,720.36 | — | 0.239 | 1,823 / 1,107 / 1,408 | yes |
| agglomerative | 4 | 0.3361 | 0.9210 | 3,812.57 | — | 0.234 | 1,107 / 552 / 1,408 / 1,271 | yes |
| agglomerative | 5 | 0.2901 | 1.0221 | 3,258.77 | — | 0.245 | 552 / 1,271 / 1,408 / 829 / 278 | yes |
| agglomerative | 6 | 0.2756 | 0.9983 | 2,964.52 | — | 0.239 | 1,408 / 1,271 / 457 / 829 / 278 / 95 | no (2.2 %) |
| agglomerative | 7 | 0.2236 | 1.0843 | 2,831.19 | — | 0.235 | 1,271 / 829 / 457 / 663 / 278 / 95 / 745 | no (2.2 %) |
| agglomerative | 8 | 0.2310 | 1.1470 | 2,765.33 | — | 0.231 | 829 / 663 / 457 / 554 / 278 / 95 / 745 / 717 | no (2.2 %) |

Nine of the fourteen candidates are eligible. K-Means with `k=3` ranks **first on all three
metrics** among them, so the selection is not a close call produced by the ranking rule.

### 14.6 Selected model

**K-Means, `k=3`, `random_state=42`, `n_init=10`** — silhouette 0.4157, Davies–Bouldin
0.8249, Calinski–Harabasz 4,393.73, inertia 4,299.20, fit in 0.027 s.

Justification beyond the metrics:

- Every cluster holds 22.6–47.0 % of customers, so all three are large enough to act on.
- Both metrics that penalise poor separation (Davies–Bouldin) and reward it (silhouette,
  Calinski–Harabasz) agree; no metric contradicts another.
- The three groups are readable in business terms (below), which a `k=4` split into
  1,377/573/938/1,450 does not improve enough to justify the extra segment.
- Agglomerative's best result (`k=3`) is measurably worse on all three indices, so the
  alternative is genuinely rejected, not merely outranked.

Not claimed: silhouette 0.42 is *moderate*, not strong. The segments separate, but there is
overlap between them, and 34.42 % single-invoice customers sit near the noise floor. Phase 7
must test whether these boundaries survive resampling; if they do not, that is the finding.

### 14.7 Cluster profiles (original RFM values) and interpretation

| Cluster | Customers | Share | Recency mean / median | Frequency mean / median | Monetary mean / median | Share of spend | Proposed label |
|---|---:|---:|---|---|---|---:|---|
| 2 | 1,320 | 30.43 % | 29.6 / 17 days | 9.84 / 7 | £5,492.04 / £2,570.49 | **81.57 %** | recent frequent high-value |
| 0 | 2,038 | 46.98 % | 54.3 / 45 days | 2.05 / 2 | £612.67 / £508.80 | 14.05 % | moderately recent moderate frequency mid-value |
| 1 | 980 | 22.59 % | 254.7 / 252 days | 1.39 / 1 | £397.03 / £290.45 | 4.38 % | lapsed infrequent low-value |

Reading the measured numbers, not the labels:

- **Cluster 2** buys about ten times as often as cluster 1, has spent 18 times as much per
  customer, and purchased within the last month on average. It is 30 % of customers and
  82 % of revenue — a concentration that dominates any business recommendation and is the
  clearest finding of Phase 6.
- **Cluster 0** is the large occasional-buyer middle: roughly two invoices, last purchase
  about eight weeks before the snapshot, moderate spend. It is the group most likely to be
  moved by retention activity, and the one whose boundary is most exposed to single-invoice
  noise.
- **Cluster 1** has a median of exactly one invoice and a last purchase eight months before
  the snapshot. It is dormant by measurement, not by assumption, and it holds only 4.4 % of
  spend.

The proposed labels are **relative descriptors** computed by ranking clusters on each
dimension within this run; they are not absolute thresholds and have not been validated with
stakeholders. Cluster numbers are arbitrary identifiers, not rankings.

### 14.8 Outputs

| File | Contents |
|---|---|
| `data/processed/clustered_customers.csv` | 4,338 rows: original RFM + `cluster` + `segment` |
| `data/processed/cluster_profiles.csv` | 3 rows × 19 profile columns |
| `data/processed/clustering_experiments.csv` | All 14 candidates with metrics, ranks, eligibility |
| `data/processed/selected_model.json` | Algorithm, parameters, preprocessing, seed, metrics, selection rule |
| `ml/models/selected_model.joblib` | Fitted model **and** fitted scaler (git-ignored) |

All five are confirmed git-ignored; the model binary is covered by the existing
`ml/models/` and `*.joblib` rules, so no `.gitignore` change was needed.

### 14.9 Tests and verification actually run

| Check | Result |
|---|---|
| `pytest` (Phases 5–6) | **106 passed**, 0 failed, 35.9 s |
| `ruff check ml tests` / `ruff format --check` | Clean |
| Two consecutive Phase 6 runs | `clustered_customers.csv` and `cluster_profiles.csv` byte-identical |
| Every customer assigned | 4,338 rows, 4,338 unique `CustomerID`, no null cluster |
| Profiles vs assignments | Cluster sizes and means recomputed from `clustered_customers.csv` and matched in tests |
| Artefact loadable | `joblib` load returns a fitted model and scaler; matrix transforms to (4338, 3) |
| Feature isolation | `CustomerID` absent from `feature_names`; asserted by test |

### 14.10 Problems encountered and resolved

1. **Two clusters received identical labels.** The first labelling rule compared each
   cluster to the dataset median, so two clusters fell on the same side of every threshold
   and both read "lapsed infrequent low-value". Fixed by ranking clusters against *each
   other* on each dimension, which yields distinct labels whose ordering the profile table
   can verify.
2. **An ambiguous tie-break.** On perfectly separated synthetic data both algorithms
   produce the same partition, so all metrics tie; sorting by algorithm name picked the
   alternative. The tie-break now states the primary-algorithm preference explicitly rather
   than letting alphabetical order decide.
3. **Agglomerative has no `predict`.** The artefact test assumed a `predict` method; it now
   checks `labels_` and the scaler transform, which holds for both algorithms.

### 14.11 Remaining limitations and readiness for Phase 7

- No stability measurement exists yet. The moderate silhouette means the segment boundaries
  are real but not sharp, and single-invoice customers are expected to move between
  repetitions.
- Segment labels are descriptive heuristics, not validated business categories.
- The scaler is fitted once on the full population here. Phase 7 must re-fit it **inside**
  each repetition, or the stability estimate will be optimistic.
- Only one dataset and one reference date were used; no temporal or cross-dataset validation.
- Phase 7 can start from `ml/models/selected_model.joblib` and the recorded configuration
  (k=3, k-means, seed 42, `log1p` on F and M, z-score), which is exactly the specification a
  stability experiment needs.

## 15. Phase 7 — Stability Verification Implementation Log

Everything in this section was **run and measured**. The full method, all tables and the
interpretation are in [`STABILITY_VERIFICATION.md`](STABILITY_VERIFICATION.md); this section
records what was built, what was measured, and what changed.

### 15.1 Files created and modified

| File | Change |
|---|---|
| `ml/agreement.py` | New. ARI, NMI, Hungarian cluster matching, per-cluster Jaccard, input validation. |
| `ml/stability.py` | New. Protocol, thresholds, activity bands, sampling, per-repetition refit and scoring, incremental writer with resume/fingerprint guard, orchestrator, CLI. |
| `ml/stability_report.py` | New. Experiment and cluster aggregation, pre-registered verdict logic, CSV/JSON writing. |
| `ml/features.py` | Extended with `transform_features()` (validate + `log1p`, no scaling); `prepare_features()` now delegates to it. Phase 6 behaviour unchanged. |
| `ml/config.py` | Added paths for the five Phase 7 outputs. |
| `ml/__init__.py` | Docstring updated. |
| `tests/test_agreement.py` | New. 12 tests. |
| `tests/test_stability.py` | New. 25 tests, including one reduced-protocol end-to-end test on real data. |
| `tests/test_features.py` | One test added asserting the transform is unscaled. |

No Phase 5 or Phase 6 module changed behaviour, and no Phase 5/6 output file was rewritten.

### 15.2 Protocol executed

280 repetitions in total: 10 random seeds (42–51), 50 bootstrap resamples (seeds 1042–1091),
50 subsamples at 80 % (2842–2891) and 50 at 50 % (2542–2591), and 30 repetitions for each of
four pre-defined activity bands (4042–4071, 5042–5071, 6042–6071, 7042–7071). Transform and
`StandardScaler` were refitted inside every repetition; the Phase 6 scaler was never reused.
Wall-clock runtime for the full command was 9.33 s (8.32 s of recorded per-repetition fit and
comparison time).

### 15.3 Measured results

| Experiment | Reps | Mean ARI | Min ARI | p05 ARI | Mean NMI | Mean Jaccard |
|---|---|---|---|---|---|---|
| Random seed | 10 | 0.9986 | 0.9962 | 0.9966 | 0.9968 | 0.9991 |
| Bootstrap | 50 | 0.9750 | 0.9493 | 0.9517 | 0.9590 | 0.9844 |
| Subsample 80 % | 50 | 0.9872 | 0.9638 | 0.9734 | 0.9778 | 0.9922 |
| Subsample 50 % | 50 | 0.9738 | 0.9454 | 0.9560 | 0.9580 | 0.9839 |
| Band: single invoice | 30 | 0.9857 | 0.9655 | 0.9746 | 0.9708 | 0.9841 |
| Band: occasional 2–4 | 30 | 0.9466 | 0.8935 | 0.9000 | 0.9129 | 0.9576 |
| Band: regular 5–14 | 30 | 0.9330 | 0.7773 | 0.8188 | 0.8695 | 0.8913 |
| Band: frequent ≥ 15 | 30 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |

All 280 repetitions succeeded (0 failed, 0 degraded). The verdict under the pre-registered
rule is **`stable`**: pooled mean ARI 0.9787 (≥ 0.75), worst p05 0.9517 (≥ 0.55), minimum mean
per-cluster Jaccard 0.9827 (≥ 0.60), worst band mean ARI 0.9330 (≥ 0.60), zero failures.

Weakest area: the 5–14 invoice band (mean ARI 0.933, min 0.777), where reference clusters 0
and 1 have only 31 and 10 members — the lowest per-cluster Jaccards in the study (0.85, 0.83).
The frequent band contains cluster 2 only, so its 1.000 agreement is degenerate, not evidence
of a stable boundary. These qualifications are stated in STABILITY_VERIFICATION.md §11 and are
not hidden by the pooled verdict.

### 15.4 Outputs

`data/processed/`: `stability_experiments.csv` (280 rows), `stability_cluster_details.csv`
(840 rows), `stability_summary.csv` (8 types), `cluster_stability.csv` (24 rows),
`stability_report.json` (protocol fingerprint, thresholds, assessment, runtimes). All are
covered by the existing `data/processed/*` ignore rule. No plots: `matplotlib` is not a
project dependency and was not added.

### 15.5 Tests and verification actually run

`pytest -q` → **144 passed, 0 failed, 0 skipped** (106 Phase 5/6 tests plus 38 Phase 7 tests).
`ruff check ml tests` clean; `ruff format --check` clean. Output row counts and seeds were
verified from the generated files; `customer_rfm.csv`, `clustered_customers.csv`,
`cluster_profiles.csv`, `clustering_experiments.csv` and `selected_model.json` retain their
pre-Phase-7 timestamps and row counts.

### 15.6 Problems encountered and resolved

1. **Band experiment initially fitted inside each band**, comparing a band-local model with
   global reference labels and producing misleadingly low ARI. Redesigned to bootstrap the
   full population and score within the band before any result was recorded.
2. **`degraded` status was derived from the evaluated subset**, so a band lacking a segment was
   flagged as a degraded fit. Now derived from the fitted model's cluster count.
3. **Two outputs shared one filename**, so the aggregated cluster summary overwrote 840 detail
   rows. Split into `stability_cluster_details.csv` and `cluster_stability.csv`, then re-ran
   the whole experiment deterministically.
4. **Missing clusters were implicit.** Reference clusters absent from an evaluated band are now
   written explicitly with `jaccard = NULL` and counted, rather than silently omitted.

### 15.7 Remaining limitations and readiness for Phase 8

- Stability is verified for this dataset, this `k` and this preprocessing only. One dataset,
  one retailer, one year.
- Thresholds are defensible conventions, not derived from a power analysis.
- No plotting dependency; stability is presented as tables.
- Segment labels remain descriptive heuristics, not stakeholder-validated categories.
- Phase 7 is complete. Phase 8 (backend/API) is ready to start from the Phase 7 outputs, but
  has not been started.

## 16. Phase 9 — Frontend Implementation Log (before Phase 8)

### 16.1 Intentionally reordered phases

The project owner directed that the complete frontend be built **before** the backend, so that
Phase 8 becomes an integration exercise rather than a design exercise. The phase identifiers were
not renumbered:

| Phase | Status after this change |
|---|---|
| Phase 7 — Stability verification | Completed and executed (280 repetitions) |
| Phase 9 — Frontend | Implemented, tested and buildable in local demo mode (this log) |
| Phase 8 — Backend and API | Not started |
| Final integration and testing | Pending Phase 8 |

No backend code, database schema, migration or HTTP endpoint was created during Phase 9.

### 16.2 Files created and modified

Created under `frontend/`:

- Tooling: `package.json`, `package-lock.json`, `vite.config.ts`, `tsconfig.json`,
  `eslint.config.js`, `index.html`, `public/favicon.svg`.
- Data layer: `src/data/types.ts`, `provider.ts`, `localProvider.ts`, `apiProvider.ts`, seven
  generated JSON fixtures.
- Shell and UI: `src/main.tsx`, `src/App.tsx`, `src/styles/index.css`, layout components
  (`AppShell`, `Sidebar`, `Topbar`, `Brand`, `navigation`), shared UI components (Card, Badge, KpiCard,
  PageHeader, InfoTip, Drawer, Pagination, SegmentedControl, Stat, AsyncStates, Icon).
- Charts: ChartFrame, ClusterDistribution, RevenueByCluster, RfmComparison, StabilityGroups,
  BandAgreement, ClusterJaccard, RangeBar, chartTheme.
- Domain components: segment cards; customer filters, table and drawer; stability verdict, checks,
  experiment table, cluster table, band composition, glossary, protocol and caveats; insight card.
- Pages: Overview, Segments, SegmentDetail, Customers, Stability, Insights, Methodology, About,
  NotFound.
- Utilities and hooks: `format.ts`, `customers.ts`, `stability.ts`, `clusters.ts`, `theme.tsx`,
  `useAsync.ts`.
- Tests: five files, 48 cases.
- Build tooling: `scripts/generate-fixtures.mjs`.

Modified outside `frontend/` (documentation only): `README.md`, `docs/PROJECT_SPEC.md`,
`docs/ARCHITECTURE.md`, `docs/DEVELOPMENT_RULES.md`, `docs/STABILITY_VERIFICATION.md`, and the new
`docs/FRONTEND_GUIDE.md` with screenshots under `docs/assets/frontend/`. No file under `ml/`,
`backend/`, `tests/`, `agents/` or `requirements.txt` was modified. Nothing was staged or committed.

### 16.3 Framework and dependencies

React 19 + TypeScript 6 + Vite 8, with Tailwind CSS 4, React Router 7 and Recharts 3, as already
specified in ARCHITECTURE §3.11. Development dependencies: ESLint, typescript-eslint,
eslint-plugin-react-hooks and Vitest. No icon, UI, state, date or testing-library package was
added. All dependencies live in `frontend/package.json`; the Python environment and
`requirements.txt` are untouched.

### 16.4 Pages and presentation

Seven routes plus a segment-detail route and a not-found page: Overview, Customer Segments,
Customer Explorer, Stability Analysis, Business Insights, Methodology and About Project. The shell
provides a collapsible desktop sidebar, a modal mobile drawer, breadcrumbs, dataset and freshness
indicators, a persisted light/dark theme, a skip link and a footer that states “No backend
connected”.

All displayed metrics come from the Phase 5–7 outputs. Segment labels remain explicitly described
as Phase 6 heuristics. The stability page reproduces the recorded verdict and thresholds, explains
ARI, NMI and Jaccard, shows per-cluster and per-band results, and lists the cases where band-level
agreement is thin or degenerate. Business insights separate measured statements from interpretations
and untested actions.

### 16.5 Data layer and fixtures

A single typed `DataProvider` interface is implemented twice:

- `localProvider` serves JSON generated from `data/processed/` by
  `scripts/generate-fixtures.mjs`;
- `apiProvider` implements the expected Phase 8 REST contract and is selected only with
  `VITE_DATA_SOURCE=api`.

Components never parse CSV. The 4,338-row customer payload and the stability payload are imported
dynamically, keeping them out of the initial bundle. Integrity checks fail loudly if segment sizes,
customer counts or stability row counts disagree with the metadata. Fixtures preserve source
provenance (file, rows, SHA-256) and contain no transformed model features, internal model objects
or machine paths.

### 16.6 Functional verification

The application was driven in headless Chrome through the DevTools protocol against the running
development server. Verified: all routes, sidebar collapse, mobile drawer, theme switch and
persistence, search (1 result for `12346`), clear filters, cluster filter (1,320 for cluster 2),
URL deep link `?cluster=2`, sorting (descending by Monetary; highest value first), column sort
indicators, pagination to page 2, customer detail drawer, Escape-to-close, stability group selector,
insight category filter and the no-match empty state. No console errors or failed resources remain.

### 16.7 Checks actually run

| Check | Command | Result |
|---|---|---|
| Type check | `npm run typecheck` | Passed |
| Lint | `npm run lint` | Passed, 0 errors and 0 warnings |
| Frontend tests | `npm test` | 48 passed in 5 files |
| Production build | `npm run build` | Passed; one chunk-size warning for the lazy customer data payload |
| Dev server | `npm run dev` | HTTP 200 at `http://localhost:5173` |
| Browser verification | Headless Chrome 158 + CDP | Pages, themes, responsive menu and interactions verified |

Python tests were not rerun because no Python file changed; the Phase 7 record of 144 passing
Python tests remains the latest Python verification.

### 16.8 Defects found during verification and fixed

1. The distribution table allowed the long segment label to wrap vertically when eleven columns did
   not fit; it now has a fixed minimum width and horizontal scrolling.
2. The top bar duplicated the page title in both breadcrumb and a second line; the current page is
   now the bold final crumb.
3. Selecting Monetary in the sort dropdown left the direction ascending, unlike the table header;
   the dropdown now applies descending for Monetary/Frequency and ascending for Recency.
4. The customer drawer rendered “1 invoices”; singular/plural formatting was added.
5. A missing favicon produced a 404 in the console; a vector favicon was added.
6. Evidence file names in insight cards broke mid-word; the label and source are now separate lines.
7. The mobile drawer brand tagline truncated; the tagline is hidden in the narrow drawer.

### 16.9 Measured values reproduced by the frontend

4,338 customers; £8,887,208.89 total revenue (£2,048.69 mean, £668.57 median, rounded to whole pounds
in KPIs); segment sizes 2,038 / 980 / 1,320 with revenue shares 14.1 % / 4.4 % / 81.6 %; Phase 7
verdict `stable`; pooled mean ARI 0.9787; worst p05 0.9517; minimum mean cluster Jaccard 0.9827;
worst band mean ARI 0.9330; 280/280 repetitions, 0 failed. The fixture-integrity tests reconcile
customer count, revenue, shares and band composition against the customer records.

### 16.10 Remaining limitations

- No backend, database, authentication or live data.
- Fixtures are a snapshot and must be regenerated after a pipeline rerun.
- Client-side pagination over the full 4,338-row payload; the lazy chunk is 916 kB minified
  (≈87 kB gzip) and triggers Vite’s chunk-size warning.
- No jsdom/Testing Library suite; rendering is covered by three server-render tests and browser
  interaction checks.
- No chart export, no internationalisation, GBP/en-GB only.
- Stability remains reproducibility evidence, not evidence of business value or predictive accuracy.

### 16.11 Readiness for Phase 8

The frontend is ready for integration: the provider interface, typed responses, loading/error/empty
states and the API implementation already exist. Phase 8 must supply the nine read-only endpoints
listed in FRONTEND_GUIDE §8.3, identify the run and dataset fingerprint in `meta`, and then switch
`VITE_DATA_SOURCE=api`. No page redesign is expected.

**Stop point:** Phase 9 ends here. Phase 8 has not been started.
