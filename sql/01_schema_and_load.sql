-- ============================================================================
-- Stage 4.1: MySQL 8.0 Database Schema & Analytics Views
-- Project: E-Commerce Customer Retention & Churn Analysis (Olist Dataset)
-- ============================================================================

CREATE DATABASE IF NOT EXISTS olist_retention_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE olist_retention_db;

-- Drop in dependency-safe order if re-initializing
DROP VIEW IF EXISTS vw_fact_orders_analytical;
DROP TABLE IF EXISTS fact_orders_analytical;
DROP TABLE IF EXISTS order_reviews_clean;
DROP TABLE IF EXISTS order_payments_clean;
DROP TABLE IF EXISTS order_items_clean;
DROP TABLE IF EXISTS orders_delivered_clean;
DROP TABLE IF EXISTS orders_all_clean;
DROP TABLE IF EXISTS products_clean;
DROP TABLE IF EXISTS customers_clean;

-- 1. Customers Dimension (cleaned)
CREATE TABLE customers_clean (
    customer_id VARCHAR(64) NOT NULL,
    customer_unique_id VARCHAR(64) NOT NULL,
    customer_zip_code_prefix CHAR(5) NOT NULL,
    customer_city VARCHAR(120) NOT NULL,
    customer_state CHAR(2) NOT NULL,
    PRIMARY KEY (customer_id),
    INDEX idx_cust_unique_id (customer_unique_id),
    INDEX idx_cust_state (customer_state)
) ENGINE=InnoDB;

-- 2. Products Dimension (cleaned + English categories)
CREATE TABLE products_clean (
    product_id VARCHAR(64) NOT NULL,
    product_category_name VARCHAR(120) NOT NULL,
    product_name_length INT NULL,
    product_description_length INT NULL,
    product_photos_qty INT NULL,
    product_weight_g DECIMAL(12,2) NULL,
    product_length_cm DECIMAL(10,2) NULL,
    product_height_cm DECIMAL(10,2) NULL,
    product_width_cm DECIMAL(10,2) NULL,
    product_category_name_english VARCHAR(120) NOT NULL,
    PRIMARY KEY (product_id),
    INDEX idx_prod_cat_en (product_category_name_english)
) ENGINE=InnoDB;

-- 3. Validated Delivered Orders Table
CREATE TABLE orders_delivered_clean (
    order_id VARCHAR(64) NOT NULL,
    customer_id VARCHAR(64) NOT NULL,
    order_status VARCHAR(32) NOT NULL,
    order_purchase_timestamp DATETIME NOT NULL,
    order_approved_at DATETIME NULL,
    order_delivered_carrier_date DATETIME NULL,
    order_delivered_customer_date DATETIME NOT NULL,
    order_estimated_delivery_date DATETIME NOT NULL,
    actual_delivery_days INT NOT NULL,
    estimated_delivery_days INT NOT NULL,
    delivery_delay_days INT NOT NULL,
    is_late_delivery TINYINT(1) NOT NULL,
    order_month CHAR(7) NOT NULL,
    PRIMARY KEY (order_id),
    INDEX idx_orders_cust (customer_id),
    INDEX idx_orders_purchase_ts (order_purchase_timestamp),
    INDEX idx_orders_month (order_month),
    CONSTRAINT fk_orders_customer FOREIGN KEY (customer_id)
        REFERENCES customers_clean(customer_id)
) ENGINE=InnoDB;

-- 4. Order Items Fact Table
CREATE TABLE order_items_clean (
    order_id VARCHAR(64) NOT NULL,
    order_item_id INT NOT NULL,
    product_id VARCHAR(64) NOT NULL,
    seller_id VARCHAR(64) NOT NULL,
    shipping_limit_date DATETIME NULL,
    price DECIMAL(12,2) NOT NULL,
    freight_value DECIMAL(12,2) NOT NULL,
    item_total_value DECIMAL(12,2) NOT NULL,
    PRIMARY KEY (order_id, order_item_id),
    INDEX idx_items_product (product_id)
) ENGINE=InnoDB;

