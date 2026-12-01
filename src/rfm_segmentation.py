"""Stage 6: RFM (Recency, Frequency, Monetary) Customer Segmentation.

Uses a deterministic NTILE(5) implementation for R and M plus domain-calibrated
Frequency tiers (handling Olist's ~97% single-order skew) so Python and MySQL 8.0
produce 100% identical customer-level scores and segments.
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
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
import seaborn as sns

from src.config import DATA_PROCESSED_DIR, FIGURES_DIR


def sql_ntile(series_order_df: pd.DataFrame, sort_cols: list[str], ascending: list[bool], k: int = 5) -> pd.Series:
    """Exact replica of SQL NTILE(k) OVER (ORDER BY ...) for 100% Python-SQL parity."""
    ordered = series_order_df.sort_values(by=sort_cols, ascending=ascending, kind="mergesort")
    n = len(ordered)
    base, rem = divmod(n, k)
    buckets = np.empty(n, dtype=int)
    idx = 0
    for b in range(1, k + 1):
        size = base + (1 if b <= rem else 0)
        buckets[idx : idx + size] = b
        idx += size
    return pd.Series(buckets, index=ordered.index).reindex(series_order_df.index)


def assign_rfm_segment(df: pd.DataFrame) -> pd.Series:
    """Map (R_score, F_score, M_score) into mutually exclusive business segments."""
    r = df["r_score"]
    f = df["f_score"]
    m = df["m_score"]

    conditions = [
        (r >= 4) & (f >= 3) & (m >= 4),
        (r >= 3) & (f >= 3),
        (r <= 2) & ((f >= 3) | (m >= 4)),
        (r >= 4) & (f == 1) & (m >= 3),
        (r >= 4) & (f == 1) & (m < 3),
        (r == 3) & (m >= 3),
        (r == 3) & (m < 3),
    ]
    choices = [
        "Champions",
        "Loyal Customers",
        "At Risk (High-Value)",
        "Potential Loyalists",
        "Promising New",
        "Needs Attention",
        "About to Sleep",
    ]
    return pd.Series(np.select(conditions, choices, default="Hibernating / Lost"), index=df.index)


def run_rfm_segmentation(
    processed_dir: Path = DATA_PROCESSED_DIR,
    figures_dir: Path = FIGURES_DIR,
) -> dict:
    """Compute customer-level RFM metrics, scores, segments, and summary charts."""
    figures_dir.mkdir(parents=True, exist_ok=True)

    fact = pd.read_csv(
        processed_dir / "fact_orders_analytical.csv",
        parse_dates=["order_purchase_timestamp"],
    )
    snapshot_ts = fact["order_purchase_timestamp"].max()
    snapshot_date = snapshot_ts.normalize()

    # Customer-level RFM aggregation
    cust = (
        fact.groupby("customer_unique_id", as_index=False)
        .agg(
            first_order_ts=("order_purchase_timestamp", "min"),
            last_order_ts=("order_purchase_timestamp", "max"),
            frequency=("order_id", "count"),
            monetary=("order_revenue", "sum"),
            avg_order_value=("order_revenue", "mean"),
            avg_review_score=("review_score", "mean"),
            late_orders=("is_late_delivery", "sum"),
            customer_state=("customer_state", "first"),
        )
    )
    cust["monetary"] = cust["monetary"].round(2)
    cust["avg_order_value"] = cust["avg_order_value"].round(2)
    cust["recency_days"] = (snapshot_date - cust["last_order_ts"].dt.normalize()).dt.days
    cust["tenure_days"] = (cust["last_order_ts"].dt.normalize() - cust["first_order_ts"].dt.normalize()).dt.days

    # R: Higher recency_days -> lower score (5 = most recent, 1 = oldest)
    cust["r_score"] = sql_ntile(
        cust, sort_cols=["recency_days", "customer_unique_id"], ascending=[False, True], k=5
    )

    # F: Domain-calibrated tiers to handle 97% 1-order skew cleanly
    cust["f_score"] = np.select(
        [cust["frequency"] == 1, cust["frequency"] == 2, cust["frequency"] == 3],
        [1, 3, 4],
        default=5,
    )

    # M: Higher monetary -> higher score (5 = top spenders)
    cust["m_score"] = sql_ntile(
        cust, sort_cols=["monetary", "customer_unique_id"], ascending=[True, True], k=5
    )

    cust["rfm_code"] = (
        cust["r_score"].astype(str) + cust["f_score"].astype(str) + cust["m_score"].astype(str)
    )
    cust["rfm_total_score"] = cust["r_score"] + cust["f_score"] + cust["m_score"]
    cust["rfm_segment"] = assign_rfm_segment(cust)
    cust.to_csv(processed_dir / "customer_rfm_segments.csv", index=False)

    # Segment summary
    seg_summary = (
        cust.groupby("rfm_segment", as_index=False)
        .agg(
            customer_count=("customer_unique_id", "count"),
            total_revenue=("monetary", "sum"),
            avg_recency_days=("recency_days", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_monetary=("monetary", "mean"),
            avg_review_score=("avg_review_score", "mean"),
        )
        .sort_values("total_revenue", ascending=False)
    )
    seg_summary["customer_share_pct"] = (
        seg_summary["customer_count"] / seg_summary["customer_count"].sum() * 100
    ).round(2)
    seg_summary["revenue_share_pct"] = (
        seg_summary["total_revenue"] / seg_summary["total_revenue"].sum() * 100
    ).round(2)
    for col in ("total_revenue", "avg_recency_days", "avg_frequency", "avg_monetary", "avg_review_score"):
        seg_summary[col] = seg_summary[col].round(2)
    seg_summary.to_csv(processed_dir / "rfm_segment_summary.csv", index=False)

    # Visualization: Customer Share vs Revenue Share by RFM Segment
    plot_df = seg_summary.sort_values("total_revenue", ascending=True)
    y = np.arange(len(plot_df))
    height = 0.38

    fig, ax = plt.subplots(figsize=(12, 6))
    ax.barh(y + height / 2, plot_df["customer_share_pct"], height, label="% of Customers", color="#1B365D")
    ax.barh(y - height / 2, plot_df["revenue_share_pct"], height, label="% of Revenue", color="#008080")
    ax.set_yticks(y)
    ax.set_yticklabels(plot_df["rfm_segment"])
    ax.set_xlabel("Share (%)")
    ax.set_title("RFM Customer Segments: Customer Share vs. Revenue Share", fontsize=13, fontweight="bold")
    ax.legend(loc="lower right")
    for i, (cs, rs) in enumerate(zip(plot_df["customer_share_pct"], plot_df["revenue_share_pct"])):
        ax.text(cs + 0.4, i + height / 2, f"{cs:.1f}%", va="center", fontsize=8.5)
        ax.text(rs + 0.4, i - height / 2, f"{rs:.1f}%", va="center", fontsize=8.5)
    ax.set_xlim(0, max(plot_df["customer_share_pct"].max(), plot_df["revenue_share_pct"].max()) + 8)
    plt.tight_layout()
    plt.savefig(figures_dir / "05_rfm_segment_distribution.png", dpi=300)
    plt.close(fig)

    summary = {
        "snapshot_date": str(snapshot_date.date()),
        "total_customers_scored": int(len(cust)),
        "segments": seg_summary.to_dict("records"),
    }
    with open(processed_dir / "rfm_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    return summary


if __name__ == "__main__":
    print(json.dumps(run_rfm_segmentation(), indent=2))
