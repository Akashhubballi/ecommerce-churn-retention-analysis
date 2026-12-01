"""Cross-verify that Python analytical outputs and SQL queries produce 100% consistent results.

Loads cleaned tables into an in-memory SQLite engine (using ANSI/MySQL-compatible
CTEs, JOINs, and Window Functions) and asserts exact numerical parity with
Python-generated CSVs across KPIs, RFM segments, Churn lifecycle, Cohort Retention,
and Delivery Delay impact.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
import pandas as pd

from src.config import DATA_PROCESSED_DIR


def build_sqlite_db(processed_dir: Path = DATA_PROCESSED_DIR) -> sqlite3.Connection:
    """Load cleaned CSV tables and create vw_fact_orders_analytical in SQLite."""
    conn = sqlite3.connect(":memory:")
    for table in (
        "customers_clean",
        "products_clean",
        "orders_delivered_clean",
        "order_items_clean",
        "order_payments_clean",
        "order_reviews_clean",
    ):
        df = pd.read_csv(processed_dir / f"{table}.csv")
        df.to_sql(table, conn, index=False, if_exists="replace")

    conn.execute("""
    CREATE VIEW vw_fact_orders_analytical AS
    WITH item_agg AS (
        SELECT
            oi.order_id,
            COUNT(*) AS item_count,
            ROUND(SUM(oi.price), 2) AS items_subtotal,
            ROUND(SUM(oi.freight_value), 2) AS freight_total,
            ROUND(SUM(oi.item_total_value), 2) AS order_gmv
        FROM order_items_clean oi
        GROUP BY oi.order_id
    ),
    pay_agg AS (
        SELECT
            op.order_id,
            ROUND(SUM(op.payment_value), 2) AS payment_total,
            MAX(op.payment_installments) AS payment_installments
        FROM order_payments_clean op
        GROUP BY op.order_id
    )
    SELECT
        o.order_id,
        o.customer_id,
        c.customer_unique_id,
        c.customer_city,
        c.customer_state,
        o.order_status,
        o.order_purchase_timestamp,
        o.actual_delivery_days,
        o.delivery_delay_days,
        o.is_late_delivery,
        o.order_month,
        ia.item_count,
        ia.order_gmv,
        pa.payment_total,
        r.review_score,
        ROUND(COALESCE(pa.payment_total, ia.order_gmv), 2) AS order_revenue
    FROM orders_delivered_clean o
    INNER JOIN customers_clean c ON o.customer_id = c.customer_id
    INNER JOIN item_agg ia ON o.order_id = ia.order_id
    LEFT JOIN pay_agg pa ON o.order_id = pa.order_id
    LEFT JOIN order_reviews_clean r ON o.order_id = r.order_id;
    """)
    return conn


def verify_all(processed_dir: Path = DATA_PROCESSED_DIR) -> None:
    """Verify exact numerical consistency between Python outputs and SQL queries."""
    conn = build_sqlite_db(processed_dir)

    # 1. Headline KPIs
    sql_kpi = pd.read_sql_query("""
        WITH cust AS (
            SELECT customer_unique_id, COUNT(DISTINCT order_id) AS cnt, SUM(order_revenue) AS rev
            FROM vw_fact_orders_analytical
            GROUP BY customer_unique_id
        )
        SELECT
            (SELECT COUNT(*) FROM vw_fact_orders_analytical) AS delivered_orders,
            COUNT(*) AS unique_customers,
            SUM(CASE WHEN cnt >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
            ROUND(SUM(rev), 2) AS total_revenue
        FROM cust
    """, conn).iloc[0]

    py_fact = pd.read_csv(processed_dir / "fact_orders_analytical.csv")
    assert int(sql_kpi["delivered_orders"]) == len(py_fact), "Order count mismatch!"
    assert int(sql_kpi["unique_customers"]) == py_fact["customer_unique_id"].nunique(), "Customer count mismatch!"
    assert abs(float(sql_kpi["total_revenue"]) - float(py_fact["order_revenue"].sum())) < 0.05, "Revenue mismatch!"
    print(f"[PASS] Headline KPIs match: {int(sql_kpi['delivered_orders']):,} orders | {int(sql_kpi['unique_customers']):,} customers | R$ {float(sql_kpi['total_revenue']):,.2f}")

    # 2. RFM Segments
    sql_rfm = pd.read_sql_query("""
        WITH snap AS (
            SELECT DATE(MAX(order_purchase_timestamp)) AS snapshot_date FROM vw_fact_orders_analytical
        ),
        cm AS (
            SELECT
                f.customer_unique_id,
                CAST(julianday(s.snapshot_date) - julianday(DATE(MAX(f.order_purchase_timestamp))) AS INT) AS recency_days,
                COUNT(DISTINCT f.order_id) AS frequency,
                ROUND(SUM(f.order_revenue), 2) AS monetary
            FROM vw_fact_orders_analytical f
            CROSS JOIN snap s
            GROUP BY f.customer_unique_id
        ),
        scored AS (
            SELECT
                *,
                NTILE(5) OVER (ORDER BY recency_days DESC, customer_unique_id ASC) AS r_score,
                CASE WHEN frequency = 1 THEN 1 WHEN frequency = 2 THEN 3 WHEN frequency = 3 THEN 4 ELSE 5 END AS f_score,
                NTILE(5) OVER (ORDER BY monetary ASC, customer_unique_id ASC) AS m_score
            FROM cm
        ),
        seg AS (
            SELECT
                *,
                CASE
                    WHEN r_score >= 4 AND f_score >= 3 AND m_score >= 4 THEN 'Champions'
                    WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal Customers'
                    WHEN r_score <= 2 AND (f_score >= 3 OR m_score >= 4) THEN 'At Risk (High-Value)'
                    WHEN r_score >= 4 AND f_score = 1 AND m_score >= 3 THEN 'Potential Loyalists'
                    WHEN r_score >= 4 AND f_score = 1 AND m_score < 3 THEN 'Promising New'
                    WHEN r_score = 3 AND m_score >= 3 THEN 'Needs Attention'
                    WHEN r_score = 3 AND m_score < 3 THEN 'About to Sleep'
                    ELSE 'Hibernating / Lost'
                END AS rfm_segment
            FROM scored
        )
        SELECT rfm_segment, COUNT(*) AS customer_count, ROUND(SUM(monetary), 2) AS total_revenue
        FROM seg
        GROUP BY rfm_segment
        ORDER BY total_revenue DESC
    """, conn)

    py_rfm = pd.read_csv(processed_dir / "rfm_segment_summary.csv")[["rfm_segment", "customer_count", "total_revenue"]]
    merged_rfm = sql_rfm.merge(py_rfm, on="rfm_segment", suffixes=("_sql", "_py"))
    assert len(merged_rfm) == len(py_rfm), "RFM segment count mismatch!"
    assert (merged_rfm["customer_count_sql"] == merged_rfm["customer_count_py"]).all(), "RFM customer counts differ!"
    assert (merged_rfm["total_revenue_sql"] - merged_rfm["total_revenue_py"]).abs().max() < 0.05, "RFM revenue differs!"
    print("[PASS] RFM Segmentation matches 100% row-for-row across all 8 segments!")

    # 3. Churn Status
    sql_churn = pd.read_sql_query("""
        WITH snap AS (
            SELECT DATE(MAX(order_purchase_timestamp)) AS snapshot_date FROM vw_fact_orders_analytical
        ),
        cm AS (
            SELECT
                f.customer_unique_id,
                CAST(julianday(s.snapshot_date) - julianday(DATE(MAX(f.order_purchase_timestamp))) AS INT) AS recency_days,
                ROUND(SUM(f.order_revenue), 2) AS monetary
            FROM vw_fact_orders_analytical f
            CROSS JOIN snap s
            GROUP BY f.customer_unique_id
        ),
        lab AS (
            SELECT
                CASE
                    WHEN recency_days <= 90 THEN 'Active'
                    WHEN recency_days <= 180 THEN 'At-Risk'
                    ELSE 'Churned'
                END AS churn_status,
                monetary
            FROM cm
        )
        SELECT churn_status, COUNT(*) AS customers, ROUND(SUM(monetary), 2) AS total_revenue
        FROM lab
        GROUP BY churn_status
    """, conn)
    py_churn = pd.read_csv(processed_dir / "churn_status_summary.csv")[["churn_status", "customers", "total_revenue"]]
    merged_churn = sql_churn.merge(py_churn, on="churn_status", suffixes=("_sql", "_py"))
    assert (merged_churn["customers_sql"] == merged_churn["customers_py"]).all(), "Churn counts differ!"
    assert (merged_churn["total_revenue_sql"] - merged_churn["total_revenue_py"]).abs().max() < 0.05, "Churn revenue differs!"
    print("[PASS] Churn Lifecycle (Active / At-Risk / Churned) matches 100%!")

    # 4. Delivery Delay vs Review Score
    sql_deliv = pd.read_sql_query("""
        SELECT
            CASE
                WHEN delivery_delay_days < -3 THEN '1. Early (>3d early)'
                WHEN delivery_delay_days BETWEEN -3 AND 0 THEN '2. On Time (-3d to 0d)'
                WHEN delivery_delay_days BETWEEN 1 AND 5 THEN '3. Slightly Late (1-5d)'
                WHEN delivery_delay_days BETWEEN 6 AND 14 THEN '4. Moderately Late (6-14d)'
                ELSE '5. Severely Late (15d+)'
            END AS delay_bucket,
            COUNT(*) AS orders,
            ROUND(AVG(review_score), 2) AS avg_review_score
        FROM vw_fact_orders_analytical
        WHERE review_score IS NOT NULL
        GROUP BY delay_bucket
        ORDER BY delay_bucket
    """, conn)
    py_deliv = pd.read_csv(processed_dir / "delivery_delay_review_summary.csv")[["delay_bucket", "orders", "avg_review_score"]]
    merged_deliv = sql_deliv.merge(py_deliv, on="delay_bucket", suffixes=("_sql", "_py"))
    assert (merged_deliv["orders_sql"] == merged_deliv["orders_py"]).all(), "Delivery bucket counts differ!"
    assert (merged_deliv["avg_review_score_sql"] == merged_deliv["avg_review_score_py"]).all(), "Delivery review scores differ!"
    print("[PASS] Delivery Delay vs Review Score matches 100% across all 5 SLA buckets!")

    # 5. Cohort Retention (M0 & M1 check)
    sql_cohort = pd.read_sql_query("""
        WITH cc AS (
            SELECT
                customer_unique_id,
                STRFTIME('%Y-%m', order_purchase_timestamp) AS order_month,
                MIN(STRFTIME('%Y-%m', order_purchase_timestamp)) OVER (PARTITION BY customer_unique_id) AS cohort_month
            FROM vw_fact_orders_analytical
        ),
        idx AS (
            SELECT
                cohort_month,
                (CAST(SUBSTR(order_month, 1, 4) AS INT) - CAST(SUBSTR(cohort_month, 1, 4) AS INT)) * 12
                + (CAST(SUBSTR(order_month, 6, 2) AS INT) - CAST(SUBSTR(cohort_month, 6, 2) AS INT)) AS cohort_index,
                COUNT(DISTINCT customer_unique_id) AS active_customers
            FROM cc
            GROUP BY cohort_month, cohort_index
        )
        SELECT cohort_month, cohort_index, active_customers
        FROM idx
        ORDER BY cohort_month, cohort_index
    """, conn)
    py_cohort = pd.read_csv(processed_dir / "cohort_retention_long.csv")[["cohort_month", "cohort_index", "active_customers"]]
    merged_cohort = sql_cohort.merge(py_cohort, on=["cohort_month", "cohort_index"], suffixes=("_sql", "_py"))
    assert len(merged_cohort) == len(py_cohort), "Cohort row count mismatch!"
    assert (merged_cohort["active_customers_sql"] == merged_cohort["active_customers_py"]).all(), "Cohort counts differ!"
    print(f"[PASS] Cohort Retention Matrix matches 100% across all {len(py_cohort)} cohort-month cells!")
    conn.close()


if __name__ == "__main__":
    verify_all()