-- 5. Order Payments Table
CREATE TABLE order_payments_clean (
    order_id VARCHAR(64) NOT NULL,
    payment_sequential INT NOT NULL,
    payment_type VARCHAR(32) NOT NULL,
    payment_installments INT NOT NULL,
    payment_value DECIMAL(12,2) NOT NULL,
    PRIMARY KEY (order_id, payment_sequential),
    INDEX idx_pay_type (payment_type)
) ENGINE=InnoDB;

-- 6. Deduplicated Order Reviews Table (1 row per order_id)
CREATE TABLE order_reviews_clean (
    review_id VARCHAR(64) NOT NULL,
    order_id VARCHAR(64) NOT NULL,
    review_score TINYINT NOT NULL,
    review_comment_title TEXT NULL,
    review_comment_message TEXT NULL,
    review_creation_date DATETIME NULL,
    review_answer_timestamp DATETIME NULL,
    has_review_comment TINYINT(1) NOT NULL,
    PRIMARY KEY (order_id),
    INDEX idx_rev_score (review_score)
) ENGINE=InnoDB;

-- 7. Unified Analytical Order View (exact SQL equivalent of fact_orders_analytical.csv)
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
primary_cat AS (
    SELECT
        order_id,
        product_category_name_english AS primary_category
    FROM (
        SELECT
            oi.order_id,
            COALESCE(p.product_category_name_english, 'unknown') AS product_category_name_english,
            ROW_NUMBER() OVER (
                PARTITION BY oi.order_id
                ORDER BY oi.price DESC, oi.order_item_id ASC
            ) AS rn
        FROM order_items_clean oi
        LEFT JOIN products_clean p ON oi.product_id = p.product_id
    ) ranked_items
    WHERE rn = 1
),
pay_agg AS (
    SELECT
        op.order_id,
        ROUND(SUM(op.payment_value), 2) AS payment_total,
        MAX(op.payment_installments) AS payment_installments
    FROM order_payments_clean op
    GROUP BY op.order_id
),
primary_pay AS (
    SELECT
        order_id,
        payment_type AS primary_payment_type
    FROM (
        SELECT
            op.order_id,
            op.payment_type,
            ROW_NUMBER() OVER (
                PARTITION BY op.order_id
                ORDER BY op.payment_value DESC, op.payment_sequential ASC
            ) AS rn
        FROM order_payments_clean op
    ) ranked_pay
    WHERE rn = 1
)
SELECT
    o.order_id,
    o.customer_id,
    c.customer_unique_id,
    c.customer_city,
    c.customer_state,
    o.order_status,
    o.order_purchase_timestamp,
    o.order_delivered_customer_date,
    o.order_estimated_delivery_date,
    o.actual_delivery_days,
    o.estimated_delivery_days,
    o.delivery_delay_days,
    o.is_late_delivery,
    o.order_month,
    ia.item_count,
    ia.items_subtotal,
    ia.freight_total,
    ia.order_gmv,
    COALESCE(pc.primary_category, 'unknown') AS primary_category,
    pa.payment_total,
    pa.payment_installments,
    COALESCE(pp.primary_payment_type, 'unknown') AS primary_payment_type,
    r.review_score,
    r.has_review_comment,
    ROUND(COALESCE(pa.payment_total, ia.order_gmv), 2) AS order_revenue
FROM orders_delivered_clean o
INNER JOIN customers_clean c ON o.customer_id = c.customer_id
INNER JOIN item_agg ia ON o.order_id = ia.order_id
LEFT JOIN primary_cat pc ON o.order_id = pc.order_id
LEFT JOIN pay_agg pa ON o.order_id = pa.order_id
LEFT JOIN primary_pay pp ON o.order_id = pp.order_id
LEFT JOIN order_reviews_clean r ON o.order_id = r.order_id;
