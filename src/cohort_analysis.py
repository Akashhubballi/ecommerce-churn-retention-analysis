"""Stage 5: Monthly Cohort Retention & Repeat Purchase Analysis.

Computes acquisition cohorts (YYYY-MM), month-offset retention rates (M0..M12+),
repeat-purchase inter-order gap statistics, and a cohort heatmap visualization.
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

from src.config import DATA_PROCESSED_DIR, FIGURES_DIR


def run_cohort_analysis(
    processed_dir: Path = DATA_PROCESSED_DIR,
    figures_dir: Path = FIGURES_DIR,
) -> dict:
    """Run monthly cohort retention analysis and export tables + heatmap."""
    figures_dir.mkdir(parents=True, exist_ok=True)

    fact = pd.read_csv(
        processed_dir / "fact_orders_analytical.csv",
        parse_dates=["order_purchase_timestamp"],
    )

    fact["order_month_dt"] = fact["order_purchase_timestamp"].dt.to_period("M").dt.to_timestamp()

    # Customer first delivered purchase month = cohort month
    first_purchase = (
        fact.groupby("customer_unique_id", as_index=False)["order_month_dt"]
        .min()
        .rename(columns={"order_month_dt": "cohort_month_dt"})
    )
    df = fact.merge(first_purchase, on="customer_unique_id", how="left")

    df["cohort_index"] = (
        (df["order_month_dt"].dt.year - df["cohort_month_dt"].dt.year) * 12
        + (df["order_month_dt"].dt.month - df["cohort_month_dt"].dt.month)
    )
    df["cohort_month"] = df["cohort_month_dt"].dt.strftime("%Y-%m")

    # Cohort retention aggregation
    cohort_agg = (
        df.groupby(["cohort_month", "cohort_index"], as_index=False)
        .agg(
            active_customers=("customer_unique_id", "nunique"),
            orders=("order_id", "count"),
            cohort_revenue=("order_revenue", "sum"),
        )
    )
    cohort_sizes = (
        cohort_agg[cohort_agg["cohort_index"] == 0][["cohort_month", "active_customers"]]
        .rename(columns={"active_customers": "cohort_size"})
    )
    cohort_long = cohort_agg.merge(cohort_sizes, on="cohort_month", how="left")
    cohort_long["retention_rate_pct"] = (
        cohort_long["active_customers"] / cohort_long["cohort_size"] * 100
    ).round(2)
    cohort_long["cohort_revenue"] = cohort_long["cohort_revenue"].round(2)
    cohort_long = cohort_long.sort_values(["cohort_month", "cohort_index"])
    cohort_long.to_csv(processed_dir / "cohort_retention_long.csv", index=False)

    # Pivoted matrices
    counts_matrix = cohort_long.pivot(
        index="cohort_month", columns="cohort_index", values="active_customers"
    )
    pct_matrix = cohort_long.pivot(
        index="cohort_month", columns="cohort_index", values="retention_rate_pct"
    )
    counts_matrix.to_csv(processed_dir / "cohort_counts_matrix.csv")
    pct_matrix.to_csv(processed_dir / "cohort_retention_matrix_pct.csv")

    # Inter-purchase time between 1st and 2nd delivered order (for repeat customers)
    sorted_orders = fact.sort_values(["customer_unique_id", "order_purchase_timestamp"]).copy()
    sorted_orders["order_seq"] = sorted_orders.groupby("customer_unique_id").cumcount() + 1
    first_two = sorted_orders[sorted_orders["order_seq"].isin([1, 2])].pivot(
        index="customer_unique_id", columns="order_seq", values="order_purchase_timestamp"
    )
    repeat_gaps = first_two.dropna(subset=[1, 2]).copy()
    repeat_gaps["days_to_second_order"] = (repeat_gaps[2] - repeat_gaps[1]).dt.total_seconds() / 86400.0
    # Exclude same-day multi-cart splits when measuring true repeat cadence, and also report all
    true_repeat_days = repeat_gaps[repeat_gaps["days_to_second_order"] >= 1]["days_to_second_order"]

    # Heatmap visualization: major cohorts (2017-01 to 2018-06), M1..M12 (drop M0=100% so color scale reveals true repeat gradient!)
    hm_data = pct_matrix.loc[
        (pct_matrix.index >= "2017-01") & (pct_matrix.index <= "2018-06"),
        [c for c in pct_matrix.columns if 1 <= c <= 12],
    ]
    fig, ax = plt.subplots(figsize=(13, 7))
    sns.heatmap(
        hm_data,
        annot=True,
        fmt=".2f",
        cmap="YlGnBu",
        linewidths=0.4,
        cbar_kws={"label": "Retention Rate (%)"},
        ax=ax,
    )
    ax.set_title(
        "Monthly Cohort Retention Matrix (Months +1 to +12, % of Acquisition Cohort)",
        fontsize=13,
        fontweight="bold",
        pad=12,
    )
    ax.set_xlabel("Months Since First Purchase (Cohort Index)")
    ax.set_ylabel("Acquisition Cohort Month")
    plt.tight_layout()
    plt.savefig(figures_dir / "04_cohort_retention_heatmap.png", dpi=300)
    plt.close(fig)

    # Weighted average retention for M1, M3, M6 across cohorts that had enough observation window
    m_summary = {}
    for m in (1, 2, 3, 6, 12):
        sub = cohort_long[cohort_long["cohort_index"] == m]
        if len(sub) > 0:
            # Also restrict to cohorts old enough to observe month m (already true since only observed cohorts appear, except tail zero-activity)
            m_summary[f"avg_m{m}_retention_pct"] = round(float(sub["retention_rate_pct"].mean()), 3)
            m_summary[f"weighted_m{m}_retention_pct"] = round(
                float(sub["active_customers"].sum() / sub["cohort_size"].sum() * 100), 3
            )

    summary = {
        "total_cohorts": int(pct_matrix.shape[0]),
        "largest_cohort": str(cohort_sizes.loc[cohort_sizes["cohort_size"].idxmax(), "cohort_month"]),
        "largest_cohort_size": int(cohort_sizes["cohort_size"].max()),
        "repeat_buyers_with_2plus_orders": int(len(repeat_gaps)),
        "median_days_to_2nd_order_all": round(float(repeat_gaps["days_to_second_order"].median()), 1),
        "median_days_to_2nd_order_1plus_day": round(float(true_repeat_days.median()), 1),
        "p75_days_to_2nd_order_1plus_day": round(float(true_repeat_days.quantile(0.75)), 1),
        "p90_days_to_2nd_order_1plus_day": round(float(true_repeat_days.quantile(0.90)), 1),
        **m_summary,
    }
    with open(processed_dir / "cohort_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    return summary


if __name__ == "__main__":
    print(json.dumps(run_cohort_analysis(), indent=2))
