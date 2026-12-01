"""Stage 7: Customer Churn Analysis & Root-Cause Profiling.

Labels all customers as Active (<=90d), At-Risk (91-180d), or Churned (>180d),
and evaluates churn drivers (review scores, delivery delays, payment method,
initial order category) on mature cohorts (tenure >= 180 days before snapshot)
to eliminate right-censoring bias.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "mpl_cache"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.config import (
    AT_RISK_INACTIVITY_DAYS,
    CHURN_INACTIVITY_DAYS,
    DATA_PROCESSED_DIR,
    FIGURES_DIR,
)


def run_churn_analysis(
    processed_dir: Path = DATA_PROCESSED_DIR,
    figures_dir: Path = FIGURES_DIR,
) -> dict:
    """Compute churn status, revenue at risk, and mature-cohort churn drivers."""
    figures_dir.mkdir(parents=True, exist_ok=True)

    rfm = pd.read_csv(
        processed_dir / "customer_rfm_segments.csv",
        parse_dates=["first_order_ts", "last_order_ts"],
    )
    fact = pd.read_csv(
        processed_dir / "fact_orders_analytical.csv",
        parse_dates=["order_purchase_timestamp"],
    )
    snapshot_date = fact["order_purchase_timestamp"].max().normalize()

    # First-order attributes per customer (to test early-experience churn drivers)
    first_orders = (
        fact.sort_values(["customer_unique_id", "order_purchase_timestamp"])
        .drop_duplicates("customer_unique_id", keep="first")[
            [
                "customer_unique_id",
                "order_revenue",
                "delivery_delay_days",
                "is_late_delivery",
                "review_score",
                "primary_category",
                "primary_payment_type",
            ]
        ]
        .rename(
            columns={
                "order_revenue": "first_order_revenue",
                "delivery_delay_days": "first_order_delay_days",
                "is_late_delivery": "first_order_late",
                "review_score": "first_order_review_score",
                "primary_category": "first_order_category",
                "primary_payment_type": "first_order_payment_type",
            }
        )
    )

    cust = rfm.merge(first_orders, on="customer_unique_id", how="left")
    cust["days_since_first_order"] = (snapshot_date - cust["first_order_ts"].dt.normalize()).dt.days
    cust["churn_status"] = np.select(
        [
            cust["recency_days"] <= AT_RISK_INACTIVITY_DAYS,
            cust["recency_days"] <= CHURN_INACTIVITY_DAYS,
        ],
        ["Active", "At-Risk"],
        default="Churned",
    )
    cust["is_churned"] = (cust["churn_status"] == "Churned").astype(int)
    cust["is_one_time_buyer"] = (cust["frequency"] == 1).astype(int)
    cust.to_csv(processed_dir / "customer_churn_profile.csv", index=False)

    # Overall churn status summary
    status_summary = (
        cust.groupby("churn_status", as_index=False)
        .agg(
            customers=("customer_unique_id", "count"),
            total_revenue=("monetary", "sum"),
            avg_monetary=("monetary", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_recency_days=("recency_days", "mean"),
            avg_review_score=("avg_review_score", "mean"),
            late_order_customer_pct=("late_orders", lambda s: (s > 0).mean() * 100),
        )
    )
    status_summary["customer_share_pct"] = (
        status_summary["customers"] / status_summary["customers"].sum() * 100
    ).round(2)
    for col in ("total_revenue", "avg_monetary", "avg_frequency", "avg_recency_days", "avg_review_score", "late_order_customer_pct"):
        status_summary[col] = status_summary[col].round(2)
    status_summary.to_csv(processed_dir / "churn_status_summary.csv", index=False)

    # Mature-cohort churn analysis (customers acquired >= 180 days prior to snapshot)
    mature = cust[cust["days_since_first_order"] >= CHURN_INACTIVITY_DAYS].copy()
    mature["mature_churned_180d"] = (mature["recency_days"] > CHURN_INACTIVITY_DAYS).astype(int)

    # Driver 1: Churn rate by first-order review score
    rev_driver = (
        mature.dropna(subset=["first_order_review_score"])
        .groupby("first_order_review_score", as_index=False)
        .agg(
            customers=("customer_unique_id", "count"),
            repeat_rate_pct=("frequency", lambda s: (s >= 2).mean() * 100),
            churn_rate_pct=("mature_churned_180d", lambda s: s.mean() * 100),
            avg_ltv=("monetary", "mean"),
        )
    )
    for col in ("repeat_rate_pct", "churn_rate_pct", "avg_ltv"):
        rev_driver[col] = rev_driver[col].round(2)
    rev_driver.to_csv(processed_dir / "churn_by_first_review.csv", index=False)

    # Driver 2: Top 12 initial categories by customer count & repeat/churn rate
    cat_driver = (
        mature.groupby("first_order_category", as_index=False)
        .agg(
            customers=("customer_unique_id", "count"),
            repeat_rate_pct=("frequency", lambda s: (s >= 2).mean() * 100),
            churn_rate_pct=("mature_churned_180d", lambda s: s.mean() * 100),
            avg_ltv=("monetary", "mean"),
        )
        .sort_values("customers", ascending=False)
    )
    for col in ("repeat_rate_pct", "churn_rate_pct", "avg_ltv"):
        cat_driver[col] = cat_driver[col].round(2)
    cat_driver.to_csv(processed_dir / "churn_by_first_category.csv", index=False)

    # Visualization: Recency Histogram + Churn Status Breakdown
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.2))
    sns.histplot(cust["recency_days"], bins=36, color="#1B365D", alpha=0.8, ax=ax1)
    ax1.axvline(AT_RISK_INACTIVITY_DAYS, color="#E67E22", linestyle="--", linewidth=2, label="90d At-Risk Cutoff")
    ax1.axvline(CHURN_INACTIVITY_DAYS, color="#C0392B", linestyle="--", linewidth=2, label="180d Churn Cutoff")
    ax1.set_title("Customer Inactivity (Recency) Distribution", fontsize=12, fontweight="bold")
    ax1.set_xlabel("Days Since Last Delivered Order")
    ax1.set_ylabel("Number of Customers")
    ax1.legend()

    order = ["Active", "At-Risk", "Churned"]
    st_plot = status_summary.set_index("churn_status").reindex(order).reset_index()
    colors = ["#008080", "#E67E22", "#C0392B"]
    bars = ax2.bar(st_plot["churn_status"], st_plot["customers"], color=colors)
    for bar, cnt, pct, rev in zip(bars, st_plot["customers"], st_plot["customer_share_pct"], st_plot["total_revenue"]):
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 900,
            f"{cnt:,} ({pct:.1f}%)\nR$ {rev/1e6:.2f}M",
            ha="center",
            va="bottom",
            fontsize=9.5,
        )
    ax2.set_title("Customer Lifecycle & Churn Status (180-Day Rule)", fontsize=12, fontweight="bold")
    ax2.set_ylabel("Unique Customers")
    ax2.set_ylim(0, st_plot["customers"].max() * 1.2)
    plt.tight_layout()
    plt.savefig(figures_dir / "06_churn_recency_and_lifecycle_split.png", dpi=300)
    plt.close(fig)

    summary = {
        "churn_threshold_days": CHURN_INACTIVITY_DAYS,
        "at_risk_threshold_days": AT_RISK_INACTIVITY_DAYS,
        "total_customers": int(len(cust)),
        "status_breakdown": status_summary.to_dict("records"),
        "mature_cohort_customers_180d_plus": int(len(mature)),
        "mature_cohort_churn_rate_pct": round(float(mature["mature_churned_180d"].mean() * 100), 2),
        "mature_churn_by_review": rev_driver.to_dict("records"),
    }
    with open(processed_dir / "churn_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    return summary


if __name__ == "__main__":
    print(json.dumps(run_churn_analysis(), indent=2))
