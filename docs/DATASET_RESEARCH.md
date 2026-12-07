# DATASET_RESEARCH

**Project:** Stability-Verified Customer Segmentation for Retail Using Machine Learning

**Document status:** Phase 4 research and dataset decision. This document contains
**verified findings**, **proposed decisions** and **not-yet-built implementation**, kept
explicitly separate. Written by applying the Research, Data Engineering, ML and QA briefs in
`agents/` as role instructions (they are Markdown instruction sets, not registered runtime
agents).

**Bottom line:** primary dataset — **UCI Online Retail (ID 352)**; backup — **UCI Online
Retail II (ID 502)**.

---

## 0. Method and evidence standard

| Item | Value |
|---|---|
| Research date | 2026-12-03 |
| Verification of statistics | Downloaded the **official UCI file** `https://archive.ics.uci.edu/static/public/352/data.csv` (45,038,760 bytes) to a temporary directory outside the repository, computed every count below with the project's own Python 3.12 / pandas, then **deleted the temp copy**. No data file and no code entered the repository. |
| Verification of metadata | UCI dataset pages and the UCI dataset API (`/api/dataset?id=352`, `?id=502`, `?id=594`) were read directly. |
| Verification of availability | `HTTP/1.1 200 OK` confirmed for `.../352/data.csv`, `.../352/online+retail.zip`, `.../502/online+retail+ii.zip`; `.../502/data.csv` returns **404** (Online Retail II ships only as `.xlsx`). |
| Verification of licensing | CC BY 4.0 read on the UCI pages for both datasets. |
| Not verified | Online Retail II per-sheet row split; Kaggle re-upload checksums; anything marked **unverified** below. |

Anything not computed or read from a primary source is labelled **unverified** or
**unknown**. No stability score appears anywhere in this document, because no clustering
has been run — that is Phase 5+ work.

## 1. Candidates investigated

| # | Dataset | Source | Access |
|---|---|---|---|
| A | **Online Retail** | UCI ML Repository, ID 352 · `https://archive.ics.uci.edu/dataset/352/online+retail` · DOI `10.24432/C5BW33` | Free download, no login, CC BY 4.0 |
| B | **Online Retail II** | UCI ML Repository, ID 502 · `https://archive.ics.uci.edu/dataset/502/online+retail+ii` · DOI `10.24432/C5CG6D` | Free download, no login, CC BY 4.0 |
| C | Kaggle "E-Commerce Data" (`carrie1/ecommerce-data`) | Kaggle · `https://www.kaggle.com/datasets/carrie1/ecommerce-data` | Kaggle account required; licence shown as **Unknown** |
| D | Kaggle Online Retail II copies (e.g. `amelieinsights/online-retail-ii-data-set`, `krjynt/online-retail-ii-2009-2011-merged`) | Kaggle | Account required; licence field "Other (specified in description)" stating CC BY 4.0 origin |
| E | Olist Brazilian E-Commerce (considered, not selected) | Kaggle | CC BY-NC-SA 4.0 (non-commercial) |

Note: UCI IDs are easy to get wrong. **Online Retail II is ID 502**; ID 594 does not exist
(UCI API returns 404). Earlier informal references to "594" are corrected here.

## 2. Verified dataset A — UCI Online Retail (ID 352)

### 2.1 Source and files

- Dataset page: `https://archive.ics.uci.edu/dataset/352/online+retail`
- Direct CSV: `https://archive.ics.uci.edu/static/public/352/data.csv` (verified 200)
- Zip: `https://archive.ics.uci.edu/static/public/352/online+retail.zip` (verified 200)
- Published file: `Online Retail.xlsx`, **22.6 MB** (UCI page)
- Donated: 2015-11-05. DOI `10.24432/C5BW33`. Licence: **CC BY 4.0** (verified on page).

### 2.2 Domain, coverage and size — verified by computation

