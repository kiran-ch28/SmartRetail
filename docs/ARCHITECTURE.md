# ARCHITECTURE

**Project:** Stability-Verified Customer Segmentation for Retail Using Machine Learning

**Document status:** Architecture as implemented through Phase 7 and the Phase 9 frontend; the
backend and persistence layers remain planned. The
[implementation status](#9-implementation-status) section is the authoritative record of
what actually exists, and it must be updated whenever code is added.

---

## 1. Architectural intent

The system is a batch analytics pipeline with a thin read-mostly serving layer. Its
defining property is not the dashboard — it is that every segment presented to a user
carries the evidence of how stable it is. The architecture therefore treats *run
provenance* as a first-class output, not a debugging afterthought.

Two consequences shape every layer:

1. **Nothing is served that was not produced by a recorded run.** API responses reference a
   stored run identifier and configuration.
2. **Stability is computed by the pipeline, not by the UI.** The dashboard displays numbers
   that exist in the database; it does not recompute or infer them.

## 2. Pipeline overview

```
 Data source
     │
     ▼
┌──────────────────┐
│ Data validation  │  schema, types, duplicates, invalid records, quality report
└────────┬─────────┘
         ▼
┌──────────────────┐
│  Preprocessing   │  cleaning, returns handling, customer-level aggregation
└────────┬─────────┘
         ▼
┌──────────────────┐
│ RFM engineering  │  Recency, Frequency, Monetary per customer (fixed definitions)
└────────┬─────────┘
         ▼
┌──────────────────┐
│   Clustering     │  candidate algorithms × candidate k, scaled feature space
└────────┬─────────┘
         ▼
┌──────────────────┐
│   Evaluation     │  internal metrics, candidate comparison, profiling
└────────┬─────────┘
         ▼
┌──────────────────┐
│    Stability     │  seeds, bootstrap resamples, subsamples → agreement statistics
└────────┬─────────┘
         ▼
┌──────────────────┐
│  Interpretation  │  segment naming, business descriptions, caveats
└────────┬─────────┘
         ▼
   Persistence (PostgreSQL)
         │
         ├──────────────► Backend API (FastAPI) ──────► Frontend dashboard (React)
         └──────────────► Run artefacts / reports
```

Data flows one way. The dashboard never writes analytical results back into the pipeline.

## 3. Layer responsibilities

### 3.1 Data source

**Selected in Phase 4:** UCI Online Retail (ID 352) as primary, UCI Online Retail II (ID 502)
as backup. See [`DATASET_RESEARCH.md`](DATASET_RESEARCH.md). Owned by the Data Engineering
Agent.

Ingestion implications of that choice:

- The source is a **binary spreadsheet or CSV download**, not a database, so the pipeline needs
  a file loader and an extraction step that is idempotent.
- The official file is written to **`data/raw/`**, which `.gitignore` already excludes
  (`data/raw/*`, `!data/raw/.gitkeep`). No ignore-rule change is required, and the raw file is
  never committed.
- `data/cache/` is **not** currently ignored and must not be used for the download.
- Online Retail II ships only as a 43.5 MB `.xlsx`, which needs an Excel reader dependency
  (`openpyxl`) that is not installed. The backup therefore carries a known, unplanned cost.
- The dataset's structure is **line-item level**: one order spans several rows, so ingestion
  must not treat a row as an order.
- The file carries no checksum from the publisher; the loader must compute and record one, plus
  row counts, so a run's input is identifiable later.
- CC BY 4.0 requires attribution in the README and in derived outputs.
- A quarter of rows lack a customer identifier, so ingestion must produce a **counted
  exclusion report** rather than a silently filtered dataset.

**Responsibility:** provide the raw input unchanged, with provenance recorded (origin,
extraction time, row count, checksum) and the source file unmodified.

**Implemented (Phase 5):** `ml/download.py` acquires the official CSV into the git-ignored
`data/raw/data.csv` and writes `download_manifest.json` with the SHA-256, byte size and
retrieval timestamp. A valid local file is reused, so repeated runs need no network.

### 3.2 Data validation

Checks the data before anything is computed from it: required columns present, types
coercible, dates parseable, amounts numeric, duplicate transaction keys, missing customer
identifiers, negative or zero amounts, future-dated records.

**Responsibility:** produce a machine-readable quality report and a pass/flag decision per
rule. Never silently mutate data — validation reports, preprocessing applies fixes, and the
difference between the two is visible.

### 3.3 Preprocessing

Applies the decisions validation surfaced: exclude or adjust returns and cancellations per
documented rule, deduplicate, resolve customer identity, aggregate line items to purchase
occasions, and aggregate to one row per customer.

**Responsibility:** produce a clean customer-level base table plus a record of exactly which
rows were dropped and why.

### 3.4 RFM feature engineering

Computes Recency, Frequency and Monetary per customer against the configured reference
date and analysis window. Handles outlier treatment and scaling decisions, recording each
choice.

**Responsibility:** emit a feature table that is deterministic given its inputs and
configuration. This layer is the boundary at which customer-level raw data becomes
analytical features, and the only place where RFM definitions are implemented.

### 3.5 Clustering

Fits candidate algorithms (at minimum two, e.g. k-means and a hierarchical or density-based
alternative) across a candidate range of cluster counts on the prepared feature space.

**Responsibility:** fit models reproducibly — every stochastic step takes a seed from
configuration and records it. Produces candidate label sets; selects nothing.

### 3.6 Evaluation

Scores every candidate configuration with more than one internal metric, profiles the
resulting clusters, and determines the selected configuration.

**Responsibility:** retain results for rejected candidates as well as the winner, so
selection can be audited. Selection logic lives in code, driven by configuration — not in a
notebook cell or a human's judgement recorded nowhere.

### 3.7 Stability verification

Re-runs the selected pipeline (preprocessing through assignment) across multiple random
seeds, bootstrap resamples and subsamples, then measures agreement against a baseline run
using label-invariant comparison (ARI, NMI) and per-cluster overlap (Jaccard).

**Responsibility:** produce a distribution of agreement, not a single number; record the
procedure and repetition count; and treat an unstable result as a valid, reportable
outcome that blocks reliability claims downstream.

**Implemented (Phase 7):** `ml/agreement.py` (ARI, NMI, Hungarian matching, Jaccard),
`ml/stability.py` (protocol, sampling, per-repetition refit, incremental writer), and
`ml/stability_report.py` (aggregation and the pre-registered verdict). Every repetition
refits transform and scaler on its own sample; the Phase 6 scaler is never reused.

### 3.8 Interpretation

Converts measured segment characteristics into business language: segment names,
descriptions of behaviour, and the caveats implied by the stability evidence.

**Responsibility:** every claim must map to a measured value. Interpretive text is stored
as data (per segment, per run) so it can be reviewed and revised without touching code.

### 3.9 Persistence

PostgreSQL via SQLAlchemy, schema evolved with Alembic migrations.

**Responsibility:** store runs, configurations, segment assignments, metrics, stability
results and interpretation text. Analytical tables are written by the pipeline; API tables
are read by the backend. No ORM model is created before its migration.

### 3.10 Backend API

FastAPI service exposing read-only endpoints for segments, segment profiles, run metadata
and stability results, with Pydantic schemas validating both responses and any query
parameters.

**Responsibility:** serve what the database contains, with no recomputation. Validate
input, return typed responses, never leak stack traces, connection strings or
customer-identifying values.

### 3.11 Frontend dashboard

React 19 + TypeScript + Tailwind CSS 4, with React Router 7 and Recharts 3, built with Vite 8.

**Responsibility:** display segment distribution, RFM profiles, quality metrics and
stability evidence; state clearly which run the data belongs to; and distinguish measured
values from interpretation. It performs no analytics.

**Implemented (Phase 9, before Phase 8):** `frontend/` contains the complete dashboard shell,
seven analytical/project pages, a customer table with search/filter/sort/pagination and a detail
drawer, and a stability page that reproduces the Phase 7 verdict, thresholds, per-cluster Jaccard
and band composition. Data access is behind a typed `DataProvider`:

- `localProvider` serves JSON generated from `data/processed/` by
  `frontend/scripts/generate-fixtures.mjs` (local demo mode, the current default);
- `apiProvider` implements the intended Phase 8 REST contract but is not selected until a backend
exists.

Components never read CSV and never compute clustering, metrics or stability statistics. The two
large payloads (customer records and stability results) are dynamically imported. The UI labels
heuristic segment names as descriptive, shows thresholds as pre-registered project criteria, and
marks suggested business actions as untested. See [`FRONTEND_GUIDE.md`](FRONTEND_GUIDE.md).

## 4. How the components communicate

| From → To | Mechanism | Contract |
|---|---|---|
| Data source → validation | In-process read (file/DataFrame) | Raw table; provenance metadata |
| Validation → preprocessing | In-process function call | Quality report + raw table |
| Preprocessing → RFM | In-process function call | Customer-level base table + exclusion log |
| RFM → clustering | In-process DataFrame | Feature matrix + feature metadata |
| Clustering → evaluation | In-process objects | Candidate labels + fitted parameters |
| Evaluation → stability | Configuration object | Selected configuration + baseline labels |
| Stability → persistence | SQLAlchemy (pipeline write path) | Run, metrics, stability rows |
| Persistence → backend | SQLAlchemy session (read path) | ORM models mirroring migrations |
| Backend → frontend | HTTP/JSON over REST (planned) | Pydantic response schemas mapped to `frontend/src/data/types.ts` |
| Local fixtures → frontend | Dynamic JSON import / static JSON (Phase 9) | Generated by `frontend/scripts/generate-fixtures.mjs` |
| Frontend → data provider | Typed method calls | `DataProvider` interface; no component imports fixtures or HTTP |
| Backend → ML code | **Import of the ML package**, not a network call | Pure functions with typed inputs |

Deliberate choices:

- **The ML pipeline is a Python library, imported by the pipeline runner, not by the API.**
  The API never trains or clusters. This keeps request latency independent of model cost and
  prevents the service from becoming a compute endpoint.
- **No shared mutable state between pipeline and API** other than the database. The database
  is the contract.
- **The frontend depends only on the data contract.** It is buildable and testable against
  generated fixtures before a live backend exists; `VITE_DATA_SOURCE=api` switches the same
  interface to HTTP when Phase 8 is available.
- **Configuration is data, not code.** Run parameters live in a config object serialised
  into the run record, so a result can be reproduced from the database alone.

## 5. Proposed directory mapping

| Path | Planned contents |
|---|---|
| `ml/` | Ingestion, cleaning, RFM engineering, clustering, evaluation, stability, interpretation. Current modules: `config`, `download`, `ingestion`, `quality`, `rfm`, `pipeline`, `features`, `clustering`, `evaluation`, `cluster_profiles`, `model_selection`, `agreement`, `stability`, `stability_report`. Fitted model artefacts go to the git-ignored `ml/models/`; stability outputs go to the git-ignored `data/processed/`. |
| `backend/` | FastAPI application, Pydantic schemas, SQLAlchemy models, Alembic migrations, API tests. |
| `frontend/` | React application: `src/pages`, `src/components` (layout, ui, charts, segments, customers, stability, insights), `src/data` (types, provider selection, local/API providers, generated fixtures), `src/lib` (formatting, query helpers, theme), `src/hooks`, `scripts/generate-fixtures.mjs`, tooling configs. |
| `data/` | Schemas, fixtures and small versioned samples. The official raw download lives in the git-ignored `data/raw/`; bulk data stays out of Git. |
| `tests/` | Cross-cutting and end-to-end tests. |
| `docs/` | This document, the spec, and development rules. |
| `agents/` | Specialist agent briefs and coordination protocol. |

Module boundaries follow the layer list in §3: one responsibility per module, and no layer
imports from a layer further downstream than itself (in particular, `ml/` must never import
from `backend/`).

## 6. Data model (planned, not created)

Conceptual entities only — no tables exist. Names are indicative.

| Entity | Purpose |
|---|---|
| `run` | One execution: id, config, dataset fingerprint, code version, timestamps, status. |
| `customer_features` | Per-run RFM values per pseudonymised customer key. |
| `segment_assignment` | Per-run customer → segment label mapping. |
| `segment_profile` | Per-run, per-segment size, share and RFM summary statistics. |
| `cluster_metric` | Per-run, per-candidate-configuration evaluation metrics. |
| `stability_result` | Per-run stability statistics, procedure and repetition count. |
| `segment_interpretation` | Human-readable segment name and description, per run. |

`run` is the spine: every other entity references it, which is what makes
"every figure is traceable to a run" enforceable rather than aspirational.

## 7. Cross-cutting concerns

| Concern | Approach |
|---|---|
| Reproducibility | Config object + recorded seed + dataset fingerprint + code version, stored per run. |
| Determinism | Seeds threaded through every stochastic step; no unseeded randomness. |
| Data leakage | RFM features derive only from data available up to the reference date; stability subsampling never lets validation data influence fitting. |
| Privacy | Customer identifiers pseudonymised before persistence; no names, emails, addresses or payment data in analytical tables. |
| Secrets | `.env` (git-ignored) with `.env.example` documenting keys; never in code or responses. |
| Errors | Validation raises typed errors with actionable messages; the API maps them to HTTP codes without exposing internals. |
| Logging | Structured logs for pipeline stages; no customer-level values in logs. |
| Observability | Run records double as an audit trail; failures are recorded as runs with error status. |

## 8. What this architecture deliberately avoids

- A forecasting service, demand model or inventory optimiser. Demand forecasting is not the
  primary objective and has no place in this pipeline.
- Microservices. The workload is a batch pipeline plus a small read API; splitting it would
  add operational cost with no benefit at this scale.
- A notebook-only workflow. Exploration is allowed, but anything that produces a reported
  figure must live in versioned, tested, importable code.
- Client-side analytics. The dashboard renders; it does not compute segments or metrics.
- Federated learning, blockchain rewards or AI-assisted retention as initial components.
  Deferred until a concrete problem justifies them.

## 9. Implementation status

**Implemented today:** repository scaffolding, `.gitignore` policy, README,
`requirements.txt`, a Python 3.12 virtual environment, the `docs/` and `agents/` documents,
the dataset decision, the Phase 5 analytical pipeline (acquisition → ingestion → counted
cleaning → RFM), the Phase 6 clustering and model-selection pipeline, the Phase 7 stability
verification (280 executed repetitions), and the Phase 9 frontend dashboard running on generated
fixtures — with 144 passing Python tests and 48 passing frontend tests.

**Not implemented:** the database and its migrations, all API endpoints, and final frontend/API
integration. The frontend is not connected to a backend and states so in the interface.

| Layer | Status |
|---|---|
| Data source | **Implemented (Phase 5)** — `ml/download.py`, checksum recorded, file git-ignored |
| Data validation | **Implemented (Phase 5)** — `ml/ingestion.py` (structure, types, summary) |
| Preprocessing | **Implemented (Phase 5)** — `ml/quality.py`, counted exclusions, no silent drops |
| RFM engineering | **Implemented (Phase 5)** — `ml/rfm.py`, one row per customer |
| Clustering | **Implemented (Phase 6)** — `ml/features.py`, `ml/clustering.py`, two algorithms over k=2…8 |
| Evaluation | **Implemented (Phase 6)** — `ml/evaluation.py`, `ml/model_selection.py`, all candidates retained |
| Stability verification | **Implemented and executed (Phase 7)** — `ml/agreement.py`, `ml/stability.py`, `ml/stability_report.py`; verdict `stable` |
| Interpretation | **Partially implemented (Phase 6)** — `ml/cluster_profiles.py`; labels are measured heuristics, not validated business categories |
| Frontend dashboard | **Implemented (Phase 9)** — React/TypeScript app, seven pages, responsive shell, light/dark themes; local fixtures; 48 Vitest tests; not yet connected to an API |
| Frontend data access | **Implemented** — typed `DataProvider`, local provider, prepared API provider; components never parse CSV |
| Persistence | Not started |
| Backend API | Not started |

This table must be updated in the same change that implements a layer. A layer is
"implemented" only when it is code, tested, and runnable — not when a document describes it.
