"""Stage 3: Exploratory Data Analysis (EDA).

Analyzes monthly revenue & order trends, customer purchasing frequency,
top product categories, payment method mix, and geographic revenue concentration.
Generates summary CSVs in data/processed/ and charts in reports/figures/.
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

sns.set_theme(style="whitegrid", context="notebook")
PALETTE = ["#1B365D", "#008080", "#E67E22", "#C0392B", "#7F8C8D"]


def run_eda(
    processed_dir: Path = DATA_PROCESSED_DIR,
    figures_dir: Path = FIGURES_DIR,
) -> dict:
    """Compute EDA metrics and save visualizations."""
    figures_dir.mkdir(parents=True, exist_ok=True)

    fact = pd.read_csv(
        processed_dir / "fact_orders_analytical.csv",
        parse_dates=["order_purchase_timestamp", "order_delivered_customer_date"],
    )
    items = pd.read_csv(processed_dir / "order_items_clean.csv")
    products = pd.read_csv(processed_dir / "products_clean.csv")
    orders_all = pd.read_csv(processed_dir / "orders_all_clean.csv")

    # 1. Monthly sales & active customer trend (exclude sparse 2016-09/2016-12 tail in MoM chart annotation if needed, keep all in CSV)
    monthly = (
        fact.groupby("order_month", as_index=False)
        .agg(
            orders=("order_id", "count"),
            unique_customers=("customer_unique_id", "nunique"),
            revenue=("order_revenue", "sum"),
            aov=("order_revenue", "mean"),
            avg_review=("review_score", "mean"),
        )
        .sort_values("order_month")
    )
    monthly["mom_revenue_growth_pct"] = monthly["revenue"].pct_change() * 100
    monthly["revenue"] = monthly["revenue"].round(2)
    monthly["aov"] = monthly["aov"].round(2)
    monthly["avg_review"] = monthly["avg_review"].round(3)
    monthly["mom_revenue_growth_pct"] = monthly["mom_revenue_growth_pct"].round(2)
    monthly.to_csv(processed_dir / "eda_monthly_trends.csv", index=False)

    # 2. Customer purchasing behaviour (orders per unique customer)
    cust_orders = (
        fact.groupby("customer_unique_id", as_index=False)
        .agg(
            order_count=("order_id", "count"),
            total_spend=("order_revenue", "sum"),
            first_order=("order_purchase_timestamp", "min"),
            last_order=("order_purchase_timestamp", "max"),
        )
    )
    cust_orders["is_repeat_customer"] = cust_orders["order_count"] >= 2
    repeat_customers = int(cust_orders["is_repeat_customer"].sum())
    total_customers = int(len(cust_orders))
    repeat_rate_pct = round(repeat_customers / total_customers * 100, 2)

    order_freq_dist = (
        cust_orders["order_count"]
        .clip(upper=5)
        .value_counts()
        .sort_index()
        .rename_axis("order_count_bucket")
        .reset_index(name="customer_count")
    )
    order_freq_dist["pct_customers"] = (
        order_freq_dist["customer_count"] / total_customers * 100
    ).round(2)
    order_freq_dist.to_csv(processed_dir / "eda_customer_frequency_dist.csv", index=False)

    # 3. Product category performance (delivered orders only, for consistency with SQL)
    delivered_ids = set(fact["order_id"])
    deliv_items = items[items["order_id"].isin(delivered_ids)].merge(
        products[["product_id", "product_category_name_english"]],
        on="product_id",
        how="left",
    )
    deliv_items["product_category_name_english"] = deliv_items[
        "product_category_name_english"
    ].fillna("unknown")

    cat_perf = (
        deliv_items.groupby("product_category_name_english", as_index=False)
        .agg(
            items_sold=("order_item_id", "count"),
            orders=("order_id", "nunique"),
            product_revenue=("price", "sum"),
            total_gmv=("item_total_value", "sum"),
            avg_item_price=("price", "mean"),
        )
        .sort_values("product_revenue", ascending=False)
    )
    cat_perf["revenue_share_pct"] = (
        cat_perf["product_revenue"] / cat_perf["product_revenue"].sum() * 100
    ).round(2)
    cat_perf["product_revenue"] = cat_perf["product_revenue"].round(2)
    cat_perf["total_gmv"] = cat_perf["total_gmv"].round(2)
    cat_perf["avg_item_price"] = cat_perf["avg_item_price"].round(2)
    cat_perf.to_csv(processed_dir / "eda_category_performance.csv", index=False)

    # 4. Geographic performance by state
    state_perf = (
        fact.groupby("customer_state", as_index=False)
        .agg(
            orders=("order_id", "count"),
            unique_customers=("customer_unique_id", "nunique"),
            revenue=("order_revenue", "sum"),
            aov=("order_revenue", "mean"),
            late_delivery_rate_pct=("is_late_delivery", lambda s: s.mean() * 100),
            avg_review_score=("review_score", "mean"),
        )
        .sort_values("revenue", ascending=False)
    )
    state_perf["revenue_share_pct"] = (
        state_perf["revenue"] / state_perf["revenue"].sum() * 100
    ).round(2)
    for col in ("revenue", "aov", "late_delivery_rate_pct", "avg_review_score"):
        state_perf[col] = state_perf[col].round(2)
    state_perf.to_csv(processed_dir / "eda_state_performance.csv", index=False)

    # 5. Payment method mix
    pay_mix = (
        fact.groupby("primary_payment_type", as_index=False)
        .agg(
            orders=("order_id", "count"),
            revenue=("order_revenue", "sum"),
            aov=("order_revenue", "mean"),
            avg_installments=("payment_installments", "mean"),
        )
        .sort_values("revenue", ascending=False)
    )
    pay_mix["order_share_pct"] = (pay_mix["orders"] / pay_mix["orders"].sum() * 100).round(2)
    pay_mix["revenue"] = pay_mix["revenue"].round(2)
    pay_mix["aov"] = pay_mix["aov"].round(2)
    pay_mix["avg_installments"] = pay_mix["avg_installments"].round(2)
    pay_mix.to_csv(processed_dir / "eda_payment_mix.csv", index=False)

    # --- Charts ---
    # Chart 1: Monthly Revenue & Order Volume Trend
    plot_m = monthly[monthly["order_month"] >= "2017-01"].copy()
    fig, ax1 = plt.subplots(figsize=(12, 5.2))
    bars = ax1.bar(plot_m["order_month"], plot_m["revenue"] / 1e6, color="#1B365D", alpha=0.85, label="Monthly Revenue (R$ M)")
    ax1.set_ylabel("Revenue (R$ Millions)", color="#1B365D", fontweight="bold")
    ax1.set_xlabel("Order Month")
    ax1.tick_params(axis="x", rotation=45)
    ax1.yaxis.set_major_formatter(mtick.FormatStrFormatter("R$ %.2fM"))

    ax2 = ax1.twinx()
    ax2.plot(plot_m["order_month"], plot_m["orders"], color="#E67E22", marker="o", linewidth=2.4, label="Delivered Orders")
    ax2.set_ylabel("Delivered Orders", color="#E67E22", fontweight="bold")
    ax2.grid(False)

    plt.title("Olist Monthly Revenue & Order Volume Trend (2017-01 to 2018-08)", fontsize=13, fontweight="bold", pad=12)
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left")
    plt.tight_layout()
    plt.savefig(figures_dir / "01_monthly_revenue_orders_trend.png", dpi=300)
    plt.close(fig)

    # Chart 2: Top 12 Product Categories by Revenue + Customer Frequency
    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(14, 5.5))
    top_cats = cat_perf.head(12).iloc[::-1]
    ax_l.barh(top_cats["product_category_name_english"], top_cats["product_revenue"] / 1e3, color="#008080")
    ax_l.set_title("Top 12 Product Categories by Revenue", fontsize=12, fontweight="bold")
    ax_l.set_xlabel("Product Revenue (R$ Thousands)")
    ax_l.xaxis.set_major_formatter(mtick.FormatStrFormatter("R$ %.0fk"))

    labels_freq = [f"{int(b)}{'+' if b == 5 else ''} order{'s' if b > 1 else ''}" for b in order_freq_dist["order_count_bucket"]]
    bars_r = ax_r.bar(labels_freq, order_freq_dist["pct_customers"], color=["#C0392B", "#1B365D", "#008080", "#E67E22", "#7F8C8D"][:len(labels_freq)])
    for bar, cnt, pct in zip(bars_r, order_freq_dist["customer_count"], order_freq_dist["pct_customers"]):
        ax_r.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1.2, f"{pct:.1f}%\n({cnt:,})", ha="center", va="bottom", fontsize=9)
    ax_r.set_title("Customer Purchase Frequency Distribution", fontsize=12, fontweight="bold")
    ax_r.set_ylabel("% of Unique Customers")
    ax_r.set_ylim(0, 112)
    plt.tight_layout()
    plt.savefig(figures_dir / "02_top_categories_and_repeat_frequency.png", dpi=300)
    plt.close(fig)

    # Chart 3: Top 10 States Revenue & Payment Mix
    fig, (ax_s, ax_p) = plt.subplots(1, 2, figsize=(13, 5))
    top_states = state_perf.head(10).iloc[::-1]
    ax_s.barh(top_states["customer_state"], top_states["revenue"] / 1e6, color="#1B365D")
    ax_s.set_title("Top 10 Brazilian States by Revenue", fontsize=12, fontweight="bold")
    ax_s.set_xlabel("Revenue (R$ Millions)")
    ax_s.xaxis.set_major_formatter(mtick.FormatStrFormatter("R$ %.1fM"))

    ax_p.bar(pay_mix["primary_payment_type"], pay_mix["order_share_pct"], color="#E67E22")
    for i, (pct, aov) in enumerate(zip(pay_mix["order_share_pct"], pay_mix["aov"])):
        ax_p.text(i, pct + 1.5, f"{pct:.1f}%\n(AOV R${aov:.0f})", ha="center", fontsize=9)
    ax_p.set_title("Primary Payment Method Share & AOV", fontsize=12, fontweight="bold")
    ax_p.set_ylabel("% of Delivered Orders")
    ax_p.set_ylim(0, 90)
    plt.tight_layout()
    plt.savefig(figures_dir / "03_state_revenue_and_payment_mix.png", dpi=300)
    plt.close(fig)

    eda_summary = {
        "total_orders_all_statuses": int(len(orders_all)),
        "delivered_orders": int(len(fact)),
        "unique_delivered_customers": total_customers,
        "repeat_customers_2plus_orders": repeat_customers,
        "one_time_buyers": total_customers - repeat_customers,
        "repeat_purchase_rate_pct": repeat_rate_pct,
        "total_revenue_brl": round(float(fact["order_revenue"].sum()), 2),
        "avg_order_value_brl": round(float(fact["order_revenue"].mean()), 2),
        "median_order_value_brl": round(float(fact["order_revenue"].median()), 2),
        "peak_month": str(monthly.loc[monthly["revenue"].idxmax(), "order_month"]),
        "peak_month_revenue_brl": round(float(monthly["revenue"].max()), 2),
        "top_3_categories": cat_perf.head(3)[["product_category_name_english", "product_revenue", "revenue_share_pct"]].to_dict("records"),
        "top_3_states": state_perf.head(3)[["customer_state", "revenue", "revenue_share_pct"]].to_dict("records"),
    }
    with open(processed_dir / "eda_summary.json", "w", encoding="utf-8") as f:
        json.dump(eda_summary, f, indent=2)

    return eda_summary


if __name__ == "__main__":
    print(json.dumps(run_eda(), indent=2))
