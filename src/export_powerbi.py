"""Stage 9a: Export Star-Schema tables to data/powerbi_exports/ for Power BI Desktop."""

from __future__ import annotations

from pathlib import Path
import pandas as pd

from src.config import DATA_PROCESSED_DIR, POWERBI_EXPORT_DIR
from src.delivery_review_analysis import assign_delay_bucket


def export_powerbi_star_schema(
    processed_dir: Path = DATA_PROCESSED_DIR,
    export_dir: Path = POWERBI_EXPORT_DIR,
) -> dict[str, int]:
    """Generate clean dimension, fact, and pre-aggregated tables for Power BI."""
    export_dir.mkdir(parents=True, exist_ok=True)

    fact = pd.read_csv(
        processed_dir / "fact_orders_analytical.csv",
        parse_dates=["order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"],
    )
    cust_profile = pd.read_csv(
        processed_dir / "customer_churn_profile.csv",
        parse_dates=["first_order_ts", "last_order_ts"],
    )

    # 1. dim_customers (1 row per customer_unique_id)
    dim_customers = cust_profile[
        [
            "customer_unique_id",
            "customer_state",
            "first_order_ts",
            "last_order_ts",
            "recency_days",
            "frequency",
            "monetary",
            "avg_order_value",
            "r_score",
            "f_score",
            "m_score",
            "rfm_code",
            "rfm_total_score",
            "rfm_segment",
            "churn_status",
            "is_churned",
            "is_one_time_buyer",
            "first_order_category",
            "first_order_payment_type",
            "first_order_delay_days",
            "first_order_late",
            "first_order_review_score",
        ]
    ].copy()
    dim_customers["cohort_month"] = dim_customers["first_order_ts"].dt.strftime("%Y-%m")
    dim_customers.to_csv(export_dir / "dim_customers.csv", index=False)

    # 2. fact_orders (1 row per delivered order, linked to dim_customers & dim_date)
    fact_orders = fact[
        [
            "order_id",
            "customer_unique_id",
            "order_purchase_timestamp",
            "order_month",
            "primary_category",
            "primary_payment_type",
            "payment_installments",
            "item_count",
            "items_subtotal",
            "freight_total",
            "order_revenue",
            "actual_delivery_days",
            "estimated_delivery_days",
            "delivery_delay_days",
            "is_late_delivery",
            "review_score",
            "has_review_comment",
        ]
    ].copy()
    fact_orders["order_date"] = fact_orders["order_purchase_timestamp"].dt.date
    fact_orders["delay_bucket"] = assign_delay_bucket(fact_orders["delivery_delay_days"])
    fact_orders.to_csv(export_dir / "fact_orders.csv", index=False)

    # 3. dim_date (Calendar dimension covering full order date span)
    min_date = fact["order_purchase_timestamp"].min().normalize()
    max_date = fact["order_purchase_timestamp"].max().normalize()
    dates = pd.date_range(min_date, max_date, freq="D")
    dim_date = pd.DataFrame(
        {
            "date": dates.date,
            "year": dates.year,
            "quarter": "Q" + dates.quarter.astype(str),
            "year_quarter": dates.year.astype(str) + "-Q" + dates.quarter.astype(str),
            "month_num": dates.month,
            "month_name": dates.strftime("%b"),
            "year_month": dates.strftime("%Y-%m"),
            "day_of_week": dates.dayofweek + 1,
            "day_name": dates.strftime("%a"),
            "is_weekend": (dates.dayofweek >= 5).astype(int),
        }
    )
    dim_date.to_csv(export_dir / "dim_date.csv", index=False)

    # 4. Pre-computed analytical tables for fast Matrix / Heatmap visuals
    cohort_long = pd.read_csv(processed_dir / "cohort_retention_long.csv")
    cohort_long.to_csv(export_dir / "fact_cohort_retention.csv", index=False)

    deliv_summary = pd.read_csv(processed_dir / "delivery_delay_review_summary.csv")
    deliv_summary.to_csv(export_dir / "agg_delivery_delay_summary.csv", index=False)

    first_deliv = pd.read_csv(processed_dir / "first_order_delay_retention.csv")
    first_deliv.to_csv(export_dir / "agg_first_order_delay_retention.csv", index=False)

    return {
        "dim_customers": len(dim_customers),
        "fact_orders": len(fact_orders),
        "dim_date": len(dim_date),
        "fact_cohort_retention": len(cohort_long),
        "agg_delivery_delay_summary": len(deliv_summary),
        "agg_first_order_delay_retention": len(first_deliv),
    }


if __name__ == "__main__":
    print(export_powerbi_star_schema())
