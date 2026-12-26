-- ============================================================================
-- Section 01: Data Quality Audit, Schema Load & MySQL Cleaning Pipeline
-- MySQL 8.0 / 9.x
-- Run:
--   mysql --local-infile=1 -u root -p < 01_data_quality/01_clean_orders.sql
-- Run from the repository root so '00_dataset/*.csv' paths resolve cleanly.
-- ============================================================================

CREATE DATABASE IF NOT EXISTS zippto_night_owl
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE zippto_night_owl;

DROP TABLE IF EXISTS orders_raw;
CREATE TABLE orders_raw (
    order_id          VARCHAR(32)    NOT NULL,
    customer_id       VARCHAR(32)    NOT NULL,
    store_id          VARCHAR(16)    NOT NULL,
    rider_id          VARCHAR(16)    NOT NULL,
    city              VARCHAR(32)    NOT NULL,
    created_at        VARCHAR(32)    NOT NULL,
    source_system     VARCHAR(32)    NOT NULL,
    status            VARCHAR(20)    NOT NULL,
    gmv               DECIMAL(12,2)  NOT NULL,
    discount          DECIMAL(12,2)  NOT NULL,
    delivery_fee      DECIMAL(10,2)  NOT NULL,
    promo_code        VARCHAR(32)    NULL,
    promised_minutes  INT            NOT NULL,
    delivered_minutes DECIMAL(8,2)   NULL,
    is_test           VARCHAR(10)    NOT NULL,
    INDEX idx_raw_order_id (order_id),
    INDEX idx_raw_status (status)
);

DROP TABLE IF EXISTS customers;
CREATE TABLE customers (
    customer_id VARCHAR(32) NOT NULL PRIMARY KEY,
    city        VARCHAR(32) NOT NULL,
    signup_date DATE        NOT NULL
);

DROP TABLE IF EXISTS stores;
CREATE TABLE stores (
    store_id      VARCHAR(16) NOT NULL PRIMARY KEY,
    city          VARCHAR(32) NOT NULL,
    night_enabled VARCHAR(10) NOT NULL
);

DROP TABLE IF EXISTS riders;
CREATE TABLE riders (
    rider_id VARCHAR(16) NOT NULL PRIMARY KEY,
    city     VARCHAR(32) NOT NULL
);

DROP TABLE IF EXISTS experiment_assignment;
CREATE TABLE experiment_assignment (
    customer_id      VARCHAR(32) NOT NULL PRIMARY KEY,
    experiment_group VARCHAR(32) NOT NULL,
    assigned_at      DATE        NOT NULL,
    INDEX idx_exp_group (experiment_group)
);

DROP TABLE IF EXISTS cost_rider_by_hour;
CREATE TABLE cost_rider_by_hour (
    hour                 INT           NOT NULL PRIMARY KEY,
    rider_cost_per_order DECIMAL(10,2) NOT NULL
);

LOAD DATA LOCAL INFILE '00_dataset/orders.csv'
INTO TABLE orders_raw
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(order_id, customer_id, store_id, rider_id, city, created_at, source_system,
 status, gmv, discount, delivery_fee, @promo, promised_minutes, @deliv_min, @is_test)
SET promo_code        = NULLIF(TRIM(@promo), ''),
    delivered_minutes = NULLIF(TRIM(@deliv_min), ''),
    is_test           = TRIM(REPLACE(@is_test, '\r', ''));

LOAD DATA LOCAL INFILE '00_dataset/customers.csv'
INTO TABLE customers
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

LOAD DATA LOCAL INFILE '00_dataset/stores.csv'
INTO TABLE stores
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(store_id, city, @ne)
SET night_enabled = TRIM(REPLACE(@ne, '\r', ''));

LOAD DATA LOCAL INFILE '00_dataset/riders.csv'
INTO TABLE riders
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

LOAD DATA LOCAL INFILE '00_dataset/experiment_assignment.csv'
INTO TABLE experiment_assignment
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

LOAD DATA LOCAL INFILE '00_dataset/cost_rider_by_hour.csv'
INTO TABLE cost_rider_by_hour
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

-- Audit raw issues before cleaning
SELECT COUNT(*) AS raw_rows FROM orders_raw;
SELECT COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_rows_removed FROM orders_raw;
SELECT COUNT(*) AS utc_raw_rows FROM orders_raw WHERE created_at LIKE '%Z';
SELECT city, COUNT(*) AS raw_city_rows FROM orders_raw GROUP BY city ORDER BY raw_city_rows DESC;

