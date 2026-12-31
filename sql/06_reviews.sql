-- name: review_by_result
SELECT CASE is_late WHEN 1 THEN 'Late' ELSE 'On time' END AS result,
       COUNT(*) AS orders, COUNT(review_score) AS reviewed_orders, AVG(review_score) AS avg_score
FROM f GROUP BY is_late ORDER BY is_late;

-- name: review_by_bucket
SELECT delay_bucket, COUNT(*) AS orders, COUNT(review_score) AS reviewed_orders,
       AVG(review_score) AS avg_score
FROM f GROUP BY delay_bucket;

-- name: review_dist
SELECT CASE is_late WHEN 1 THEN 'Late' ELSE 'On time' END AS result,
       review_score AS score,
       COUNT(*) AS orders
FROM f WHERE review_score IS NOT NULL
GROUP BY is_late, review_score
ORDER BY is_late, review_score;

-- name: repeat_customers
WITH customer_orders AS (
    SELECT customer_unique_id,
           is_late,
           ROW_NUMBER() OVER (
               PARTITION BY customer_unique_id
               ORDER BY purchase_date, order_id
           ) AS rn,
           COUNT(*) OVER (PARTITION BY customer_unique_id) AS total_orders
    FROM f
    WHERE customer_unique_id IS NOT NULL
)
SELECT CASE is_late WHEN 1 THEN 'Late' ELSE 'On time' END AS first_result,
       COUNT(*) AS customers,
       SUM(CASE WHEN total_orders >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
       100.0 * AVG(CASE WHEN total_orders >= 2 THEN 1.0 ELSE 0.0 END) AS repeat_pct
FROM customer_orders
WHERE rn = 1
GROUP BY is_late
ORDER BY is_late;
