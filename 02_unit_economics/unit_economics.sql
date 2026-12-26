-- ============================================================================
-- Section 02: Unit Economics Margin Build-Up (MySQL 8.0 / 9.x)
-- GMV -> Net Revenue after Discounts -> Rider -> Packaging -> Night Store Cost
-- ============================================================================

USE zippto_night_owl;

-- 1. Margin build-up by Hour Band (Since Launch)
WITH store_cost AS (
    SELECT SUM(night_store_cost) AS total_night_store_cost
    FROM store_nights_calendar
)
SELECT
    o.hour_band,
    COUNT(*) AS orders,
    ROUND(AVG(o.gmv), 2) AS avg_gmv,
    ROUND(AVG(o.discount), 2) AS avg_discount,
    ROUND(AVG(o.delivery_fee), 2) AS avg_delivery_fee,
    ROUND(AVG(o.net_revenue), 2) AS avg_net_revenue,
    ROUND(AVG(o.rider_cost_per_order), 2) AS avg_rider_cost,
    ROUND(AVG(o.packaging_cost), 2) AS avg_packaging_cost,
    ROUND(CASE WHEN o.hour_band = '00-04 Night' THEN sc.total_night_store_cost / COUNT(*) ELSE 0.00 END, 2) AS avg_night_store_cost,
    ROUND((SUM(o.cm_before_store) - CASE WHEN o.hour_band = '00-04 Night' THEN sc.total_night_store_cost ELSE 0.00 END) / COUNT(*), 2) AS cm_per_order,
    ROUND(SUM(o.cm_before_store) - CASE WHEN o.hour_band = '00-04 Night' THEN sc.total_night_store_cost ELSE 0.00 END, 2) AS total_cm
FROM orders_clean o
CROSS JOIN store_cost sc
WHERE o.since_launch = 1
GROUP BY o.hour_band, sc.total_night_store_cost
ORDER BY o.hour_band;

-- 2. Margin build-up by City (All Hours Since Launch)
WITH city_store_cost AS (
    SELECT city, SUM(night_store_cost) AS city_night_store_cost
    FROM store_nights_calendar
    GROUP BY city
)
SELECT
    o.city,
    COUNT(*) AS orders,
    ROUND(AVG(o.gmv), 2) AS avg_gmv,
    ROUND(AVG(o.net_revenue), 2) AS avg_net_revenue,
    ROUND(AVG(o.rider_cost_per_order), 2) AS avg_rider_cost,
    ROUND(AVG(o.packaging_cost), 2) AS avg_packaging_cost,
    ROUND(csc.city_night_store_cost / COUNT(*), 2) AS avg_night_store_cost,
    ROUND((SUM(o.cm_before_store) - csc.city_night_store_cost) / COUNT(*), 2) AS cm_per_order,
    ROUND(SUM(o.cm_before_store) - csc.city_night_store_cost, 2) AS total_cm
FROM orders_clean o
JOIN city_store_cost csc ON o.city = csc.city
WHERE o.since_launch = 1
GROUP BY o.city, csc.city_night_store_cost
ORDER BY cm_per_order DESC;

-- 3. Margin build-up by City x Hour Band (Since Launch)
WITH city_store_cost AS (
    SELECT city, SUM(night_store_cost) AS city_night_store_cost
    FROM store_nights_calendar
    GROUP BY city
)
SELECT
    o.city,
    o.hour_band,
    COUNT(*) AS orders,
    ROUND(AVG(o.gmv), 2) AS avg_gmv,
    ROUND(AVG(o.net_revenue), 2) AS avg_net_revenue,
    ROUND(AVG(o.rider_cost_per_order), 2) AS avg_rider_cost,
    ROUND(AVG(o.packaging_cost), 2) AS avg_packaging_cost,
    ROUND(CASE WHEN o.hour_band = '00-04 Night' THEN csc.city_night_store_cost / COUNT(*) ELSE 0.00 END, 2) AS avg_night_store_cost,
    ROUND((SUM(o.cm_before_store) - CASE WHEN o.hour_band = '00-04 Night' THEN csc.city_night_store_cost ELSE 0.00 END) / COUNT(*), 2) AS cm_per_order,
    ROUND(SUM(o.cm_before_store) - CASE WHEN o.hour_band = '00-04 Night' THEN csc.city_night_store_cost ELSE 0.00 END, 2) AS total_cm
FROM orders_clean o
JOIN city_store_cost csc ON o.city = csc.city
WHERE o.since_launch = 1
GROUP BY o.city, o.hour_band, csc.city_night_store_cost
ORDER BY o.city, o.hour_band;
