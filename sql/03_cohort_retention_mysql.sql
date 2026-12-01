-- ============================================================================
-- Stage 4.3 & 5: Monthly Cohort Retention Analysis (MySQL 8.0)
-- Matches src/cohort_analysis.py 100%
-- ============================================================================

USE olist_retention_db;

-- ----------------------------------------------------------------------------
-- Q6: Monthly Cohort Retention Table (Long Format + Pivoted M0..M12 Matrix)
-- Uses CTEs, MIN() OVER window function, and TIMESTAMPDIFF(MONTH, ...)
-- ----------------------------------------------------------------------------
WITH customer_cohorts AS (
    SELECT
        order_id,
        customer_unique_id,
        order_revenue,
        DATE_FORMAT(order_purchase_timestamp, '%Y-%m-01') AS order_month_dt,
        MIN(DATE_FORMAT(order_purchase_timestamp, '%Y-%m-01')) OVER (
            PARTITION BY customer_unique_id
        ) AS cohort_month_dt
    FROM vw_fact_orders_analytical
),
cohort_activity AS (
    SELECT
        DATE_FORMAT(cohort_month_dt, '%Y-%m') AS cohort_month,
        TIMESTAMPDIFF(MONTH, cohort_month_dt, order_month_dt) AS cohort_index,
        COUNT(DISTINCT customer_unique_id) AS active_customers,
        COUNT(DISTINCT order_id) AS orders,
        ROUND(SUM(order_revenue), 2) AS cohort_revenue
    FROM customer_cohorts
    GROUP BY DATE_FORMAT(cohort_month_dt, '%Y-%m'), TIMESTAMPDIFF(MONTH, cohort_month_dt, order_month_dt)
),
cohort_sizes AS (
    SELECT
        cohort_month,
        active_customers AS cohort_size
    FROM cohort_activity
    WHERE cohort_index = 0
)
SELECT
    ca.cohort_month,
    ca.cohort_index,
    cs.cohort_size,
    ca.active_customers,
    ROUND(ca.active_customers * 100.0 / cs.cohort_size, 2) AS retention_rate_pct,
    ca.orders,
    ca.cohort_revenue
FROM cohort_activity ca
INNER JOIN cohort_sizes cs ON ca.cohort_month = cs.cohort_month
ORDER BY ca.cohort_month, ca.cohort_index;

-- ----------------------------------------------------------------------------
-- Q7: Pivoted Cohort Retention Matrix (M0 through M6) for Executive Reporting
-- ----------------------------------------------------------------------------
WITH customer_cohorts AS (
    SELECT
        customer_unique_id,
        DATE_FORMAT(order_purchase_timestamp, '%Y-%m-01') AS order_month_dt,
        MIN(DATE_FORMAT(order_purchase_timestamp, '%Y-%m-01')) OVER (
            PARTITION BY customer_unique_id
        ) AS cohort_month_dt
    FROM vw_fact_orders_analytical
),
cohort_activity AS (
    SELECT
        DATE_FORMAT(cohort_month_dt, '%Y-%m') AS cohort_month,
        TIMESTAMPDIFF(MONTH, cohort_month_dt, order_month_dt) AS cohort_index,
        COUNT(DISTINCT customer_unique_id) AS active_customers
    FROM customer_cohorts
    GROUP BY DATE_FORMAT(cohort_month_dt, '%Y-%m'), TIMESTAMPDIFF(MONTH, cohort_month_dt, order_month_dt)
)
SELECT
    cohort_month,
    MAX(CASE WHEN cohort_index = 0 THEN active_customers END) AS cohort_size,
    ROUND(MAX(CASE WHEN cohort_index = 1 THEN active_customers END) * 100.0 / MAX(CASE WHEN cohort_index = 0 THEN active_customers END), 2) AS m1_pct,
    ROUND(MAX(CASE WHEN cohort_index = 2 THEN active_customers END) * 100.0 / MAX(CASE WHEN cohort_index = 0 THEN active_customers END), 2) AS m2_pct,
    ROUND(MAX(CASE WHEN cohort_index = 3 THEN active_customers END) * 100.0 / MAX(CASE WHEN cohort_index = 0 THEN active_customers END), 2) AS m3_pct,
    ROUND(MAX(CASE WHEN cohort_index = 4 THEN active_customers END) * 100.0 / MAX(CASE WHEN cohort_index = 0 THEN active_customers END), 2) AS m4_pct,
    ROUND(MAX(CASE WHEN cohort_index = 5 THEN active_customers END) * 100.0 / MAX(CASE WHEN cohort_index = 0 THEN active_customers END), 2) AS m5_pct,
    ROUND(MAX(CASE WHEN cohort_index = 6 THEN active_customers END) * 100.0 / MAX(CASE WHEN cohort_index = 0 THEN active_customers END), 2) AS m6_pct
FROM cohort_activity
WHERE cohort_month >= '2017-01'
GROUP BY cohort_month
ORDER BY cohort_month;

-- ----------------------------------------------------------------------------
-- Q8: Time-to-Second-Purchase Cadence (Days between 1st and 2nd Order)
-- Uses ROW_NUMBER() + LAG() window functions
-- ----------------------------------------------------------------------------
WITH ordered_purchases AS (
    SELECT
        customer_unique_id,
        order_purchase_timestamp,
        ROW_NUMBER() OVER (
            PARTITION BY customer_unique_id
            ORDER BY order_purchase_timestamp ASC, order_id ASC
        ) AS order_seq,
        LAG(order_purchase_timestamp) OVER (
            PARTITION BY customer_unique_id
            ORDER BY order_purchase_timestamp ASC, order_id ASC
        ) AS prev_order_ts
    FROM vw_fact_orders_analytical
)
SELECT
    COUNT(*) AS repeat_buyers_count,
    ROUND(AVG(TIMESTAMPDIFF(HOUR, prev_order_ts, order_purchase_timestamp) / 24.0), 1) AS avg_days_to_2nd_order,
    SUM(CASE WHEN TIMESTAMPDIFF(HOUR, prev_order_ts, order_purchase_timestamp) / 24.0 <= 30 THEN 1 ELSE 0 END) AS within_30_days,
    SUM(CASE WHEN TIMESTAMPDIFF(HOUR, prev_order_ts, order_purchase_timestamp) / 24.0 <= 90 THEN 1 ELSE 0 END) AS within_90_days,
    SUM(CASE WHEN TIMESTAMPDIFF(HOUR, prev_order_ts, order_purchase_timestamp) / 24.0 <= 180 THEN 1 ELSE 0 END) AS within_180_days
FROM ordered_purchases
WHERE order_seq = 2;
