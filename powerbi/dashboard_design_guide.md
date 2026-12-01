# Power BI Interactive Dashboard Design Guide

## 1. Data Model (Star Schema)

Import the 6 CSV files from `data/powerbi_exports/` using **Get Data -> Text/CSV**:

| Table | Role | Grain | Primary / Foreign Key |
| :--- | :--- | :--- | :--- |
| `dim_customers` | Dimension | 1 row per `customer_unique_id` | PK: `customer_unique_id` |
| `dim_date` | Dimension | 1 row per calendar day | PK: `date` (mark as Date Table) |
| `fact_orders` | Fact | 1 row per delivered order | PK: `order_id`, FK: `customer_unique_id`, `order_date` |
| `fact_cohort_retention` | Analytical Fact | 1 row per `(cohort_month, cohort_index)` | Standalone / linked on `cohort_month` |
| `agg_delivery_delay_summary` | Aggregated Table | 1 row per `delay_bucket` | Standalone for SLA Matrix |
| `agg_first_order_delay_retention` | Aggregated Table | 1 row per `first_delay_bucket` | Standalone for Mature Retention Lift |

### Relationships (Model View)
- `dim_customers[customer_unique_id]` **(1)** $\rightarrow$ `fact_orders[customer_unique_id]` **(*)** (Single filter direction)
- `dim_date[date]` **(1)** $\rightarrow$ `fact_orders[order_date]` **(*)** (Single filter direction)

> [!TIP]
> After importing `dim_date`, go to **Table tools -> Mark as date table** and select `dim_date[date]`. This enables Time Intelligence DAX functions like `DATEADD` in `[MoM Revenue Growth %]`.

---

## 2. Dashboard Architecture (4-Page Executive Report)

### Page 1: Executive Retention & Revenue Overview
- **Top KPI Cards (Row 1)**:
  - `Total Revenue` (R$ 15.42M)
  - `Total Delivered Orders` (96,470)
  - `Unique Customers` (93,350)
  - `Repeat Purchase Rate %` (3.00%)
  - `Customer Churn Rate %` (59.06%)
- **Main Visuals**:
  - **Line & Clustered Column Chart**: `dim_date[year_month]` on X-axis, `[Total Revenue]` as columns, `[Total Delivered Orders]` as line.
  - **Donut / Horizontal Bar**: `dim_customers[churn_status]` (`Active`, `At-Risk`, `Churned`) showing customer share & total spend.
  - **Filled Map / Horizontal Bar**: `dim_customers[customer_state]` by `[Total Revenue]` and `[Late Delivery Rate %]` tooltip.
  - **Top 10 Horizontal Bar**: `fact_orders[primary_category]` by `[Total Revenue]`.
- **Global Slicers**: `dim_date[year]`, `dim_customers[customer_state]`, `fact_orders[primary_payment_type]`.

### Page 2: Monthly Cohort Retention Analysis
- **KPI Cards**: `Largest Cohort (2017-11: 7,059)`, `Avg M1 Weighted Retention (0.48%)`, `Median Days to 2nd Order (76.8d)`.
- **Main Visual (Cohort Heatmap Matrix)**:
  - **Matrix Visual** using `fact_cohort_retention`:
    - Rows: `cohort_month` (filter `cohort_month >= "2017-01"`)
    - Columns: `cohort_index` (filter `1` to `12` so M0=100% does not wash out the color gradient!)
    - Values: `[Cohort Retention Rate %]`
    - **Conditional Formatting**: Background color gradient (`#F7FBFF` $\rightarrow$ `#08519C`).
- **Supporting Visual**: Line chart of `[Cohort Retention Rate %]` by `cohort_index` (`1..12`) comparing top holiday cohorts (`2017-11`) vs non-holiday cohorts (`2017-06`).

### Page 3: RFM Segmentation & Churn Risk
- **KPI Cards**: `Champions (983)`, `Potential Loyalists (21,827)`, `Revenue at Risk (R$ 6.86M across At Risk High-Value + Needs Attention)`.
- **Main Visuals**:
  - **Treemap**: `dim_customers[rfm_segment]` sized by `SUM(dim_customers[monetary])`, color-coded by segment priority.
  - **Clustered Bar Chart**: `rfm_segment` comparing `[Unique Customers]` vs `[Total Revenue]` share.
  - **Scatter Plot**: X-axis = `Average of recency_days`, Y-axis = `Average of monetary`, Bubble Size = `Unique Customers`, Legend = `rfm_segment`.
  - **Actionable Win-Back Table**: Top `At Risk (High-Value)` customers sorted by `monetary DESC` (`customer_unique_id`, `customer_state`, `recency_days`, `frequency`, `monetary`, `first_order_review_score`) with CSV export enabled for CRM campaigns.

### Page 4: Delivery SLA & Review Impact on Retention
- **KPI Cards**: `Overall Late Delivery Rate (6.77%)`, `Avg Review Score (4.09 ★)`, `Mature Repeat Rate On-Time (4.04%)` vs `Late (3.11%)`.
- **Main Visuals**:
  - **Combo Chart (Bar + Line)**: `agg_delivery_delay_summary[delay_bucket]` on X-axis, `avg_review_score` as bars, `pct_1_star` as line.
  - **Line / Column Chart**: `agg_first_order_delay_retention[first_delay_bucket]` showing `repeat_rate_pct` dropping from `4.07%` (Early) to `2.65%` (Severely Late 15d+).
  - **State SLA Scatter Plot**: `dim_customers[customer_state]` plotting `[Late Delivery Rate %]` (X) vs `[Avg Review Score]` (Y) to isolate regional logistics bottlenecks (e.g., RJ, BA, AL, CE).

---

## 3. Recommended Color Palette
- **Primary Navy**: `#1B365D` (Core revenue / structural metrics)
- **Retention Teal**: `#008080` (Active / Champions / On-time)
- **Warning Amber**: `#E67E22` (At-Risk / Moderate delay)
- **Alert Crimson**: `#C0392B` (Churned / Severely late / 1-star reviews)
- **Neutral Slate**: `#7F8C8D` (Background / Hibernating)
