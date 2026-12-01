-- ============================================================================
-- Stage 4.2: Business EDA Queries (MySQL 8.0)
-- Techniques: JOINs, CTEs, Subqueries, Aggregations, Window Functions (LAG, SUM OVER)
-- ============================================================================

USE olist_retention_db;

-- ----------------------------------------------------------------------------
-- Q1: What are the headline KPIs (total orders, unique customers, repeat rate,
--     total revenue, and Average Order Value)?
-- ----------------------------------------------------------------------------
WITH customer_orders AS (
    SELECT
        customer_unique_id,
        COUNT(DISTINCT order_id) AS order_count,
        SUM(order_revenue) AS customer_ltv
    FROM vw_fact_orders_analytical
    GROUP BY customer_unique_id
)
SELECT
    (SELECT COUNT(*) FROM vw_fact_orders_analytical) AS delivered_orders,
    COUNT(*) AS unique_customers,
    SUM(CASE WHEN order_count >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
    ROUND(SUM(CASE WHEN order_count >= 2 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS repeat_purchase_rate_pct,
    ROUND(SUM(customer_ltv), 2) AS total_revenue_brl,
    ROUND(SUM(customer_ltv) / (SELECT COUNT(*) FROM vw_fact_orders_analytical), 2) AS avg_order_value_brl,
    ROUND(AVG(customer_ltv), 2) AS avg_customer_ltv_brl
FROM customer_orders;

-- ----------------------------------------------------------------------------
-- Q2: What is the monthly revenue, order volume, AOV, and Month-over-Month
--     (MoM) revenue growth rate? (Uses CTE + LAG window function)
-- ----------------------------------------------------------------------------
WITH monthly_metrics AS (
    SELECT
        order_month,
        COUNT(*) AS orders,
        COUNT(DISTINCT customer_unique_id) AS unique_customers,
        ROUND(SUM(order_revenue), 2) AS revenue,
        ROUND(AVG(order_revenue), 2) AS aov,
        ROUND(AVG(review_score), 3) AS avg_review_score
    FROM vw_fact_orders_analytical
    GROUP BY order_month
)
SELECT
    order_month,
    orders,
    unique_customers,
    revenue,
    aov,
    avg_review_score,
    ROUND(
        (revenue - LAG(revenue) OVER (ORDER BY order_month))
        * 100.0 / NULLIF(LAG(revenue) OVER (ORDER BY order_month), 0),
        2
    ) AS mom_revenue_growth_pct,
    ROUND(SUM(revenue) OVER (ORDER BY order_month), 2) AS cumulative_revenue_brl
FROM monthly_metrics
ORDER BY order_month;

-- ----------------------------------------------------------------------------
-- Q3: Which top 10 product categories drive the most revenue and what is
--     their cumulative Pareto share? (Uses JOIN + Window SUM OVER)
-- ----------------------------------------------------------------------------
WITH category_sales AS (
    SELECT
        COALESCE(p.product_category_name_english, 'unknown') AS product_category,
        COUNT(*) AS items_sold,
        COUNT(DISTINCT oi.order_id) AS orders,
        ROUND(SUM(oi.price), 2) AS product_revenue,
        ROUND(SUM(oi.item_total_value), 2) AS total_gmv,
        ROUND(AVG(oi.price), 2) AS avg_item_price
    FROM order_items_clean oi
    INNER JOIN orders_delivered_clean o ON oi.order_id = o.order_id
    LEFT JOIN products_clean p ON oi.product_id = p.product_id
    GROUP BY COALESCE(p.product_category_name_english, 'unknown')
)
SELECT
    RANK() OVER (ORDER BY product_revenue DESC) AS revenue_rank,
    product_category,
    items_sold,
    orders,
    product_revenue,
    avg_item_price,
    ROUND(product_revenue * 100.0 / SUM(product_revenue) OVER (), 2) AS revenue_share_pct,
    ROUND(
        SUM(product_revenue) OVER (ORDER BY product_revenue DESC)
        * 100.0 / SUM(product_revenue) OVER (),
        2
    ) AS cumulative_revenue_share_pct
FROM category_sales
ORDER BY product_revenue DESC
LIMIT 10;

-- ----------------------------------------------------------------------------
-- Q4: Which states generate the highest revenue and how do late delivery rates
--     and review scores compare across top markets?
-- ----------------------------------------------------------------------------
SELECT
    customer_state,
    COUNT(*) AS orders,
    COUNT(DISTINCT customer_unique_id) AS unique_customers,
    ROUND(SUM(order_revenue), 2) AS revenue,
    ROUND(SUM(order_revenue) * 100.0 / SUM(SUM(order_revenue)) OVER (), 2) AS revenue_share_pct,
    ROUND(AVG(order_revenue), 2) AS aov,
    ROUND(AVG(is_late_delivery) * 100.0, 2) AS late_delivery_rate_pct,
    ROUND(AVG(review_score), 2) AS avg_review_score
FROM vw_fact_orders_analytical
GROUP BY customer_state
ORDER BY revenue DESC
LIMIT 10;

-- ----------------------------------------------------------------------------
-- Q5: What is the payment method breakdown and installment behaviour?
-- ----------------------------------------------------------------------------
SELECT
    primary_payment_type,
    COUNT(*) AS orders,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS order_share_pct,
    ROUND(SUM(order_revenue), 2) AS total_revenue,
    ROUND(AVG(order_revenue), 2) AS aov,
    ROUND(AVG(payment_installments), 2) AS avg_installments
FROM vw_fact_orders_analytical
GROUP BY primary_payment_type
ORDER BY total_revenue DESC;
