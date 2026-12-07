"""SmartRetail data pipeline: ingestion, quality control and RFM engineering.

Modules
-------
``config``     paths, reference date and the Phase 4 verified baseline.
``download``   acquisition of the official UCI Online Retail file into ``data/raw/``.
``ingestion``  CSV loading, structural validation and ingestion summary.
``quality``    counted exclusion rules with an audit trail.
``rfm``        customer-level Recency, Frequency and Monetary features.
``pipeline``   the end-to-end run that writes cleaned data and the quality report.
``features``   validation, transforms and scaling for clustering.
``clustering`` K-Means and Ward agglomerative fitting.
``evaluation`` internal cluster-quality metrics.
``cluster_profiles`` cluster statistics and measured segment descriptors.
``model_selection`` candidate comparison, selection and Phase 6 outputs.
``agreement``  label-invariant and per-cluster partition comparison.
``stability``  Phase 7 protocol, sampling and repeated fitting.
``stability_report`` stability summaries, verdict and run report.
"""
