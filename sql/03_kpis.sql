-- "f" is the filtered copy of order_facts created by src/queries.py

-- name: kpis
SELECT COUNT(*) AS orders,
       100.0 * AVG(1 - is_late) AS on_time_pct,
       100.0 * AVG(is_late) AS late_pct,
       COALESCE(SUM(is_late), 0) AS late_orders,
       AVG(CASE WHEN is_late = 1 THEN days_late END) AS avg_delay,
       SUM(CASE WHEN is_late = 1 THEN price END) AS late_value,
       SUM(CASE WHEN is_late = 1 THEN freight END) AS late_freight
FROM f;

-- name: late_days
SELECT days_late FROM f WHERE is_late = 1;

-- name: buckets
SELECT delay_bucket, COUNT(*) AS orders FROM f GROUP BY delay_bucket;

-- name: stages
SELECT CASE is_late WHEN 1 THEN 'Late' ELSE 'On time' END AS result,
       AVG(approval_days) AS approval, AVG(handover_days) AS handover, AVG(transit_days) AS transit
FROM f GROUP BY is_late ORDER BY is_late;

-- name: buffer_by_result
SELECT CASE is_late WHEN 1 THEN 'Late' ELSE 'On time' END AS result,
       COUNT(*) AS orders,
       AVG(promised_days) AS avg_promised,
       AVG(actual_days) AS avg_actual,
       AVG(promised_days - actual_days) AS avg_buffer
FROM f GROUP BY is_late ORDER BY is_late;

-- name: buffer_buckets
SELECT CASE WHEN promised_days < 0 THEN '<0'
            WHEN promised_days <= 10 THEN '0-10'
            WHEN promised_days <= 20 THEN '11-20'
            WHEN promised_days <= 30 THEN '21-30'
            ELSE '31+' END AS buffer_bucket,
       COUNT(*) AS orders,
       COALESCE(SUM(is_late), 0) AS late_orders,
       100.0 * AVG(is_late) AS late_pct,
       AVG(promised_days) AS avg_promised,
       AVG(actual_days) AS avg_actual
FROM f GROUP BY buffer_bucket;
