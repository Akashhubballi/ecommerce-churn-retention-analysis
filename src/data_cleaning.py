"""Stage 2: Data Cleaning & Validation for the Olist E-Commerce dataset.

Produces cleaned tables in data/processed/ and a structured cleaning audit JSON
so downstream Python scripts, Jupyter notebooks, and MySQL tables stay 100% consistent.
"""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd

from src.config import DATA_PROCESSED_DIR, DATA_RAW_DIR, RAW_FILES

# Categories present in olist_products_dataset that are missing in the official translation CSV
EXTRA_CATEGORY_TRANSLATIONS = {
    "pc_gamer": "pc_gamer",
    "portateis_cozinha_e_preparadores_de_alimentos": "small_kitchen_appliances",
    "unknown": "unknown",
}


def load_raw_tables(raw_dir: Path = DATA_RAW_DIR) -> dict[str, pd.DataFrame]:
    """Load all 7 raw Olist CSV files with safe string types for IDs and zip codes."""
    return {
        "orders": pd.read_csv(raw_dir / RAW_FILES["orders"]),
        "customers": pd.read_csv(
            raw_dir / RAW_FILES["customers"],
            dtype={"customer_zip_code_prefix": str},
        ),
        "order_items": pd.read_csv(raw_dir / RAW_FILES["order_items"]),
        "order_payments": pd.read_csv(raw_dir / RAW_FILES["order_payments"]),
        "order_reviews": pd.read_csv(raw_dir / RAW_FILES["order_reviews"]),
        "products": pd.read_csv(raw_dir / RAW_FILES["products"]),
        "category_translation": pd.read_csv(raw_dir / RAW_FILES["category_translation"]),
    }


def clean_customers(df: pd.DataFrame, audit: dict) -> pd.DataFrame:
    """Clean customer table: deduplicate, standardize text casing, and pad zip prefixes."""
    raw_rows = len(df)
    df = df.drop_duplicates(subset=["customer_id"]).copy()
    df["customer_zip_code_prefix"] = (
        df["customer_zip_code_prefix"].fillna("").astype(str).str.strip().str.zfill(5)
    )
    df["customer_city"] = df["customer_city"].fillna("unknown").astype(str).str.strip().str.lower()
    df["customer_state"] = df["customer_state"].fillna("UN").astype(str).str.strip().str.upper()

    audit["customers"] = {
        "raw_rows": int(raw_rows),
        "clean_rows": int(len(df)),
        "unique_customer_ids": int(df["customer_id"].nunique()),
        "unique_customers_real": int(df["customer_unique_id"].nunique()),
        "nulls_after": df.isna().sum().to_dict(),
    }
    return df


