# Project Architecture & Data Dictionary

## 1. End-to-End Analytics Pipeline

```text
+-------------------------------------------------------------------------+
| Stage 1: Data Collection (src/download_data.py)                         |
|   7 Raw Olist CSVs -> data/raw/                                         |
+-------------------------------------------------------------------------+
                                    |
                                    v
+-------------------------------------------------------------------------+
| Stage 2: Cleaning & Validation (src/data_cleaning.py)                   |
|   - Deduplicate order_id, customer_id, order_reviews (1 row/order)      |
|   - Parse 5 timestamps, nullify 165 invalid carrier dates               |
|   - Filter 8 delivered orders missing delivery date -> 96,470 valid     |
|   - Compute calendar-day delivery_delay_days                            |
|   -> data/processed/fact_orders_analytical.csv + cleaning_audit.json    |
+-------------------------------------------------------------------------+
                   |                                      |
                   v                                      v
+-----------------------------------+  +----------------------------------+
| Stage 3, 5, 6, 7, 8: Python       |  | Stage 4: MySQL 8.0 Warehouse     |
| - eda_analysis.py                 |  | - load_to_mysql.py               |
| - cohort_analysis.py              |  | - sql/01_schema_and_load.sql     |
| - rfm_segmentation.py             |  | - sql/02..05_*.sql (CTEs,        |
| - churn_analysis.py               |  |   NTILE(5), LAG, ROW_NUMBER)     |
| - delivery_review_analysis.py     |  +----------------------------------+
+-----------------------------------+                     |
                   |                                      |
                   +------------------+-------------------+
                                      |
                                      v
+-------------------------------------------------------------------------+
| Cross-Verification (src/verify_python_sql_consistency.py)               |
|   Asserts 100% parity across KPIs, 8 RFM segments, Churn & 219 Cohorts  |
+-------------------------------------------------------------------------+
                                      |
                                      v
+-------------------------------------------------------------------------+
| Stage 9: Power BI Star Schema & Dashboard (src/export_powerbi.py)       |
|   dim_customers + dim_date + fact_orders + cohort/delay aggregates      |
|   -> powerbi/dax_measures.dax + powerbi/dashboard_design_guide.md       |
+-------------------------------------------------------------------------+
```

## 2. Key Methodological Decisions (Interview Talking Points)

1. **`customer_unique_id` vs. `customer_id`**: Olist generates a new `customer_id` per order. All retention, cohort, RFM, and churn metrics aggregate on `customer_unique_id` (93,350 unique delivered customers across 96,470 delivered orders).
2. **Preventing Review Fan-Out Joins**: 551 orders in raw `olist_order_reviews_dataset.csv` have multiple review rows. Collapsing to the latest review per `order_id` preserves a strict 1:1 join and prevents revenue double-counting.
3. **Domain-Calibrated Frequency Scoring (`F_score`)**: Because 97.00% of Olist customers placed only 1 order, naive `NTILE(5)` on `frequency` assigns arbitrary F-scores (1..4) to identical 1-time buyers. Mapping `1 -> 1`, `2 -> 3`, `3 -> 4`, `4+ -> 5` keeps Frequency scoring semantically honest, while deterministic `NTILE(5)` with `(metric, customer_unique_id)` tie-breaking guarantees 100% Python-SQL parity for Recency (`R`) and Monetary (`M`).
4. **Eliminating Right-Censoring Bias in Churn & Delivery Impact**: Evaluating repeat conversion on **mature cohorts** (`days_since_first_order >= 180`, n = 56,034 customers) ensures newly acquired August 2018 customers are not falsely counted as non-repeaters before having time to reorder.
5. **Data-Driven Churn Cutoff (180 Days)**: Excluding same-day multi-cart splits, the 75th percentile time-to-second-order is **179.6 days** (median **76.8 days**). This empirically anchors the **90-day At-Risk** and **180-day Churned** lifecycle cutoffs.
