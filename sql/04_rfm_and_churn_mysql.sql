-- ============================================================================
-- Stage 4.4, 6 & 7: RFM Segmentation & Churn Analysis (MySQL 8.0)
-- Matches src/rfm_segmentation.py & src/churn_analysis.py 100%
-- ============================================================================

USE olist_retention_db;

-- ----------------------------------------------------------------------------
-- Q9: Customer-Level RFM Scoring, Segment Assignment & Churn Labeling
-- Uses NTILE(5) with deterministic tie-breakers + CASE WHEN rules
-- ----------------------------------------------------------------------------
WITH snapshot_ref AS (
    SELECT DATE(MAX(order_purchase_timestamp)) AS snapshot_date
    FROM vw_fact_orders_analytical
),
customer_metrics AS (
    SELECT
        f.customer_unique_id,
        MIN(f.order_purchase_timestamp) AS first_order_ts,
        MAX(f.order_purchase_timestamp) AS last_order_ts,
        DATEDIFF(sr.snapshot_date, DATE(MAX(f.order_purchase_timestamp))) AS recency_days,
        DATEDIFF(sr.snapshot_date, DATE(MIN(f.order_purchase_timestamp))) AS days_since_first_order,
        COUNT(DISTINCT f.order_id) AS frequency,
        ROUND(SUM(f.order_revenue), 2) AS monetary,
        ROUND(AVG(f.order_revenue), 2) AS avg_order_value,
        ROUND(AVG(f.review_score), 2) AS avg_review_score,
        SUM(f.is_late_delivery) AS late_orders
    FROM vw_fact_orders_analytical f
    CROSS JOIN snapshot_ref sr
    GROUP BY f.customer_unique_id, sr.snapshot_date
),
rfm_scores AS (
    SELECT
        *,
        NTILE(5) OVER (ORDER BY recency_days DESC, customer_unique_id ASC) AS r_score,
        CASE
            WHEN frequency = 1 THEN 1
            WHEN frequency = 2 THEN 3
            WHEN frequency = 3 THEN 4
            ELSE 5
        END AS f_score,
        NTILE(5) OVER (ORDER BY monetary ASC, customer_unique_id ASC) AS m_score
    FROM customer_metrics
),
rfm_segmented AS (
    SELECT
        *,
        CONCAT(r_score, f_score, m_score) AS rfm_code,
        (r_score + f_score + m_score) AS rfm_total_score,
        CASE
            WHEN r_score >= 4 AND f_score >= 3 AND m_score >= 4 THEN 'Champions'
            WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal Customers'
            WHEN r_score <= 2 AND (f_score >= 3 OR m_score >= 4) THEN 'At Risk (High-Value)'
            WHEN r_score >= 4 AND f_score = 1 AND m_score >= 3 THEN 'Potential Loyalists'
            WHEN r_score >= 4 AND f_score = 1 AND m_score < 3 THEN 'Promising New'
            WHEN r_score = 3 AND m_score >= 3 THEN 'Needs Attention'
            WHEN r_score = 3 AND m_score < 3 THEN 'About to Sleep'
            ELSE 'Hibernating / Lost'
        END AS rfm_segment,
        CASE
            WHEN recency_days <= 90 THEN 'Active'
            WHEN recency_days <= 180 THEN 'At-Risk'
            ELSE 'Churned'
        END AS churn_status
    FROM rfm_scores
)
SELECT
    rfm_segment,
    COUNT(*) AS customer_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS customer_share_pct,
    ROUND(SUM(monetary), 2) AS total_revenue,
    ROUND(SUM(monetary) * 100.0 / SUM(SUM(monetary)) OVER (), 2) AS revenue_share_pct,
    ROUND(AVG(recency_days), 2) AS avg_recency_days,
    ROUND(AVG(frequency), 2) AS avg_frequency,
    ROUND(AVG(monetary), 2) AS avg_monetary,
    ROUND(AVG(avg_review_score), 2) AS avg_review_score
FROM rfm_segmented
GROUP BY rfm_segment
ORDER BY total_revenue DESC;

-- ----------------------------------------------------------------------------
-- Q10: Churn Lifecycle Summary (Active <=90d, At-Risk 91-180d, Churned >180d)
-- ----------------------------------------------------------------------------
WITH snapshot_ref AS (
    SELECT DATE(MAX(order_purchase_timestamp)) AS snapshot_date
    FROM vw_fact_orders_analytical
),
customer_churn AS (
    SELECT
        f.customer_unique_id,
        DATEDIFF(sr.snapshot_date, DATE(MAX(f.order_purchase_timestamp))) AS recency_days,
        COUNT(DISTINCT f.order_id) AS frequency,
        ROUND(SUM(f.order_revenue), 2) AS monetary,
        AVG(f.review_score) AS avg_review_score,
        SUM(f.is_late_delivery) AS late_orders
    FROM vw_fact_orders_analytical f
    CROSS JOIN snapshot_ref sr
    GROUP BY f.customer_unique_id, sr.snapshot_date
),
labeled AS (
    SELECT
        *,
        CASE
            WHEN recency_days <= 90 THEN 'Active'
            WHEN recency_days <= 180 THEN 'At-Risk'
            ELSE 'Churned'
        END AS churn_status
    FROM customer_churn
)
SELECT
    churn_status,
    COUNT(*) AS customers,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS customer_share_pct,
    ROUND(SUM(monetary), 2) AS total_revenue,
    ROUND(AVG(monetary), 2) AS avg_monetary,
    ROUND(AVG(frequency), 2) AS avg_frequency,
    ROUND(AVG(recency_days), 2) AS avg_recency_days,
    ROUND(AVG(avg_review_score), 2) AS avg_review_score,
    ROUND(AVG(CASE WHEN late_orders > 0 THEN 1.0 ELSE 0.0 END) * 100.0, 2) AS late_order_customer_pct
FROM labeled
GROUP BY churn_status
ORDER BY FIELD(churn_status, 'Active', 'At-Risk', 'Churned');