| Property | Verified value |
|---|---|
| Rows (line items) | **541,909** |
| Columns | **8**: `InvoiceNo`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`, `UnitPrice`, `CustomerID`, `Country` |
| Date range | **2010-12-01 08:26** → **2011-12-09 12:50** (unparseable dates: 0) |
| Business | UK-based, registered non-store online retail; giftware; many wholesale customers |
| Distinct invoices | 25,900 |
| Distinct customers (non-null) | 4,372 |
| Distinct stock codes | 4,070 |
| Distinct countries | 38; **United Kingdom 495,478 rows (91.43 %)** |

### 2.3 Data quality — verified by computation

| Issue | Verified count | Share of rows |
|---|---|---|
| `CustomerID` missing | **135,080** | 24.93 % |
| `Description` missing | 1,454 | 0.27 % |
| `Quantity` < 0 | 10,624 | 1.96 % |
| `Quantity` = 0 | 0 | — |
| `InvoiceNo` starting with `C` (cancellation) | 9,288 | 1.71 % |
| Negative quantity **and** `C` invoice | 9,288 | — |
| Negative quantity **without** `C` invoice (adjustments/stock corrections) | 1,336 | 0.25 % |
| `UnitPrice` = 0 | 2,515 | 0.46 % |
| `UnitPrice` < 0 | 2 | — |
| Exact duplicate rows | 5,268 | 0.97 % |
| Duplicate `(InvoiceNo, StockCode)` lines | 10,684 | 1.97 % |
| Range extremes | `Quantity` −80,995 … 80,995; `UnitPrice` −11,062.06 … 38,970.00 | — |

Two findings matter for the project's honesty requirements:

1. **The UCI metadata field "Has Missing Values? No" is wrong at column level** — 135,080
   `CustomerID` values are missing (verified). Dataset-level metadata must not be trusted in
   place of profiling.
2. **Roughly a quarter of rows cannot support customer-keyed RFM at all**, because they have
   no customer identifier. This is the single largest exclusion and it must be counted and
   reported, not silently dropped.

### 2.4 RFM-supporting subset — verified by computation

Applying the rules in §5 (positive quantity, positive unit price, non-null `CustomerID`, not a
`C` invoice):

| Property | Verified value |
|---|---|
| Rows retained | **397,884 (73.42 %)** |
| Rows excluded | 144,025 (26.58 %) |
| Distinct customers | **4,338** |
| Distinct invoices | **18,532** |
| Date range | 2010-12-01 → 2011-12-09 |
| Customers in raw data with **no** valid purchase | 34 (4,372 − 4,338) |

Per-customer RFM distributions (reference date = one day after the last transaction):

| Feature | min | p25 | median | p75 | p99 | max | mean |
|---|---|---|---|---|---|---|---|
| Frequency (distinct invoices) | 1 | 1 | **2** | 5 | 30 | 209 | 4.27 |
| Monetary (net spend, £) | 3.75 | 307.41 | **674.49** | 1,661.74 | 19,881.00 | 280,206.02 | 2,054.27 |
| Recency (days, vs reference date 2011-12-10) | 0 | 17 | **50** | 141.75 | 368.63 | 373 | 92.06 |

**Corrections made in Phase 5.** The Recency mean was first noted as 91.54; recomputing the
same population gives **92.06**, so the earlier figure was a transcription error and is
superseded. Recency p75/p99 were previously truncated (141 / 368) rather than quantiles
(141.75 / 368.63). Frequency and Monetary figures reproduce exactly. These figures describe
the **pre-deduplication** subset; Phase 5's deduplicated output differs slightly — see §13.

Interpretation for design (not a result):

- **Monetary is extremely heavy-tailed** — max ≈ 415 × median, and mean ≈ 3 × median.
  Any distance-based clustering on raw Monetary will be dominated by a handful of
  wholesalers. A transform is required, not optional.
- **Frequency is very coarse** — 34.42 % of customers (1,493 of 4,338) have exactly one
  invoice, and the median is 2. This is the hardest stability problem in the dataset: for
  those customers R, F, M carry little information, so their segment membership will be
  seed- and sample-sensitive. This is a genuine, reportable property of the data and a
  central finding to test, not a defect to hide.
- **4,338 customers is small enough** to make bootstrap and subsample stability experiments
  cheap (seconds, not hours), which is what the five-hour window needs.

## 3. Verified dataset B — UCI Online Retail II (ID 502)

| Property | Verified value |
|---|---|
| Page | `https://archive.ics.uci.edu/dataset/502/online+retail+ii` |
| DOI | `10.24432/C5CG6D` |
| Creator / citation | Daqing Chen (UCI citation: Chen, D. (2012)) |
| Instances | **1,067,371** (UCI API) |
| Coverage | 2009-12-01 → 2011-12-09 (two annual sheets) |
| Columns | Same 8 columns and same meanings as dataset A (UCI variable info) |
| Published file | `online_retail_II.xlsx`, **43.5 MB**; zip verified 200 |
| Missing values | UCI states **Yes** (unlike 352's incorrect "No") |
| Licence | **CC BY 4.0** (verified on page) |
| Unverified | Exact per-sheet row split; exact missing-`CustomerID` counts (not computed here) |

## 4. Kaggle candidates

| Dataset | Relationship to UCI | Licence on Kaggle | Access | Verdict |
|---|---|---|---|---|
| `carrie1/ecommerce-data` | Description explicitly says the data is UCI "Online Retail"; `data.csv` is 45.58 MB with the same 25,900 invoices / 4,070 stock codes, i.e. a mirror | **Unknown** (Kaggle field) | Kaggle account + login | Not primary: licence unclear on the hosting page |
| `amelieinsights/online-retail-ii-data-set` | UCI Online Retail II re-upload | "Other (specified in description)" — description states CC BY 4.0 | Account | Acceptable mirror, not primary |
| `krjynt/online-retail-ii-2009-2011-merged` | Merged II sheets as one CSV (15 MB) | Not verified | Account | Unverified provenance |
| Olist Brazilian E-Commerce | Different retailer, order-centric, ~100k orders 2016–2018 | CC BY-NC-SA 4.0 (non-commercial) | Account | Rejected: NC licence + order-centric structure with limited repeat-purchase behaviour for RFM segmentation (to verify before any use) |

**Kaggle datasets are copies, not sources.** The authoritative artefact, its licence and its
citation are at UCI. A Kaggle mirror adds a login dependency and an ambiguous licence field
over a dataset that is otherwise freely downloadable.

## 5. RFM feasibility

### 5.1 Column mapping (dataset A, verified)

| RFM feature | Source columns | Rule |
|---|---|---|
| **Recency** | `InvoiceDate`, `CustomerID` | Days from the customer's latest valid purchase to the reference date. |
| **Frequency** | `InvoiceNo`, `CustomerID` | Count of **distinct** `InvoiceNo` in valid rows — distinct purchase occasions, never raw line count (one order spans several rows, verified: 397,884 valid rows collapse to 18,532 invoices). |
| **Monetary** | `Quantity`, `UnitPrice`, `InvoiceNo`, `CustomerID` | Sum of `Quantity × UnitPrice` over valid rows (line net), per customer. |

### 5.2 Handling rules — decided here, each with its documented consequence

| Case | Verified count | Rule | Consequence |
|---|---|---|---|
| Missing `CustomerID` | 135,080 rows (24.93 %) | **Exclude** from customer-keyed analysis; count and report per run. | 24.93 % of transaction volume cannot contribute to RFM; guest checkouts are invisible. Must be stated in every report so segment coverage is not overstated. |
| Cancellation invoices (`C…`) | 9,288 rows | **Exclude** from purchase features. | All 9,288 cancellation rows already carry negative quantity (verified: overlap = 9,288, zero exceptions). |
| Negative quantity without `C` | 1,336 rows | **Exclude** from purchase features; report separately as adjustments/damages. | Small, but not to be netted into Monetary silently. |
| Zero or negative `UnitPrice` | 2,515 zero + 2 negative | **Exclude**; no free items or price errors in Monetary. | Avoids zero-value "purchases" inflating Frequency. |
| Exact duplicate rows | 5,268 | **Drop**, count in the quality report. | 0.97 % duplication; leaving them would inflate Frequency and Monetary for affected customers. |
| Duplicate `(InvoiceNo, StockCode)` lines | 10,684 | **Keep** by default but record. | Legitimate split lines exist (same product on one invoice across warehouses); collapsing them changes quantity totals. Documented decision, to be re-examined if it affects stability. |
| Extreme quantities (`Quantity` up to 80,995) | — | Exclude non-positive; then treat Monetary with a **log1p transform** (decision) and evaluate sensitivity to capping at the 99th percentile. | Monetary max ≈ 415 × median; without a transform, one customer can own a cluster. The transform choice is recorded per run. |
| Reference date | — | **Fixed at 2011-12-10** (one day after the last transaction, verified max 2011-12-09 12:50). Recorded in config; alternatives evaluated as a sensitivity check. | Recency becomes 1…374 days. A data-derived "last transaction + 1 day" rule applied per **subsample** would shift the reference date per repetition and contaminate stability measurement — so the date is fixed, not sample-derived, for stability runs. |
| Scaling | — | Standardise (z-score) after log transform; the scaler is fitted **inside** each repetition, never on the full population. | Fitting the scaler on all customers before bootstrap leaks information across repetitions. |
| RFM scoring vs raw values | — | Start from **log-transformed, scaled RFM values**; RFM-scoring (quintile ranks) evaluated as a documented alternative. | Quintile scoring is ordinal and robust to outliers but coarse with a median frequency of 2. Both are compared in evaluation, not assumed. |

Every rule above is a **decision to be implemented in Phase 5**, not an implemented filter.
None of these counts changes the raw file, which stays untouched in `data/raw/`.

### 5.3 The consequence that must be documented, not hidden

After the rules above, **4,338 customers** remain, of whom **1,493 (34.42 %) have a single
invoice**. Those customers have Recency and Frequency near the noise floor and Monetary equal
to one order. Clustering them is legitimate, but expecting them to hold the same segment
across resamples is not. The stability work must therefore report behaviour **by customer
spend/activity band**, not only a pooled average — otherwise a high pooled ARI could disguise
systematic instability among low-activity customers. This is the project's most important
data-driven methodological finding.

**Measured in Phase 7** (see [`STABILITY_VERIFICATION.md`](STABILITY_VERIFICATION.md) §10):
the bands are 1,493 / 1,731 / 924 / 190 customers, and the prediction was only partly borne
out. The single-invoice band is *not* the weak point — it scored mean ARI 0.9857. The weakest
band is 5–14 invoices (mean ARI 0.9330, min 0.7773), because reference clusters 0 and 1 have
only 31 and 10 members inside it; their mean per-cluster Jaccards (0.8470, 0.8323) are the
lowest in the study. The ≥15 band contains only cluster-2 customers (190 of 190), so it has no
internal boundary to reproduce and its perfect agreement is degenerate. In short: the risk is
thin segment support inside a band, not low activity as such.

## 6. Stability methodology

**Executed in Phase 7.** The design below was implemented as written, with one documented
change: activity bands are scored by refitting the pipeline on bootstrap samples of the full
population and measuring agreement within the band, rather than fitting a band-local model
(rationale in [`STABILITY_VERIFICATION.md`](STABILITY_VERIFICATION.md) §6D). Measured outcome:
280 repetitions, 0 failed, pooled mean ARI 0.9787, worst p05 ARI 0.9517, minimum mean
per-cluster Jaccard 0.9827, worst band mean ARI 0.9330 — verdict `stable` under thresholds
fixed before the run. Full tables and interpretation are in
[`STABILITY_VERIFICATION.md`](STABILITY_VERIFICATION.md).

| Method | Use in Phase 7 | Why appropriate here |
|---|---|---|
| Multiple random seeds | 10 seeds (42–51) on the complete population, fresh scaler and model per seed. | Cheap; isolates algorithm initialisation variance, which is the dominant source for centroid methods. |
| Bootstrap resampling of customers | 50 resamples with replacement over the 4,338 customers, multiplicity preserved during fitting, then the full reference population assigned. | Measures sampling sensitivity; with 4,338 customers each repetition is a second, so 50 repetitions are affordable. |
| Subsample (without replacement) at fixed fractions | 50 repetitions at 80 % and 50 at 50 %, fitted on the subsample and scored on all customers. | Reveals whether segment boundaries are driven by a small number of extreme customers; complements bootstrap. |
| Activity bands, not spend bands | Frequency bands 1 / 2–4 / 5–14 / ≥15 (1,493 / 1,731 / 924 / 190), 30 bootstrap repetitions each, scored within band. | Addresses the 34.42 % single-invoice finding in §5.3 and separates activity level from spend, which is correlated with segment but not identical to it. |
| **Adjusted Rand Index (ARI)** | Primary agreement metric between baseline and repeated partitions. | Label-invariant (cluster numbering is arbitrary and will differ between runs), chance-corrected, and bounded — the correct default for comparing two partitions. |
| **Normalised Mutual Information (NMI)** | Secondary, for agreement that does not assume equal cluster sizes. | Complements ARI when cluster sizes are unbalanced, which is expected in retail spend. |
| **Jaccard per-cluster matching** | Match each baseline cluster to its best repeat cluster; report per-cluster Jaccard. | Detects the failure mode ARI hides: three stable clusters plus one unstable cluster can still produce high pooled ARI. |
| Hungarian/greedy label matching | Map repeat labels to baseline labels before computing per-cluster overlap. | Necessary because labels are arbitrary; avoids measuring label order instead of structure. |

Design rules:

- The Phase 9 dashboard presents these recorded figures read-only; it does not recompute ARI,
  NMI or Jaccard (see [`FRONTEND_GUIDE.md`](FRONTEND_GUIDE.md) and
  [`STABILITY_VERIFICATION.md`](STABILITY_VERIFICATION.md) §15).
- Thresholds are **agreed before** the experiment and recorded with its output; they are
  never fitted to results.
- Report the **distribution** (min, p05, median, p95, max) and the repetition count, not a
  single mean.
- If segments are unstable, that is a reportable outcome that blocks reliability claims.
- Stability is measured on the **whole pipeline** (transform → scale → cluster), not the
  clustering step alone.

## 7. Comparative evaluation

| Criterion | A. Online Retail (352) | B. Online Retail II (502) | C. Kaggle mirror (carrie1) | D. Olist |
|---|---|---|---|---|
| Data completeness | Good; 24.93 % rows lack `CustomerID` (verified) | Better coverage (2 years) but same missing-`CustomerID` defect (unverified counts) | Same as A | High for orders, but no reliable RFM repeat behaviour |
| RFM suitability | Direct: customer ID, invoice, date, product, qty, price, country | Direct: identical schema | Same as A | Weak: order-centric, few repeat purchases |
| Data quality | Known and quantified: duplicates 5,268, cancellations 9,288, zero prices 2,515 | Similar issues, **unverified counts** | Same as A | Different quality issues (multi-table joins) |
| Real-world relevance | Single UK giftware wholesaler, 2010–11 — real, narrow | Same retailer over 2 years — real, broader | Same as A | Brazilian marketplace — different domain |
| Dataset size | 541,909 rows / 4,338 usable customers | 1,067,371 rows | 541,909 rows | ~100k orders |
| Preprocessing difficulty | Moderate; well-understood, all counts verified | Moderate; two sheets must be concatenated and reconciled | Same as A | High: 9 relational tables, geolocation joins |
| Reproducibility | **Strong**: fixed published file, DOI, CC BY 4.0, free download | **Strong**: same | Weak: re-upload, licence "Unknown", login required | Moderate: NC licence restricts reuse |
| Academic credibility | **Strong**: UCI; the dataset's own introductory paper (Chen, Sain & Guo, 2012) is an RFM segmentation case study | Strong: UCI, same author | Mirror of A | Widely used, but not an RFM dataset |
| Accessibility and licensing | CC BY 4.0, no login, verified 200 | CC BY 4.0, no login, verified 200 | Kaggle login; licence Unknown | Kaggle login; CC BY-NC-SA 4.0 |
| **Overall** | **Primary** | **Backup** | Mirror only | Rejected |

Advantages and limitations:

- **A** — the only candidate whose every relevant statistic is verified here; the dataset's
  own introductory paper used RFM segmentation, so the method has prior published support;
  small enough for affordable repeated resampling. Limits: one year, one retailer, one
  country (91.4 % UK), 25 % of rows unusable, 34 % single-invoice customers.
- **B** — twice the history, so a longer-horizon stability check is possible; same schema.
  Limits: 43.5 MB `.xlsx` needs an Excel reader dependency (`openpyxl`) not currently
  installed; two sheets must be reconciled; its statistics are **unverified here**, so its
  preprocessing cost is a known unknown.
- **C** — byte-equivalent content to A, but with a login dependency and an ambiguous
  licence field. It adds risk with no analytical benefit.
- **D** — different domain, non-commercial licence, and a structure oriented to one-off
  orders rather than repeat purchasing. It does not serve RFM segmentation well.

## 8. Recommendation

### Primary: UCI Online Retail (ID 352)

Why it is the strongest choice, not merely the most popular:

1. **The method has prior published support on exactly this dataset** — its introductory
   paper is an RFM-based customer segmentation case study, so RFM is appropriate to the data
   rather than imposed on it.
2. **Every statistic this project depends on is verified** from the official file, so
   preprocessing rules can be written against measured facts (counted exclusions, not
   assumptions).
3. **CC BY 4.0 with free, login-free, direct download** — reproducible by anyone, and the
   licence permits research use and redistribution with attribution.
4. **Its size fits the five-hour window** — 4,338 customers means bootstrap and subsample
   experiments cost seconds, which is exactly what stability verification requires.
5. **Its weaknesses are the project's subject matter** — heavy-tailed Monetary and 34.42 %
   single-invoice customers are the reason stability verification is non-trivial. A clean,
   forgiving dataset would make the project's distinguishing requirement vacuous.

Limitations, stated plainly:

- One year of data and a single retailer; findings do not generalise to other retailers.
- 24.93 % of rows lack a customer identifier and cannot be used for RFM.
- 91.43 % UK — almost no cross-country comparison is possible.
- Frequency is coarse (median 2), so segment structure among low-activity customers is
  intrinsically less stable; this must be reported, not smoothed away.
- No product cost, margin or channel fields, so segment value cannot be expressed as profit.

Expected preprocessing challenges: counted exclusion of ~26.6 % of rows across four rules;
duplicate handling (5,268 exact duplicates, 10,684 duplicate line keys); heavy-tailed
Monetary requiring a transform decision; a fixed reference date so stability runs are
comparable; scaler fitted inside each repetition.

Does it support the whole project? **Yes** — every column needed for R, F and M is present,
and the customer population is large enough for resampling and small enough to iterate.
Additional data required: **none** for the core project. Optional enrichment for later work:
product cost/margin (for profit-weighted segments) — not required and not planned.

### Backup: UCI Online Retail II (ID 502)

Chosen because it has the **identical schema and licence** and the same author, so the same
code works with two sheets concatenated. It is not primary because its statistics are
unverified here, it needs an extra reader dependency, and it doubles the history — which is a
different experiment (temporal stability), not a substitute for the primary analysis.

## 9. Licensing, attribution and data handling

- Both datasets: **CC BY 4.0** — sharing and adaptation permitted for any purpose with
  appropriate credit.
- Attribution to be reproduced in `README.md` and in any derived output:
  - Chen, D. (2015). *Online Retail* [Dataset]. UCI Machine Learning Repository.
    https://doi.org/10.24432/C5BW33
  - Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository.
    https://doi.org/10.24432/C5CG6D
- The raw file is **not committed**. It belongs in `data/raw/`, which `.gitignore` already
  excludes (`data/raw/*`, with `!data/raw/.gitkeep`). **No `.gitignore` change is needed.**
- `data/cache/` is **not currently ignored**; it must not be used for the raw download unless
  an ignore rule is added with approval.
- Only pseudonymised customer keys and aggregates may be exported or served; `CustomerID` is a
  pseudonymous code but must still be treated as personal data linking a purchase history.
- Derived fixtures committed for tests must be small, synthetic or aggregated — never a
  redistributed slice containing real customer purchase histories.

## 10. Verification log (what was actually run)

| Check | Result |
|---|---|
| UCI API `?id=352` | 200; 541,909 instances; DOI `10.24432/C5BW33` |
| UCI API `?id=502` | 200; 1,067,371 instances; DOI `10.24432/C5CG6D` |
| UCI API `?id=594` | **404 — no such dataset**; the "594" reference is corrected to 502 |
| Licence 352 | CC BY 4.0 confirmed on the UCI page |
| Licence 502 | CC BY 4.0 confirmed on the UCI page |
| `HEAD /352/data.csv` | 200 OK |
| `HEAD /352/online+retail.zip` | 200 OK |
| `HEAD /502/online+retail+ii.zip` | 200 OK |
| `HEAD /502/data.csv` | 404 — Online Retail II is `.xlsx` only |
| Download + full profiling of 352 | 541,909 rows; all counts in §2 and §5 computed, not quoted |
| Kaggle `carrie1` licence field | "Unknown" read on the Kaggle page; description states UCI origin |
| Temp data removed | Deleted; `git status` unchanged, no file added to the repository |

Not verified, and therefore not claimed: Online Retail II per-sheet split, its exact
missing-`CustomerID` count, any Kaggle file checksum, and any clustering or stability
result.

## 11. Decision record (Phase 4)

| Decision | Value | Status |
|---|---|---|
| Primary dataset | UCI Online Retail (352) | **Decided** |
| Backup dataset | UCI Online Retail II (502) | **Decided** |
| Kaggle datasets | Rejected as primary — mirrors with unclear licensing | **Decided** |
| Reference date | Fixed at 2011-12-10 | **Decided** |
| Analysis window | Full available history of the clean subset | **Decided** (alternative windows to be evaluated as sensitivity) |
| Invalid-record rules | Exclude missing customer, `C` invoices, non-positive quantity, non-positive price; drop exact duplicates; count all | **Decided** |
| Transform | `log1p` on Monetary and Frequency, then z-score, scaler fitted inside each repetition | **Decided** |
| Feature form | Raw transformed RFM first; quintile RFM scoring as a documented comparison | **Decided** |
| Clustering candidates | k-means plus at least one hierarchical/density alternative, k range to be justified | **Open** (Phase 5) |
| Stability thresholds and repetition counts | To be agreed before the experiment | **Open** (Phase 6) |
| Database deployment model | Local PostgreSQL | **Open** |
| Persistence vs recompute per request | **Open** | |

## 12. Sources

1. Chen, D. (2015). *Online Retail* [Dataset]. UCI Machine Learning Repository.
   https://doi.org/10.24432/C5BW33 — https://archive.ics.uci.edu/dataset/352/online+retail
2. Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository.
   https://doi.org/10.24432/C5CG6D — https://archive.ics.uci.edu/dataset/502/online+retail+ii
3. UCI dataset API: https://archive.ics.uci.edu/api/dataset?id=352 and `?id=502`
4. Chen, D., Sain, S. L., & Guo, K. (2012). Data mining for the online retail industry: A
   case study of RFM model-based customer segmentation using data mining. *Journal of
   Database Marketing and Customer Strategy Management*, 19(3). (As cited by the UCI dataset
   page as the introductory paper.)
5. Kaggle `carrie1/ecommerce-data`: https://www.kaggle.com/datasets/carrie1/ecommerce-data
   (licence field "Unknown"; description states UCI origin)
6. Kaggle Online Retail II re-uploads, e.g.
   https://www.kaggle.com/datasets/amelieinsights/online-retail-ii-data-set

## 13. Phase 5 implementation log — ingestion, validation and RFM

Written after implementing and running the pipeline, so every figure below is **measured**,
not planned. Phase 5 did not cluster, transform or model anything; it produced the
customer-level RFM table that Phase 6 consumes.

### 13.1 Acquisition and provenance

| Item | Value |
|---|---|
| Source | `https://archive.ics.uci.edu/static/public/352/data.csv` (official UCI file) |
| Retrieved | 2026-12-03T08:23:35Z |
| Bytes | **45,038,760** (matches the Phase 4 size exactly) |
| SHA-256 | `a2f79bbdd4463df6db8a3f5a50b9c980ae8f645a370bf5e2c0d6097f9e817b05` |
| Committed? | **No** — `data/raw/*` is git-ignored; verified with `git check-ignore -v` |
| Manifest | `data/raw/download_manifest.json` (git-ignored, regenerated per run) |

An existing valid file is reused rather than re-downloaded, so a repeated run needs no
network. Downloads stream to a `.part` file and are moved into place only when complete, so a
truncated transfer cannot masquerade as a valid dataset.

### 13.2 Modules implemented

| Module | Responsibility |
|---|---|
| `ml/config.py` | Repository-relative paths, fixed reference date, Phase 4 baseline constants |
| `ml/download.py` | Acquisition, SHA-256, size, timestamp and manifest writing |
| `ml/ingestion.py` | CSV loading, required-column and type validation, ingestion summary |
| `ml/quality.py` | Eight documented rules with global and sequential counts, audit trail |
| `ml/rfm.py` | One RFM row per customer; strict input validation; no clustering |
| `ml/pipeline.py` | Orchestration and the four output files |

### 13.3 Exclusion counts — measured

Two counts per rule, because they answer different questions. **Global** is the number of rows
breaking the rule anywhere in the raw file (comparable with Phase 4). **Sequential** is the
number this rule actually removes after earlier rules have run; those sum exactly to the rows
removed, so nothing is counted twice.

| Rule | Action | Global | Sequential | Phase 4 baseline |
|---|---|---:|---:|---|
| Missing `CustomerID` | exclude | 135,080 | **135,080** | 135,080 ✓ |
| Unparseable date/amount | exclude | 0 | **0** | — |
| `C`-prefixed invoice | exclude | 9,288 | **8,905** | 9,288 ✓ |
| Non-positive quantity, no `C` | exclude | 1,336 | **0** | 1,336 ✓ |
| Non-positive `UnitPrice` | exclude | 2,517 | **40** | 2,517 ✓ |
| Exact duplicate row | exclude | 5,268 | **5,192** | 5,268 ✓ |
| Duplicate `(InvoiceNo, StockCode)` | **keep**, report | 10,684 | 0 | 10,684 ✓ |
| Missing `Description` | **keep**, report | 1,454 | 0 | 1,454 ✓ |

Totals: raw **541,909** → retained **392,692 (72.46 %)**; removed **149,217**;
`reconciled = true` (sequential removals equal rows removed, so no double counting).

### 13.4 Why the sequential counts are lower — every difference explained

Each gap was traced to a specific overlap, not assumed:

- **383 of the 9,288 cancellations** carry no `CustomerID`, so the missing-customer rule
  removes them first. 9,288 − 383 = 8,905.
- **All 1,336 negative-quantity non-cancellation rows** carry no `CustomerID` (verified:
  the intersection is 1,336, not merely overlapping), so that rule removes nothing further.
  This is a property of the data: unidentified stock adjustments.
- **2,477 of the 2,517 non-positive prices** occur on rows with no `CustomerID`
  (1,336 of them are the negative-quantity rows above). Only **40** survive to the price
  rule and are removed there. No cancellation row has a non-positive price.
- **5,268 exact duplicates exist in the raw file, but only 5,192 are removed.** Removing an
  earlier line can promote a later identical copy, so duplicates must be found among the
  rows that remain. The 76 difference is duplicate rows whose earlier copy — or the row
  itself — was already excluded.

### 13.5 Deviation from the Phase 4 baseline, and why it is expected

| Metric | Phase 4 | Phase 5 | Explanation |
|---|---:|---:|---|
| Valid rows | 397,884 | **392,692** | Phase 4's figure was computed **before** exact-duplicate removal. 397,884 − 5,192 = 392,692 exactly. |
| Valid customers | 4,338 | **4,338** | Unchanged: removing duplicate lines never removes a customer's only invoice. |
| Valid invoices | 18,532 | **18,532** | Unchanged: an exact duplicate shares its invoice number. |
| Monetary mean (£) | 2,054.27 | **2,048.69** | Duplicate lines had been counted twice in spend. |
| Monetary median (£) | 674.49 | **668.57** | Same cause. |
| Frequency mean | 4.27 | **4.27** | Distinct invoices are unaffected by duplicate lines. |
| Recency mean (days) | 92.06 | **92.06** | A customer's last purchase date cannot change when a duplicate copy is dropped. |

The Monetary shift is the honest cost of deduplication: about £5.58 of mean spend per
customer was double-counted before. It is small but real, and it is the reason the pipeline —
not the exploratory notebook — now supplies the project's stated distributions.

### 13.6 Defect found and fixed during verification

The first run reported **5,192** as the *global* exact-duplicate count, contradicting Phase 4
(5,268). The rule's "global" mask was being computed among the rows still remaining rather
than over the whole file, so the two counts were not measuring different things as documented.
It was fixed by separating a rule's global mask from its removal mask; after the fix the
global count is 5,268 (matches Phase 4) and the sequential count is 5,192 (matches the rows
actually dropped). The integration test now asserts both, so the defect cannot recur silently.

### 13.7 RFM output

`data/processed/customer_rfm.csv` — **4,338 rows × 7 columns** (`CustomerID`,
`recency_days`, `frequency`, `monetary`, `first_purchase_date`, `last_purchase_date`,
`line_items`). One row per customer, verified in code and by test.

| Feature | min | p25 | median | p75 | p99 | max | mean |
|---|---|---|---|---|---|---|---|
| Recency (days) | 0 | 17 | 50 | 141.75 | 368.63 | 373 | 92.06 |
| Frequency (invoices) | 1 | 1 | 2 | 5 | 30 | 209 | 4.27 |
| Monetary (£) | 3.75 | 306.48 | 668.57 | 1,660.60 | 19,780.49 | 280,206.02 | 2,048.69 |

Single-invoice customers: **1,493 (34.42 %)** — unchanged, and still the central stability
risk. Total retained lines: 392,692, matching the cleaned transactions exactly.

### 13.8 Generated outputs (all git-ignored)

| File | Contents |
|---|---|
| `data/processed/transactions_clean.csv` | 392,692 retained lines |
| `data/processed/customer_rfm.csv` | 4,338 customer rows |
| `data/processed/data_quality_report.json` | Both counts for every rule, reconciliation flag |
| `data/processed/run_manifest.json` | Counts, reference date, source SHA-256, package versions |

### 13.9 Verification actually run

| Check | Result |
|---|---|
| `pytest` (Phase 5 suite) | **48 passed**, 0 failed, 17.6 s |
| `ruff check ml tests` | All checks passed |
| `ruff format --check` | Clean |
| Pipeline run on the real file | 541,909 → 392,692 rows; 4,338 customers; reconciled |
| Second run | Byte-identical outputs; manifests equal apart from timestamp and output paths |
| Raw file unchanged | SHA-256 and 45,038,760-byte size identical before/after runs |
| Generated data ignored | `git check-ignore -v` confirms every raw and processed file is ignored |
| Nothing staged or committed | `git status` shows only untracked/modified working-tree files |

### 13.10 Remaining limitations

- One year, one retailer, 91.43 % UK rows: no temporal or cross-country generalisation claim.
- 24.93 % of raw rows have no customer key and are excluded; segment coverage is therefore
  **72.46 % of line items**, never "all customers".
- Missing `Description` and duplicate `(InvoiceNo, StockCode)` lines are retained by decision;
  the 4,851 duplicate line keys that survive into the cleaned table are recorded, not removed.
- Frequency remains ordinal and coarse (median 2), so no RFM result can distinguish customers
  beyond their invoice count.
- The backup dataset (Online Retail II) has not been ingested; its statistics remain unverified.
