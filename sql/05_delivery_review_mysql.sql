-- ============================================================================
-- Stage 4.5 & 8: Delivery Delay, Review Score & Repeat Purchase Analysis (MySQL 8.0)
-- Matches src/delivery_review_analysis.py 100%
-- ============================================================================

USE olist_retention_db;

-- ----------------------------------------------------------------------------
-- Q11: How do shipping delays impact order review scores and 1-star rates?
-- ----------------------------------------------------------------------------
WITH categorized_orders AS (
    SELECT
        order_id,
        actual_delivery_days,
        delivery_delay_days,
        review_score,
        CASE
            WHEN delivery_delay_days < -3 THEN '1. Early (>3d early)'
            WHEN delivery_delay_days BETWEEN -3 AND 0 THEN '2. On Time (-3d to 0d)'
            WHEN delivery_delay_days BETWEEN 1 AND 5 THEN '3. Slightly Late (1-5d)'
            WHEN delivery_delay_days BETWEEN 6 AND 14 THEN '4. Moderately Late (6-14d)'
            ELSE '5. Severely Late (15d+)'
        END AS delay_bucket
    FROM vw_fact_orders_analytical
    WHERE review_score IS NOT NULL
)
SELECT
    delay_bucket,
    COUNT(*) AS orders,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS order_share_pct,
    ROUND(AVG(actual_delivery_days), 2) AS avg_actual_delivery_days,
    ROUND(AVG(review_score), 2) AS avg_review_score,
    ROUND(AVG(CASE WHEN review_score = 1 THEN 1.0 ELSE 0.0 END) * 100.0, 2) AS pct_1_star,
    ROUND(AVG(CASE WHEN review_score = 5 THEN 1.0 ELSE 0.0 END) * 100.0, 2) AS pct_5_star
FROM categorized_orders
GROUP BY delay_bucket
ORDER BY delay_bucket;

-- ----------------------------------------------------------------------------
-- Q12: Does a late first delivery reduce repeat purchase conversion?
-- Evaluated on mature cohorts (>= 180 days since 1st order) to avoid censoring bias.
-- ----------------------------------------------------------------------------
WITH snapshot_ref AS (
    SELECT DATE(MAX(order_purchase_timestamp)) AS snapshot_date
    FROM vw_fact_orders_analytical
),
first_order_ranked AS (
    SELECT
        f.customer_unique_id,
        f.order_purchase_timestamp,
        f.delivery_delay_days,
        f.is_late_delivery,
        f.review_score,
        ROW_NUMBER() OVER (
            PARTITION BY f.customer_unique_id
            ORDER BY f.order_purchase_timestamp ASC, f.order_id ASC
        ) AS rn
    FROM vw_fact_orders_analytical f
),
customer_lifetime AS (
    SELECT
        customer_unique_id,
        COUNT(DISTINCT order_id) AS total_orders,
        ROUND(SUM(order_revenue), 2) AS ltv
    FROM vw_fact_orders_analytical
    GROUP BY customer_unique_id
),
mature_customers AS (
    SELECT
        fo.customer_unique_id,
        fo.delivery_delay_days AS first_order_delay_days,
        fo.is_late_delivery AS first_order_late,
        fo.review_score AS first_order_review_score,
        cl.total_orders,
        cl.ltv,
        CASE
            WHEN fo.delivery_delay_days < -3 THEN '1. Early (>3d early)'
            WHEN fo.delivery_delay_days BETWEEN -3 AND 0 THEN '2. On Time (-3d to 0d)'
            WHEN fo.delivery_delay_days BETWEEN 1 AND 5 THEN '3. Slightly Late (1-5d)'
            WHEN fo.delivery_delay_days BETWEEN 6 AND 14 THEN '4. Moderately Late (6-14d)'
            ELSE '5. Severely Late (15d+)'
        END AS first_delay_bucket
    FROM first_order_ranked fo
    INNER JOIN customer_lifetime cl ON fo.customer_unique_id = cl.customer_unique_id
    CROSS JOIN snapshot_ref sr
    WHERE fo.rn = 1
      AND DATEDIFF(sr.snapshot_date, DATE(fo.order_purchase_timestamp)) >= 180
)
SELECT
    first_delay_bucket,
    COUNT(*) AS mature_customers,
    SUM(CASE WHEN total_orders >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
    ROUND(AVG(CASE WHEN total_orders >= 2 THEN 1.0 ELSE 0.0 END) * 100.0, 2) AS repeat_rate_pct,
    ROUND(AVG(first_order_review_score), 2) AS avg_first_review,
    ROUND(AVG(ltv), 2) AS avg_ltv
FROM mature_customers
GROUP BY first_delay_bucket
ORDER BY first_delay_bucket;