-- Normalize timestamps (UTC -> IST +330 min), city spellings, and deduplicate
DROP TABLE IF EXISTS orders_dedup;
CREATE TABLE orders_dedup AS
WITH normalized AS (
    SELECT
        order_id, customer_id, store_id, rider_id,
        CASE LOWER(TRIM(city))
            WHEN 'bengaluru' THEN 'Bengaluru'
            WHEN 'bangalore' THEN 'Bengaluru'
            WHEN 'blr'       THEN 'Bengaluru'
            WHEN 'mumbai'    THEN 'Mumbai'
            WHEN 'bombay'    THEN 'Mumbai'
            WHEN 'gurugram'  THEN 'Gurugram'
            WHEN 'gurgaon'   THEN 'Gurugram'
            WHEN 'hyderabad' THEN 'Hyderabad'
            WHEN 'hyd'       THEN 'Hyderabad'
            ELSE TRIM(city)
        END AS city,
        CASE
            WHEN created_at LIKE '%Z' THEN
                DATE_ADD(STR_TO_DATE(REPLACE(REPLACE(created_at, 'T', ' '), 'Z', ''), '%Y-%m-%d %H:%i:%s'), INTERVAL 330 MINUTE)
            ELSE
                STR_TO_DATE(created_at, '%Y-%m-%d %H:%i:%s')
        END AS created_at_ist,
        source_system, status, gmv, discount, delivery_fee, promo_code,
        promised_minutes, delivered_minutes,
        (LOWER(is_test) = 'true') AS is_test_flag,
        ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY source_system, created_at) AS rn
    FROM orders_raw
)
SELECT
    order_id, customer_id, store_id, rider_id, city, created_at_ist,
    DATE(created_at_ist) AS order_date_ist,
    HOUR(created_at_ist) AS order_hour_ist,
    source_system, status, gmv, discount, delivery_fee, promo_code,
    promised_minutes, delivered_minutes, is_test_flag
FROM normalized
WHERE rn = 1;

ALTER TABLE orders_dedup
    ADD PRIMARY KEY (order_id),
    ADD INDEX idx_dedup_status_test (status, is_test_flag),
    ADD INDEX idx_dedup_ts (created_at_ist);

-- Deduplicated refunds linked to base order_id
DROP TABLE IF EXISTS refunds_clean;
CREATE TABLE refunds_clean AS
SELECT
    order_id AS refund_order_id,
    REGEXP_REPLACE(order_id, '-R$', '') AS base_order_id,
    customer_id, store_id, city,
    created_at_ist AS refund_created_at_ist,
    -gmv AS refund_amount
FROM orders_dedup
WHERE status = 'REFUNDED';

ALTER TABLE refunds_clean
    ADD PRIMARY KEY (refund_order_id),
    ADD INDEX idx_ref_base_order (base_order_id);

-- Final clean delivered orders table
DROP TABLE IF EXISTS orders_clean;
CREATE TABLE orders_clean AS
SELECT
    o.order_id, o.customer_id, o.store_id, o.rider_id, o.city,
    o.created_at_ist, o.order_date_ist, o.order_hour_ist,
    o.source_system, o.status, o.gmv, o.discount, o.delivery_fee,
    o.promo_code, o.promised_minutes, o.delivered_minutes,
    (o.delivered_minutes <= o.promised_minutes) AS is_on_time,
    (o.order_hour_ist BETWEEN 0 AND 3) AS is_night,
    CASE WHEN o.order_hour_ist BETWEEN 0 AND 3 THEN 'Night' ELSE 'Day' END AS day_night,
    CASE
        WHEN o.order_hour_ist BETWEEN 0 AND 3 THEN '00-04 Night'
        WHEN o.order_hour_ist BETWEEN 4 AND 5 THEN '04-06 Early Morning'
        WHEN o.order_hour_ist BETWEEN 6 AND 21 THEN '06-22 Day'
        ELSE '22-24 Late Evening'
    END AS hour_band,
    FLOOR(DATEDIFF(o.order_date_ist, '2026-08-03') / 7) + 1 AS week_num,
    (o.created_at_ist >= '2026-09-28 00:00:00') AS since_launch,
    COALESCE(r.refund_amount, 0.00) AS refund_amount,
    (o.gmv - COALESCE(r.refund_amount, 0.00)) AS net_gmv,
    c.rider_cost_per_order,
    7.00 AS packaging_cost,
    (0.22 * (o.gmv - o.discount) + o.delivery_fee) AS net_revenue,
    ((0.22 * (o.gmv - o.discount) + o.delivery_fee) - c.rider_cost_per_order - 7.00) AS cm_before_store
FROM orders_dedup o
LEFT JOIN (
    SELECT base_order_id, SUM(refund_amount) AS refund_amount
    FROM refunds_clean
    GROUP BY base_order_id
) r ON o.order_id = r.base_order_id
JOIN cost_rider_by_hour c ON o.order_hour_ist = c.hour
WHERE o.status = 'DELIVERED'
  AND o.is_test_flag = 0;

ALTER TABLE orders_clean
    ADD PRIMARY KEY (order_id),
    ADD INDEX idx_clean_launch_night (since_launch, is_night),
    ADD INDEX idx_clean_city (city),
    ADD INDEX idx_clean_cust (customer_id),
    ADD INDEX idx_clean_store_date (store_id, order_date_ist);

-- Full store-nights calendar since launch (includes zero-order store-nights)
DROP TABLE IF EXISTS store_nights_calendar;
CREATE TABLE store_nights_calendar AS
WITH RECURSIVE dates AS (
    SELECT DATE('2026-09-28') AS night_date
    UNION ALL
    SELECT DATE_ADD(night_date, INTERVAL 1 DAY)
    FROM dates
    WHERE night_date < (SELECT MAX(order_date_ist) FROM orders_clean WHERE since_launch = 1)
)
SELECT s.store_id, s.city, d.night_date, 2300.00 AS night_store_cost
FROM stores s
CROSS JOIN dates d
WHERE LOWER(s.night_enabled) = 'true';

ALTER TABLE store_nights_calendar ADD PRIMARY KEY (store_id, night_date);
