"""End-to-end orchestrator for the E-Commerce Customer Retention & Churn Analysis project."""

from __future__ import annotations

from src.churn_analysis import run_churn_analysis
from src.cohort_analysis import run_cohort_analysis
from src.data_cleaning import run_cleaning
from src.delivery_review_analysis import run_delivery_review_analysis
from src.download_data import verify_raw_files
from src.eda_analysis import run_eda
from src.export_powerbi import export_powerbi_star_schema
from src.rfm_segmentation import run_rfm_segmentation
from src.verify_python_sql_consistency import verify_all


def main() -> None:
    print("=== Stage 1: Verifying Raw Datasets ===")
    verify_raw_files()

    print("\n=== Stage 2: Data Cleaning & Validation ===")
    clean_audit = run_cleaning()
    print(f"Cleaned fact_orders: {clean_audit['fact_orders']['rows']:,} orders | {clean_audit['fact_orders']['unique_customers']:,} unique customers")

    print("\n=== Stage 3: Exploratory Data Analysis ===")
    eda = run_eda()
    print(f"Revenue: R$ {eda['total_revenue_brl']:,.2f} | Repeat Rate: {eda['repeat_purchase_rate_pct']}%")

    print("\n=== Stage 5: Cohort Retention Analysis ===")
    cohorts = run_cohort_analysis()
    print(f"Cohorts: {cohorts['total_cohorts']} | Median days to 2nd order (1d+): {cohorts['median_days_to_2nd_order_1plus_day']}d")

    print("\n=== Stage 6: RFM Segmentation ===")
    rfm = run_rfm_segmentation()
    print(f"RFM customers scored: {rfm['total_customers_scored']:,}")

    print("\n=== Stage 7: Churn Analysis ===")
    churn = run_churn_analysis()
    print(f"Mature cohort (180d+) churn rate: {churn['mature_cohort_churn_rate_pct']}%")

    print("\n=== Stage 8: Delivery & Review Impact Analysis ===")
    deliv = run_delivery_review_analysis()
    print(f"Late delivery rate: {deliv['overall_late_delivery_rate_pct']}% | r(delay, review) = {deliv['pearson_delay_vs_review']}")

    print("\n=== Stage 4 Verification: Python vs SQL Parity Check ===")
    verify_all()

    print("\n=== Stage 9: Power BI Star Schema Export ===")
    exports = export_powerbi_star_schema()
    print("Exported Power BI tables:", exports)


if __name__ == "__main__":
    main()
