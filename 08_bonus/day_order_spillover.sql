-- ============================================================================
-- Section 08 (Bonus 1): Do Night Users Order More During the Day Too? (MySQL)
-- ============================================================================

USE zippto_night_owl;

-- 1. Causal check: Day orders/user in free_delivery vs control since launch
WITH day_orders AS (
    SELECT customer_id, COUNT(*) AS day_orders
    FROM orders_clean
    WHERE since_launch = 1 AND is_night = 0
    GROUP BY customer_id
)
SELECT
    e.experiment_group,
    COUNT(*) AS assigned_users,
    ROUND(AVG(COALESCE(d.day_orders, 0)), 4) AS post_day_orders_per_user
FROM experiment_assignment e
LEFT JOIN day_orders d ON e.customer_id = d.customer_id
GROUP BY e.experiment_group;

-- 2. Difference-in-Differences (DiD): Night adopters vs Non-adopters
WITH user_activity AS (
    SELECT
        c.customer_id,
        SUM(CASE WHEN o.since_launch = 0 THEN 1 ELSE 0 END) AS pre_orders,
        SUM(CASE WHEN o.since_launch = 1 AND o.is_night = 0 THEN 1 ELSE 0 END) AS post_day_orders,
        MAX(CASE WHEN o.since_launch = 1 AND o.is_night = 1 THEN 1 ELSE 0 END) AS is_night_adopter
    FROM customers c
    LEFT JOIN orders_clean o ON c.customer_id = o.customer_id
    GROUP BY c.customer_id
)
SELECT
    is_night_adopter,
    COUNT(*) AS users,
    ROUND(AVG(pre_orders), 4) AS avg_pre_orders,
    ROUND(AVG(post_day_orders), 4) AS avg_post_day_orders,
    ROUND(AVG(post_day_orders - pre_orders), 4) AS avg_day_order_change
FROM user_activity
GROUP BY is_night_adopter;
