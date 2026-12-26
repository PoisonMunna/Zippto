-- ============================================================================
-- Section 05: Power BI Views in MySQL
-- ============================================================================

USE zippto_night_owl;

CREATE OR REPLACE VIEW vw_pbi_orders AS
SELECT
    o.order_id, o.customer_id, o.store_id, s.night_enabled,
    o.rider_id, o.city, o.created_at_ist, o.order_date_ist, o.order_hour_ist,
    CASE WHEN o.since_launch = 1 THEN 'Post-Launch (Wk 9-16)' ELSE 'Pre-Launch (Wk 1-8)' END AS launch_phase,
    o.since_launch, o.day_night, o.hour_band, o.week_num, o.is_night,
    o.promo_code, e.experiment_group,
    o.gmv, o.discount, o.delivery_fee, o.refund_amount, o.net_gmv,
    o.promised_minutes, o.delivered_minutes, o.is_on_time,
    o.net_revenue, o.rider_cost_per_order, o.packaging_cost, o.cm_before_store
FROM orders_clean o
JOIN stores s ON o.store_id = s.store_id
LEFT JOIN experiment_assignment e ON o.customer_id = e.customer_id;

CREATE OR REPLACE VIEW vw_pbi_store_nights AS
SELECT
    snc.store_id, snc.city, snc.night_date, snc.night_store_cost,
    COUNT(o.order_id) AS night_orders,
    COALESCE(SUM(o.gmv), 0.00) AS gross_gmv,
    COALESCE(SUM(o.net_gmv), 0.00) AS net_gmv,
    COALESCE(SUM(o.net_revenue), 0.00) AS net_revenue,
    COALESCE(SUM(o.rider_cost_per_order), 0.00) AS rider_cost,
    COALESCE(SUM(o.packaging_cost), 0.00) AS packaging_cost,
    COALESCE(SUM(o.cm_before_store), 0.00) - snc.night_store_cost AS total_contribution_margin
FROM store_nights_calendar snc
LEFT JOIN orders_clean o
    ON snc.store_id = o.store_id
   AND snc.night_date = o.order_date_ist
   AND o.since_launch = 1
   AND o.is_night = 1
GROUP BY snc.store_id, snc.city, snc.night_date, snc.night_store_cost;

CREATE OR REPLACE VIEW vw_pbi_experiment_users AS
SELECT
    e.customer_id, c.city, e.experiment_group, e.assigned_at,
    COUNT(CASE WHEN o.since_launch = 1 AND o.is_night = 1 THEN 1 END) AS night_orders_since_launch,
    COUNT(CASE WHEN o.since_launch = 1 AND o.is_night = 0 THEN 1 END) AS day_orders_since_launch,
    COALESCE(SUM(CASE WHEN o.since_launch = 1 AND o.is_night = 1 THEN o.net_gmv END), 0.00) AS night_net_gmv,
    COALESCE(SUM(CASE WHEN o.since_launch = 1 AND o.is_night = 1 THEN o.cm_before_store END), 0.00) AS night_cm_before_store
FROM experiment_assignment e
JOIN customers c ON e.customer_id = c.customer_id
LEFT JOIN orders_clean o ON e.customer_id = o.customer_id
GROUP BY e.customer_id, c.city, e.experiment_group, e.assigned_at;
