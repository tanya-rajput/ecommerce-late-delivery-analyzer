-- "Worst" = highest late %. Ties: more orders first.
-- DISTINCT makes each order count once per group.

-- name: seller_states
SELECT seller_state, COUNT(*) AS orders, SUM(is_late) AS late_orders, 100.0 * AVG(is_late) AS late_pct
FROM (SELECT DISTINCT l.seller_state, f.order_id, f.is_late FROM f JOIN order_links l USING (order_id))
GROUP BY seller_state HAVING COUNT(*) >= :min_orders
ORDER BY late_pct DESC, orders DESC, seller_state;

-- name: customer_states
SELECT customer_state, COUNT(*) AS orders, SUM(is_late) AS late_orders, 100.0 * AVG(is_late) AS late_pct
FROM f GROUP BY customer_state HAVING COUNT(*) >= :min_orders
ORDER BY late_pct DESC, orders DESC, customer_state;

-- name: categories
SELECT category, COUNT(*) AS orders, SUM(is_late) AS late_orders, 100.0 * AVG(is_late) AS late_pct
FROM (SELECT DISTINCT l.category, f.order_id, f.is_late FROM f JOIN order_links l USING (order_id))
GROUP BY category HAVING COUNT(*) >= :min_orders
ORDER BY late_pct DESC, orders DESC, category;

-- name: sellers
SELECT seller_id, seller_state, COUNT(*) AS orders, SUM(is_late) AS late_orders,
       100.0 * AVG(is_late) AS late_pct
FROM (SELECT DISTINCT l.seller_id, l.seller_state, f.order_id, f.is_late
      FROM f JOIN order_links l USING (order_id))
GROUP BY seller_id, seller_state HAVING COUNT(*) >= :min_orders
ORDER BY late_pct DESC, orders DESC, seller_id LIMIT 25;

-- name: routes
SELECT seller_state, customer_state, COUNT(*) AS orders, SUM(is_late) AS late_orders,
       100.0 * AVG(is_late) AS late_pct
FROM (SELECT DISTINCT l.seller_state, f.customer_state, f.order_id, f.is_late
      FROM f JOIN order_links l USING (order_id))
GROUP BY seller_state, customer_state HAVING COUNT(*) >= :min_orders;