def clean_orders(df: pd.DataFrame, audit: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Clean orders table, validate chronological timestamps, and derive delivery metrics.

    Returns:
        orders_all: All deduplicated orders with valid purchase timestamps (for status/funnel analysis).
        orders_delivered: Validated delivered orders for retention, RFM, churn, and delivery analysis.
    """
    raw_rows = len(df)
    df = df.drop_duplicates(subset=["order_id"]).copy()

    ts_cols = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]
    for col in ts_cols:
        df[col] = pd.to_datetime(df[col], errors="coerce")

    df["order_status"] = df["order_status"].astype(str).str.strip().str.lower()

    # Check chronological anomalies on delivered orders
    delivered_mask = df["order_status"] == "delivered"
    missing_deliv_ts = delivered_mask & df["order_delivered_customer_date"].isna()
    invalid_deliv_before_purchase = (
        delivered_mask
        & df["order_delivered_customer_date"].notna()
        & (df["order_delivered_customer_date"] < df["order_purchase_timestamp"])
    )
    invalid_carrier_before_purchase = (
        delivered_mask
        & df["order_delivered_carrier_date"].notna()
        & (df["order_delivered_carrier_date"] < df["order_purchase_timestamp"])
    )

    # For carrier-before-purchase anomalies where customer delivery is valid, nullify erroneous carrier ts
    df.loc[invalid_carrier_before_purchase, "order_delivered_carrier_date"] = pd.NaT

    # Calendar-day metrics (matches MySQL DATEDIFF(DATE(a), DATE(b)) exactly)
    purchase_date = df["order_purchase_timestamp"].dt.normalize()
    delivered_date = df["order_delivered_customer_date"].dt.normalize()
    estimated_date = df["order_estimated_delivery_date"].dt.normalize()

    df["actual_delivery_days"] = (delivered_date - purchase_date).dt.days
    df["estimated_delivery_days"] = (estimated_date - purchase_date).dt.days
    df["delivery_delay_days"] = (delivered_date - estimated_date).dt.days
    df["is_late_delivery"] = (df["delivery_delay_days"] > 0).astype("Int64")
    df["order_month"] = df["order_purchase_timestamp"].dt.to_period("M").astype(str)

    valid_delivered_mask = (
        delivered_mask
        & df["order_purchase_timestamp"].notna()
        & df["order_delivered_customer_date"].notna()
        & df["order_estimated_delivery_date"].notna()
        & (~invalid_deliv_before_purchase)
    )
    orders_delivered = df.loc[valid_delivered_mask].copy()

    audit["orders"] = {
        "raw_rows": int(raw_rows),
        "dedup_rows": int(len(df)),
        "delivered_raw_count": int(delivered_mask.sum()),
        "delivered_missing_delivery_ts": int(missing_deliv_ts.sum()),
        "delivered_before_purchase_removed": int(invalid_deliv_before_purchase.sum()),
        "carrier_before_purchase_nullified": int(invalid_carrier_before_purchase.sum()),
        "orders_delivered_valid": int(len(orders_delivered)),
        "min_purchase_ts": str(df["order_purchase_timestamp"].min()),
        "max_purchase_ts": str(df["order_purchase_timestamp"].max()),
        "status_counts": df["order_status"].value_counts().to_dict(),
    }
    return df, orders_delivered


def clean_order_items(df: pd.DataFrame, audit: dict) -> pd.DataFrame:
    """Clean order_items: deduplicate (order_id, order_item_id), validate prices/freight."""
    raw_rows = len(df)
    df = df.drop_duplicates(subset=["order_id", "order_item_id"]).copy()
    df["shipping_limit_date"] = pd.to_datetime(df["shipping_limit_date"], errors="coerce")

    invalid_price = (df["price"] <= 0) | df["price"].isna()
    invalid_freight = (df["freight_value"] < 0) | df["freight_value"].isna()
    df = df.loc[~(invalid_price | invalid_freight)].copy()
    df["item_total_value"] = (df["price"] + df["freight_value"]).round(2)

    audit["order_items"] = {
        "raw_rows": int(raw_rows),
        "clean_rows": int(len(df)),
        "invalid_rows_removed": int((invalid_price | invalid_freight).sum()),
        "total_price_sum": round(float(df["price"].sum()), 2),
        "total_gmv_sum": round(float(df["item_total_value"].sum()), 2),
    }
    return df


def clean_order_payments(df: pd.DataFrame, audit: dict) -> pd.DataFrame:
    """Clean order_payments: deduplicate (order_id, payment_sequential), validate amounts."""
    raw_rows = len(df)
    df = df.drop_duplicates(subset=["order_id", "payment_sequential"]).copy()
    df["payment_type"] = df["payment_type"].fillna("not_defined").astype(str).str.strip().str.lower()
    invalid_amt = (df["payment_value"] < 0) | df["payment_value"].isna()
    zero_not_defined = (df["payment_type"] == "not_defined") & (df["payment_value"] == 0)
    df = df.loc[~(invalid_amt | zero_not_defined)].copy()

    audit["order_payments"] = {
        "raw_rows": int(raw_rows),
        "clean_rows": int(len(df)),
        "removed_rows": int((invalid_amt | zero_not_defined).sum()),
        "payment_type_counts": df["payment_type"].value_counts().to_dict(),
        "total_payment_value": round(float(df["payment_value"].sum()), 2),
    }
    return df


def clean_order_reviews(df: pd.DataFrame, audit: dict) -> pd.DataFrame:
    """Clean order_reviews: parse dates, validate score 1..5, and deduplicate to 1 row per order_id."""
    raw_rows = len(df)
    df = df.copy()
    df["review_creation_date"] = pd.to_datetime(df["review_creation_date"], errors="coerce")
    df["review_answer_timestamp"] = pd.to_datetime(df["review_answer_timestamp"], errors="coerce")
    df["review_score"] = pd.to_numeric(df["review_score"], errors="coerce")
    df = df.loc[df["review_score"].between(1, 5)].copy()
    df["review_score"] = df["review_score"].astype(int)

    # Keep the latest review per order_id to guarantee a 1:1 join with orders (prevents revenue fan-out)
    df = df.sort_values(
        by=["order_id", "review_answer_timestamp", "review_creation_date"],
        ascending=[True, False, False],
    )
    multi_review_orders = int(df.duplicated(subset=["order_id"]).sum())
    df = df.drop_duplicates(subset=["order_id"], keep="first").copy()

    df["has_review_comment"] = (
        df["review_comment_title"].notna() | df["review_comment_message"].notna()
    ).astype(int)

    audit["order_reviews"] = {
        "raw_rows": int(raw_rows),
        "duplicate_order_reviews_collapsed": multi_review_orders,
        "clean_rows_1_per_order": int(len(df)),
        "avg_review_score": round(float(df["review_score"].mean()), 4),
        "score_distribution": df["review_score"].value_counts().sort_index().to_dict(),
    }
    return df


def clean_products(
    products_df: pd.DataFrame, translation_df: pd.DataFrame, audit: dict
) -> pd.DataFrame:
    """Clean products and map Portuguese categories to English names."""
    raw_rows = len(products_df)
    df = products_df.drop_duplicates(subset=["product_id"]).copy()
    df["product_category_name"] = (
        df["product_category_name"].fillna("unknown").astype(str).str.strip().str.lower()
    )

    trans = translation_df.drop_duplicates(subset=["product_category_name"]).copy()
    trans["product_category_name"] = trans["product_category_name"].str.strip().str.lower()
    trans["product_category_name_english"] = (
        trans["product_category_name_english"].str.strip().str.lower()
    )

    df = df.merge(trans, on="product_category_name", how="left")
    df["product_category_name_english"] = df["product_category_name_english"].fillna(
        df["product_category_name"].map(EXTRA_CATEGORY_TRANSLATIONS)
    )
    df["product_category_name_english"] = df["product_category_name_english"].fillna(
        df["product_category_name"]
    )

    # Fix typos in raw column names if present (Olist famously has 'product_name_lenght')
    rename_map = {
        "product_name_lenght": "product_name_length",
        "product_description_lenght": "product_description_length",
    }
    df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})

    num_cols = [
        "product_name_length",
        "product_description_length",
        "product_photos_qty",
        "product_weight_g",
        "product_length_cm",
        "product_height_cm",
        "product_width_cm",
    ]
    for col in num_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
            df.loc[df[col] < 0, col] = np.nan

    audit["products"] = {
        "raw_rows": int(raw_rows),
        "clean_rows": int(len(df)),
        "missing_category_filled_unknown": int((df["product_category_name"] == "unknown").sum()),
        "unique_english_categories": int(df["product_category_name_english"].nunique()),
    }
    return df


def build_analytical_orders(
    orders_delivered: pd.DataFrame,
    customers: pd.DataFrame,
    order_items: pd.DataFrame,
    order_payments: pd.DataFrame,
    order_reviews: pd.DataFrame,
    products: pd.DataFrame,
) -> pd.DataFrame:
    """Create the denormalized order-level analytical fact table (1 row per valid delivered order)."""
    # Aggregate items per order
    items_with_cat = order_items.merge(
        products[["product_id", "product_category_name_english"]],
        on="product_id",
        how="left",
    )
    # Primary category = highest-priced item's category in the order
    primary_cat = (
        items_with_cat.sort_values(["order_id", "price"], ascending=[True, False])
        .drop_duplicates("order_id", keep="first")[["order_id", "product_category_name_english"]]
        .rename(columns={"product_category_name_english": "primary_category"})
    )
    items_agg = (
        order_items.groupby("order_id", as_index=False)
        .agg(
            item_count=("order_item_id", "count"),
            items_subtotal=("price", "sum"),
            freight_total=("freight_value", "sum"),
            order_gmv=("item_total_value", "sum"),
        )
        .merge(primary_cat, on="order_id", how="left")
    )

    # Aggregate payments per order
    primary_pay = (
        order_payments.sort_values(["order_id", "payment_value"], ascending=[True, False])
        .drop_duplicates("order_id", keep="first")[["order_id", "payment_type"]]
        .rename(columns={"payment_type": "primary_payment_type"})
    )
    pay_agg = (
        order_payments.groupby("order_id", as_index=False)
        .agg(
            payment_total=("payment_value", "sum"),
            payment_installments=("payment_installments", "max"),
        )
        .merge(primary_pay, on="order_id", how="left")
    )

    fact = (
        orders_delivered.merge(
            customers[["customer_id", "customer_unique_id", "customer_city", "customer_state"]],
            on="customer_id",
            how="inner",
        )
        .merge(items_agg, on="order_id", how="inner")
        .merge(pay_agg, on="order_id", how="left")
        .merge(
            order_reviews[["order_id", "review_score", "has_review_comment"]],
            on="order_id",
            how="left",
        )
    )

    # Use payment_total when available; fall back to order_gmv
    fact["order_revenue"] = fact["payment_total"].fillna(fact["order_gmv"]).round(2)
    fact["items_subtotal"] = fact["items_subtotal"].round(2)
    fact["freight_total"] = fact["freight_total"].round(2)
    fact["order_gmv"] = fact["order_gmv"].round(2)
    fact["primary_category"] = fact["primary_category"].fillna("unknown")
    fact["primary_payment_type"] = fact["primary_payment_type"].fillna("unknown")

    return fact


def run_cleaning(
    raw_dir: Path = DATA_RAW_DIR, processed_dir: Path = DATA_PROCESSED_DIR
) -> dict:
    """Execute full Stage 2 cleaning pipeline and persist clean CSVs + audit report."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    audit: dict = {}

    raw = load_raw_tables(raw_dir)
    customers = clean_customers(raw["customers"], audit)
    orders_all, orders_delivered = clean_orders(raw["orders"], audit)
    order_items = clean_order_items(raw["order_items"], audit)
    order_payments = clean_order_payments(raw["order_payments"], audit)
    order_reviews = clean_order_reviews(raw["order_reviews"], audit)
    products = clean_products(raw["products"], raw["category_translation"], audit)

    fact_orders = build_analytical_orders(
        orders_delivered, customers, order_items, order_payments, order_reviews, products
    )
    audit["fact_orders"] = {
        "rows": int(len(fact_orders)),
        "unique_customers": int(fact_orders["customer_unique_id"].nunique()),
        "total_revenue": round(float(fact_orders["order_revenue"].sum()), 2),
        "total_gmv": round(float(fact_orders["order_gmv"].sum()), 2),
        "avg_order_value": round(float(fact_orders["order_revenue"].mean()), 2),
        "snapshot_date": str(fact_orders["order_purchase_timestamp"].max()),
    }

    # Save cleaned tables
    customers.to_csv(processed_dir / "customers_clean.csv", index=False)
    orders_all.to_csv(processed_dir / "orders_all_clean.csv", index=False)
    orders_delivered.to_csv(processed_dir / "orders_delivered_clean.csv", index=False)
    order_items.to_csv(processed_dir / "order_items_clean.csv", index=False)
    order_payments.to_csv(processed_dir / "order_payments_clean.csv", index=False)
    order_reviews.to_csv(processed_dir / "order_reviews_clean.csv", index=False)
    products.to_csv(processed_dir / "products_clean.csv", index=False)
    fact_orders.to_csv(processed_dir / "fact_orders_analytical.csv", index=False)

    with open(processed_dir / "cleaning_audit.json", "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2, default=str)

    return audit


if __name__ == "__main__":
    summary = run_cleaning()
    print(json.dumps(summary, indent=2, default=str))
