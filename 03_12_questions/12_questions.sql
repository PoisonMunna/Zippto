-- ============================================================================
-- Section 03: The 12 Business Questions (MySQL 8.0 / 9.x)
-- Definitions:
--   Night        = 00:00 to 03:59:59 IST (HOUR(created_at_ist) BETWEEN 0 AND 3)
--   Day          = all other hours (04:00 to 23:59:59 IST)
--   Since launch = created_at_ist >= '2026-09-28 00:00:00'
-- ============================================================================

USE zippto_night_owl;

-- Q1: How many delivered orders are there after cleaning (all 16 weeks)?
SELECT COUNT(*) AS clean_delivered_orders
FROM orders_clean;

-- Q2: What is the net GMV (GMV minus refunds) by city since launch? Rank the cities.
SELECT
    city,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_amount), 2) AS total_refunds,
    ROUND(SUM(net_gmv), 2) AS net_gmv,
    RANK() OVER (ORDER BY SUM(net_gmv) DESC) AS city_rank
FROM orders_clean
WHERE since_launch = 1
GROUP BY city
ORDER BY net_gmv DESC;

-- Q3: What share of orders since launch are night orders (%)?
SELECT
    SUM(is_night) AS night_orders,
    COUNT(*) AS total_orders_since_launch,
    ROUND(100.0 * SUM(is_night) / COUNT(*), 2) AS night_order_share_pct
FROM orders_clean
WHERE since_launch = 1;

-- Q4: What is the average order value (GMV) of night orders and of day orders since launch?
SELECT
    day_night,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS avg_order_value_gmv
FROM orders_clean
WHERE since_launch = 1
GROUP BY day_night
ORDER BY day_night;

-- Q5: What is the on-time % (delivered within promised minutes) for night and day orders since launch?
SELECT
    day_night,
    COUNT(*) AS orders,
    SUM(is_on_time) AS on_time_orders,
    ROUND(100.0 * AVG(is_on_time), 2) AS on_time_pct
FROM orders_clean
WHERE since_launch = 1
GROUP BY day_night
ORDER BY day_night;

-- Q6: Contribution margin per order for night and day orders since launch
WITH store_night_costs AS (
    SELECT SUM(night_store_cost) AS total_night_store_cost
    FROM store_nights_calendar
)
SELECT
    o.day_night,
    COUNT(*) AS orders,
    ROUND(SUM(o.net_revenue), 2) AS total_net_revenue,
    ROUND(SUM(o.rider_cost_per_order), 2) AS total_rider_cost,
    ROUND(SUM(o.packaging_cost), 2) AS total_packaging_cost,
    ROUND(CASE WHEN o.day_night = 'Night' THEN snc.total_night_store_cost ELSE 0.00 END, 2) AS total_night_store_cost,
    ROUND(SUM(o.cm_before_store) - CASE WHEN o.day_night = 'Night' THEN snc.total_night_store_cost ELSE 0.00 END, 2) AS total_contribution_margin,
    ROUND((SUM(o.cm_before_store) - CASE WHEN o.day_night = 'Night' THEN snc.total_night_store_cost ELSE 0.00 END) / COUNT(*), 2) AS contribution_margin_per_order
FROM orders_clean o
CROSS JOIN store_night_costs snc
WHERE o.since_launch = 1
GROUP BY o.day_night, snc.total_night_store_cost
ORDER BY o.day_night;

-- Q7: Which city has the most negative contribution margin per night order?
WITH city_store_costs AS (
    SELECT city, SUM(night_store_cost) AS night_store_cost
    FROM store_nights_calendar
    GROUP BY city
)
SELECT
    o.city,
    COUNT(*) AS night_orders,
    ROUND(SUM(o.cm_before_store), 2) AS cm_before_store_cost,
    ROUND(c.night_store_cost, 2) AS night_store_cost,
    ROUND(SUM(o.cm_before_store) - c.night_store_cost, 2) AS total_night_cm,
    ROUND((SUM(o.cm_before_store) - c.night_store_cost) / COUNT(*), 2) AS cm_per_night_order
FROM orders_clean o
JOIN city_store_costs c ON o.city = c.city
WHERE o.since_launch = 1
  AND o.is_night = 1
GROUP BY o.city, c.night_store_cost
ORDER BY cm_per_night_order ASC;

-- Q8: Night repeat rate: of customers with >=1 night order since launch, what % placed 2 or more?
WITH cust_night AS (
    SELECT customer_id, COUNT(*) AS night_order_count
    FROM orders_clean
    WHERE since_launch = 1
      AND is_night = 1
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers,
    SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) AS repeat_customers_2plus,
    ROUND(100.0 * SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_repeat_rate_pct
FROM cust_night;

-- Q9: Refund rate (refunded GMV as % of GMV) for night and day orders since launch
SELECT
    day_night,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_amount), 2) AS refunded_gmv,
    ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 2) AS refund_rate_pct
FROM orders_clean
WHERE since_launch = 1
GROUP BY day_night
ORDER BY day_night;

-- Q10: How many duplicate order rows did you remove?
SELECT COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_order_rows_removed
FROM orders_raw;

-- Q11: How many raw rows have timestamps stamped in UTC?
SELECT COUNT(*) AS raw_rows_in_utc
FROM orders_raw
WHERE created_at LIKE '%Z';

-- Q12: Experiment: night orders per assigned user in free_delivery vs control since launch, and % lift
WITH user_night_orders AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM orders_clean
    WHERE since_launch = 1
      AND is_night = 1
    GROUP BY customer_id
),
group_metrics AS (
    SELECT
        e.experiment_group,
        COUNT(*) AS assigned_users,
        COALESCE(SUM(u.night_orders), 0) AS total_night_orders,
        AVG(COALESCE(u.night_orders, 0)) AS night_orders_per_user
    FROM experiment_assignment e
    LEFT JOIN user_night_orders u ON e.customer_id = u.customer_id
    GROUP BY e.experiment_group
)
SELECT
    experiment_group,
    assigned_users,
    total_night_orders,
    ROUND(night_orders_per_user, 4) AS night_orders_per_user,
    ROUND(
        100.0 * (
            MAX(CASE WHEN experiment_group = 'free_delivery' THEN night_orders_per_user END) OVER ()
            - MAX(CASE WHEN experiment_group = 'control' THEN night_orders_per_user END) OVER ()
        ) / MAX(CASE WHEN experiment_group = 'control' THEN night_orders_per_user END) OVER (),
        2
    ) AS pct_lift_free_vs_control
FROM group_metrics
ORDER BY experiment_group;
