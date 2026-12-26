-- ============================================================================
-- Section 04: Experiment Analysis & Weekly Novelty Check (MySQL 8.0 / 9.x)
-- ============================================================================

USE zippto_night_owl;

-- 1. Randomisation & Pre-Launch Balance Check (SRM + Pre-orders & Pre-GMV)
WITH pre_orders AS (
    SELECT customer_id, COUNT(*) AS pre_orders, SUM(gmv) AS pre_gmv
    FROM orders_clean
    WHERE since_launch = 0
    GROUP BY customer_id
)
SELECT
    e.experiment_group,
    COUNT(*) AS assigned_users,
    ROUND(AVG(COALESCE(p.pre_orders, 0)), 4) AS pre_orders_per_user,
    ROUND(AVG(COALESCE(p.pre_gmv, 0)), 2) AS pre_gmv_per_user
FROM experiment_assignment e
LEFT JOIN pre_orders p ON e.customer_id = p.customer_id
GROUP BY e.experiment_group;

-- 2. Experiment Readout (Conversion, Frequency, AOV, Margin)
WITH user_night AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders,
        SUM(gmv) AS night_gmv,
        SUM(net_revenue) AS night_net_rev,
        SUM(cm_before_store) AS night_cm_before_store
    FROM orders_clean
    WHERE since_launch = 1 AND is_night = 1
    GROUP BY customer_id
)
SELECT
    e.experiment_group,
    COUNT(*) AS assigned_users,
    SUM(CASE WHEN COALESCE(u.night_orders, 0) >= 1 THEN 1 ELSE 0 END) AS converted_users,
    ROUND(100.0 * AVG(CASE WHEN COALESCE(u.night_orders, 0) >= 1 THEN 1 ELSE 0 END), 2) AS conversion_pct,
    COALESCE(SUM(u.night_orders), 0) AS total_night_orders,
    ROUND(AVG(COALESCE(u.night_orders, 0)), 4) AS night_orders_per_user,
    ROUND(SUM(u.night_gmv) / SUM(u.night_orders), 2) AS night_aov,
    ROUND(SUM(u.night_net_rev) / SUM(u.night_orders), 2) AS net_rev_per_order,
    ROUND(SUM(u.night_cm_before_store) / SUM(u.night_orders), 2) AS cm_before_store_per_order,
    ROUND(AVG(COALESCE(u.night_cm_before_store, 0)), 2) AS cm_before_store_per_user
FROM experiment_assignment e
LEFT JOIN user_night u ON e.customer_id = u.customer_id
GROUP BY e.experiment_group;

-- 3. Weekly Novelty Check (Weeks 9 to 16)
WITH group_sizes AS (
    SELECT experiment_group, COUNT(*) AS n_users
    FROM experiment_assignment
    GROUP BY experiment_group
),
weekly_orders AS (
    SELECT o.week_num, e.experiment_group, COUNT(*) AS orders
    FROM orders_clean o
    JOIN experiment_assignment e ON o.customer_id = e.customer_id
    WHERE o.since_launch = 1 AND o.is_night = 1
    GROUP BY o.week_num, e.experiment_group
)
SELECT
    w.week_num,
    MAX(CASE WHEN w.experiment_group = 'free_delivery' THEN w.orders END) AS fd_orders,
    MAX(CASE WHEN w.experiment_group = 'control' THEN w.orders END) AS ct_orders,
    ROUND(MAX(CASE WHEN w.experiment_group = 'free_delivery' THEN 1.0 * w.orders / g.n_users END), 5) AS fd_orders_per_user,
    ROUND(MAX(CASE WHEN w.experiment_group = 'control' THEN 1.0 * w.orders / g.n_users END), 5) AS ct_orders_per_user,
    ROUND(
        100.0 * (
            MAX(CASE WHEN w.experiment_group = 'free_delivery' THEN 1.0 * w.orders / g.n_users END)
            - MAX(CASE WHEN w.experiment_group = 'control' THEN 1.0 * w.orders / g.n_users END)
        ) / MAX(CASE WHEN w.experiment_group = 'control' THEN 1.0 * w.orders / g.n_users END),
        2
    ) AS freq_lift_pct
FROM weekly_orders w
JOIN group_sizes g ON w.experiment_group = g.experiment_group
GROUP BY w.week_num
ORDER BY w.week_num;
