# Stability-Verified Customer Segmentation for Retail Using Machine Learning

A retail analytics project that segments customers from transactional data using
RFM (Recency, Frequency, Monetary) feature engineering and machine-learning
clustering, then verifies that the resulting segments are stable rather than
artifacts of a particular run, seed or sample.

## Objective

Produce retail customer segments that are both meaningful to the business and
statistically stable, so that segment-driven decisions can be trusted.

## Capabilities

Implemented:

- Acquisition of the official UCI Online Retail file with a recorded SHA-256 checksum.
- Ingestion, structural validation and counted cleaning of retail transaction data.
- RFM feature engineering from purchase history, one row per customer.
- Machine-learning-based customer segmentation (k-means and Ward agglomerative).
- Cluster selection and evaluation across algorithms and cluster counts, retaining all candidates.
- Segment profiling from untransformed RFM values.
- Stability verification across 10 seeds, 50 bootstrap resamples, 50 + 50 subsamples and
  4 activity bands (280 repetitions), with ARI, NMI and Hungarian-matched per-cluster Jaccard.
- A responsive React dashboard with seven pages: overview, segments, customer explorer,
  stability analysis, business insights, methodology and about — plus a customer detail panel,
  search, filtering, sorting, pagination and light/dark themes.

Planned, not implemented:

- Read-only API, database persistence and live dashboard integration (Phase 8).

## Current status

**Phases 5–7 complete. Frontend (Phase 9) complete in local demo mode. Phase 8 pending.**

The implementation order was intentionally changed: the frontend was built before the backend so
that Phase 8 is an integration task. The phase identifiers were kept.

The analytical pipeline is implemented and tested (**144 Python tests**):

```bash
python -m ml.download          # acquire the official UCI CSV into data/raw/ (git-ignored)
python -m ml.pipeline          # clean, validate and build customer RFM features
python -m ml.model_selection   # compare algorithms, select a model, write segment outputs
python -m ml.stability         # run the 280-repetition stability verification
```

Measured on the primary dataset: 541,909 raw lines → 392,692 retained → **4,338 customers**; the
selected model is **k-means with k=3** (silhouette 0.4157), giving segments of
2,038 / 980 / 1,320 customers and £8,887,208.89 of customer revenue. Stability verdict:
**stable** — 280/280 repetitions, 0 failed, pooled mean ARI 0.9787, minimum mean per-cluster
Jaccard 0.9827. Full results are in [`docs/PROJECT_SPEC.md`](docs/PROJECT_SPEC.md) §14–§15 and
[`docs/STABILITY_VERIFICATION.md`](docs/STABILITY_VERIFICATION.md) §10.

The frontend (**48 Vitest tests**) runs on generated fixtures derived from those outputs:

```bash
cd frontend
npm install
npm run fixtures               # regenerate fixtures from ../data/processed/ when needed
npm run dev                    # http://localhost:5173
npm run build                  # type-check + production build
npm test                       # 48 tests
```

It clearly displays a **Local demo** badge; no API or database exists yet. Architecture, pages,
data contracts, fixture provenance and known limitations are documented in
[`docs/FRONTEND_GUIDE.md`](docs/FRONTEND_GUIDE.md).

### Data attribution

Chen, D. (2015). *Online Retail* [Dataset]. UCI Machine Learning Repository.
https://doi.org/10.24432/C5BW33 — licensed CC BY 4.0.

## Repository layout

| Path | Purpose |
| --- | --- |
| `docs/` | Architecture, methodology, frontend guide and decision records. |
| `agents/` | Agent definitions and orchestration assets for the AI tooling. |
| `data/` | Datasets, schemas and fixtures. Bulk `raw/`, `interim/` and `processed/` output is git-ignored; versioned sample datasets are tracked. |
| `frontend/` | React + TypeScript dashboard, generated fixtures and frontend tests. |
| `backend/` | API, business logic and persistence layer (not started). |
| `ml/` | RFM feature engineering, clustering, evaluation and stability verification. Generated artifacts are git-ignored. |
| `tests/` | Cross-cutting Python integration and end-to-end tests. |

Empty directories are held in Git with a `.gitkeep` placeholder, because Git does
not track empty directories.

## Documentation

- [`docs/PROJECT_SPEC.md`](docs/PROJECT_SPEC.md) — requirements, definitions and phase logs (§14–§16).
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — layers, contracts and implementation status.
- [`docs/DATASET_RESEARCH.md`](docs/DATASET_RESEARCH.md) — dataset decision and Phase 5 log.
- [`docs/STABILITY_VERIFICATION.md`](docs/STABILITY_VERIFICATION.md) — Phase 7 protocol and results.
- [`docs/FRONTEND_GUIDE.md`](docs/FRONTEND_GUIDE.md) — Phase 9 frontend architecture and operation.
- [`docs/DEVELOPMENT_RULES.md`](docs/DEVELOPMENT_RULES.md) — engineering rules for this repository.

## Conventions

- Secrets live in `.env` files, which are never committed. Use `.env.example` as
  the template for required variables.
- Generated output — virtual environments, `node_modules/`, build bundles,
  coverage reports, model weights and logs — is excluded via `.gitignore`.
- Bulk data belongs in `data/raw/`, `data/interim/` or `data/processed/` and is
  ignored by default. Small, intentionally versioned sample datasets may be
  committed anywhere else under `data/`, in CSV, JSON or Parquet form.
- Frontend fixtures under `frontend/src/data/fixtures/` are generated but intentionally versioned
  so the dashboard runs without the Python pipeline. They contain no personal data, only the
  dataset's numeric customer keys and measured aggregates.
