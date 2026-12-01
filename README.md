# E-Commerce Customer Retention & Churn Analysis (Olist)

An industry-grade, end-to-end data analytics project analyzing **99,441 e-commerce orders** (**96,470 validated delivered orders**, **93,350 unique customers**, **R$ 15.42M revenue**) to diagnose customer churn, build monthly retention cohorts, execute RFM segmentation, quantify shipping-delay impacts on repeat purchases, and deliver an interactive Power BI dashboard.

**Tech Stack:** Python (Pandas, NumPy, Matplotlib, Seaborn) · MySQL 8.0 (CTEs, Window Functions, Views) · Jupyter Notebooks · Power BI (Star Schema & DAX)

---

## Project Architecture & Folder Structure

```text
ecommerce-churn-retention-analysis/
├── README.md
├── requirements.txt
├── .gitignore
├── data/
│   ├── raw/                                  # 7 Olist CSV datasets
│   ├── processed/                            # Cleaned analytical CSVs & JSON audit summaries
│   └── powerbi_exports/                      # Star-schema CSVs ready for Power BI Desktop
├── notebooks/
│   ├── 01_data_cleaning_and_validation.ipynb
│   ├── 02_exploratory_data_analysis.ipynb
│   ├── 03_cohort_rfm_churn_analysis.ipynb
│   └── 04_delivery_review_impact_analysis.ipynb
├── src/
│   ├── config.py                             # Paths, snapshot/churn constants
│   ├── download_data.py                      # Stage 1: Dataset downloader & verifier
│   ├── data_cleaning.py                      # Stage 2: Cleaning, timestamp validation, dedup
│   ├── eda_analysis.py                       # Stage 3: Revenue, category, state & payment EDA
│   ├── cohort_analysis.py                    # Stage 5: Monthly cohorts & reorder cadence
│   ├── rfm_segmentation.py                   # Stage 6: Deterministic NTILE(5) RFM scoring
│   ├── churn_analysis.py                     # Stage 7: 180-day churn & mature-cohort drivers
│   ├── delivery_review_analysis.py           # Stage 8: Delay SLA vs review & repeat lift
│   ├── load_to_mysql.py                      # Loads cleaned tables into MySQL 8.0
│   ├── verify_python_sql_consistency.py      # Asserts 100% Python <-> SQL numerical parity
│   ├── export_powerbi.py                     # Stage 9: Star-schema CSV exporter
│   └── run_all.py                            # End-to-end pipeline orchestrator
├── sql/
│   ├── 01_schema_and_load.sql                # MySQL 8.0 DDL & vw_fact_orders_analytical
│   ├── 02_business_eda_queries.sql           # Revenue, MoM growth, Pareto categories, states
│   ├── 03_cohort_retention_mysql.sql         # Monthly cohort matrix & 2nd-order cadence
│   ├── 04_rfm_and_churn_mysql.sql            # NTILE(5) RFM segments & churn lifecycle
│   └── 05_delivery_review_mysql.sql          # Delivery delay SLA vs review & repeat rate
├── powerbi/
│   ├── dax_measures.dax                      # Complete DAX KPI & Time Intelligence library
│   └── dashboard_design_guide.md             # 4-page Power BI layout, Star Schema & visuals
├── reports/
│   ├── figures/                              # 7 publication-grade 300 DPI PNG charts
│   └── executive_insights_report.md          # Actionable business findings & recommendations
└── docs/
    ├── architecture.md                       # Pipeline diagram & methodological choices
    └── github_upload_guide.md                # Git/GitHub publishing guide & resume bullets
```

---

## Verified Key Findings

| Metric / Analysis | Verified Result |
| :--- | :--- |
| **Delivered Orders / Unique Customers** | **96,470** orders across **93,350** unique delivered customers (`customer_unique_id`) |
| **Total Delivered Revenue / AOV** | **R$ 15,421,226.31** \| Mean AOV **R$ 159.86** \| Median **R$ 105.28** |
| **Repeat Purchase Rate** | **3.00%** (2,801 repeat customers vs. 90,549 one-time buyers) |
| **Median Time to 2nd Order (1d+ gap)** | **76.8 days** (P75 = **179.6 days**, validating the 90d At-Risk & 180d Churn thresholds) |
| **Top RFM Opportunity** | **Potential Loyalists**: 21,827 recent buyers (**R$ 5.16M**, 33.44% of revenue) |
| **Top RFM Win-Back Pool** | **At Risk (High-Value)**: 14,776 customers (**R$ 4.53M**, avg LTV R$ 306.90) |
| **Delivery Delay Impact on Reviews** | **4.30 ★** (Early >3d) vs. **1.72 ★** (Late 15d+), 1-star rate jumps **6.51% → 68.99%** (`r = -0.2674`) |
| **Delivery Delay Impact on Retention** | Mature repeat rate drops **23.0% relative**: **4.04%** (On-Time/Early) vs. **3.11%** (Late) |

---

## Quickstart: Reproduce End-to-End

### 1. Install Dependencies
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Download Dataset & Run Complete Python + Verification Pipeline
```powershell
python -m src.download_data
python -m src.run_all
```
This cleans all 7 raw CSVs, runs EDA, Cohort, RFM, Churn, and Delivery/Review analyses, generates all 7 charts in `reports/figures/`, **verifies 100% Python-vs-SQL parity**, and exports Power BI Star Schema tables to `data/powerbi_exports/`.

### 3. Load into MySQL 8.0 & Execute SQL Business Queries
```powershell
set MYSQL_USER=root
set MYSQL_PASSWORD=your_password
set MYSQL_HOST=localhost
set MYSQL_PORT=3306
python -m src.load_to_mysql
```
Then open `sql/02_business_eda_queries.sql` through `sql/05_delivery_review_mysql.sql` in **MySQL Workbench 8.0** (or run via `mysql` CLI) against `olist_retention_db`.

### 4. Build the Interactive Power BI Dashboard
Follow [`powerbi/dashboard_design_guide.md`](powerbi/dashboard_design_guide.md) to connect `data/powerbi_exports/*.csv` into a Star Schema and paste the measures from [`powerbi/dax_measures.dax`](powerbi/dax_measures.dax).

---

## Documentation & Reports
- [Executive Insights Report](reports/executive_insights_report.md)
- [Architecture & Methodological Decisions](docs/architecture.md)
- [Power BI Dashboard Design Guide](powerbi/dashboard_design_guide.md)
- [GitHub Upload Guide & Resume Bullets](docs/github_upload_guide.md)
