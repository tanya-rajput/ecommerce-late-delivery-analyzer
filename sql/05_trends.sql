-- name: monthly
SELECT purchase_month AS month, COUNT(*) AS orders, 100.0 * AVG(is_late) AS late_pct
FROM f GROUP BY purchase_month ORDER BY purchase_month;

-- name: weekday
SELECT weekday, COUNT(*) AS orders, 100.0 * AVG(is_late) AS late_pct
FROM f GROUP BY weekday ORDER BY weekday;
