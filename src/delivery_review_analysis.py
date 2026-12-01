"""Stage 8: Delivery Delay, Review Score & Repeat Purchase Impact Analysis.

Examines how shipping delays degrade customer review scores and reduce
repeat-purchase conversion (evaluated on mature cohorts to prevent censoring bias).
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

from src.config import CHURN_INACTIVITY_DAYS, DATA_PROCESSED_DIR, FIGURES_DIR

DELAY_BUCKET_ORDER = [
    "1. Early (>3d early)",
    "2. On Time (-3d to 0d)",
    "3. Slightly Late (1-5d)",
    "4. Moderately Late (6-14d)",
    "5. Severely Late (15d+)",
]


def assign_delay_bucket(delay_days: pd.Series) -> pd.Series:
    """Categorize delivery_delay_days into ordered operational SLA buckets."""
    conditions = [
        delay_days < -3,
        (delay_days >= -3) & (delay_days <= 0),
        (delay_days >= 1) & (delay_days <= 5),
        (delay_days >= 6) & (delay_days <= 14),
        delay_days >= 15,
    ]
    return pd.Series(
        np.select(conditions, DELAY_BUCKET_ORDER, default="Unknown"),
        index=delay_days.index,
    )


def run_delivery_review_analysis(
    processed_dir: Path = DATA_PROCESSED_DIR,
    figures_dir: Path = FIGURES_DIR,
) -> dict:
    """Analyze delivery delay -> review score -> repeat purchase conversion."""
    figures_dir.mkdir(parents=True, exist_ok=True)

    fact = pd.read_csv(
        processed_dir / "fact_orders_analytical.csv",
        parse_dates=["order_purchase_timestamp"],
    )
    cust = pd.read_csv(
        processed_dir / "customer_churn_profile.csv",
        parse_dates=["first_order_ts", "last_order_ts"],
    )

    # 1. Order-level delivery delay vs review score
    fact["delay_bucket"] = assign_delay_bucket(fact["delivery_delay_days"])
    order_deliv = fact.dropna(subset=["review_score"]).copy()
    order_deliv["is_1_star"] = (order_deliv["review_score"] == 1).astype(int)
    order_deliv["is_5_star"] = (order_deliv["review_score"] == 5).astype(int)

    delay_review_summary = (
        order_deliv.groupby("delay_bucket", as_index=False)
        .agg(
            orders=("order_id", "count"),
            avg_actual_delivery_days=("actual_delivery_days", "mean"),
            avg_review_score=("review_score", "mean"),
            pct_1_star=("is_1_star", lambda s: s.mean() * 100),
            pct_5_star=("is_5_star", lambda s: s.mean() * 100),
        )
    )
    delay_review_summary["order_share_pct"] = (
        delay_review_summary["orders"] / delay_review_summary["orders"].sum() * 100
    ).round(2)
    for col in ("avg_actual_delivery_days", "avg_review_score", "pct_1_star", "pct_5_star"):
        delay_review_summary[col] = delay_review_summary[col].round(2)
    delay_review_summary = delay_review_summary.sort_values("delay_bucket")
    delay_review_summary.to_csv(processed_dir / "delivery_delay_review_summary.csv", index=False)

    # Correlations
    pearson_r = round(float(order_deliv["delivery_delay_days"].corr(order_deliv["review_score"], method="pearson")), 4)
    spearman_r = round(float(order_deliv["delivery_delay_days"].corr(order_deliv["review_score"], method="spearman")), 4)

    # 2. First-order delivery experience vs repeat purchase rate (mature cohorts >=180d + all customers)
    cust["first_delay_bucket"] = assign_delay_bucket(cust["first_order_delay_days"])
    mature = cust[cust["days_since_first_order"] >= CHURN_INACTIVITY_DAYS].copy()

    first_delay_retention = (
        mature.groupby("first_delay_bucket", as_index=False)
        .agg(
            mature_customers=("customer_unique_id", "count"),
            repeat_customers=("frequency", lambda s: (s >= 2).sum()),
            repeat_rate_pct=("frequency", lambda s: (s >= 2).mean() * 100),
            avg_first_review=("first_order_review_score", "mean"),
            avg_ltv=("monetary", "mean"),
        )
        .sort_values("first_delay_bucket")
    )
    for col in ("repeat_rate_pct", "avg_first_review", "avg_ltv"):
        first_delay_retention[col] = first_delay_retention[col].round(2)
    first_delay_retention.to_csv(processed_dir / "first_order_delay_retention.csv", index=False)

    # On-time vs Late summary on mature cohort
    ontime_vs_late = (
        mature.groupby("first_order_late", as_index=False)
        .agg(
            customers=("customer_unique_id", "count"),
            repeat_rate_pct=("frequency", lambda s: (s >= 2).mean() * 100),
            avg_first_review=("first_order_review_score", "mean"),
            avg_ltv=("monetary", "mean"),
        )
    )
    for col in ("repeat_rate_pct", "avg_first_review", "avg_ltv"):
        ontime_vs_late[col] = ontime_vs_late[col].round(2)

    # Visualization: Delivery Delay vs Avg Review Score & 1-Star Rate + First-Order Delay vs Repeat Rate
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5))
    short_labels = ["Early\n(>3d)", "On Time\n(-3..0d)", "Slightly Late\n(1-5d)", "Mod. Late\n(6-14d)", "Sev. Late\n(15d+)"]

    bars = ax1.bar(short_labels, delay_review_summary["avg_review_score"], color=["#008080", "#1B365D", "#F39C12", "#E67E22", "#C0392B"])
    for bar, score, p1 in zip(bars, delay_review_summary["avg_review_score"], delay_review_summary["pct_1_star"]):
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.08, f"{score:.2f} / 5\n({p1:.1f}% 1-star)", ha="center", va="bottom", fontsize=8.5)
    ax1.set_title("Delivery Delay vs. Customer Review Score", fontsize=12, fontweight="bold")
    ax1.set_ylabel("Average Review Score (1-5)")
    ax1.set_ylim(0, 5.3)

    ax2.plot(
        short_labels,
        first_delay_retention["repeat_rate_pct"],
        marker="o",
        linewidth=2.5,
        color="#1B365D",
        label="Mature Repeat Rate (%)",
    )
    for x_i, (rr, cnt) in enumerate(zip(first_delay_retention["repeat_rate_pct"], first_delay_retention["mature_customers"])):
        ax2.text(x_i, rr + 0.15, f"{rr:.2f}%\n(n={cnt:,})", ha="center", fontsize=8.5)
    ax2.set_title("First-Order Delivery Delay vs. Repeat Purchase Rate (Mature Cohort)", fontsize=12, fontweight="bold")
    ax2.set_ylabel("Repeat Purchase Rate (%)")
    ax2.set_ylim(0, first_delay_retention["repeat_rate_pct"].max() + 1.2)
    plt.tight_layout()
    plt.savefig(figures_dir / "07_delivery_delay_review_and_repeat_impact.png", dpi=300)
    plt.close(fig)

    overall_late_rate_pct = round(float(fact["is_late_delivery"].mean() * 100), 2)
    summary = {
        "overall_late_delivery_rate_pct": overall_late_rate_pct,
        "pearson_delay_vs_review": pearson_r,
        "spearman_delay_vs_review": spearman_r,
        "delay_bucket_review_impact": delay_review_summary.to_dict("records"),
        "mature_first_delay_retention": first_delay_retention.to_dict("records"),
        "mature_ontime_vs_late": ontime_vs_late.to_dict("records"),
    }
    with open(processed_dir / "delivery_review_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    return summary


if __name__ == "__main__":
    print(json.dumps(run_delivery_review_analysis(), indent=2))
