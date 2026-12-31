CREATE INDEX idx_items ON stg_items(order_id);
CREATE INDEX idx_reviews ON stg_reviews(order_id);
CREATE INDEX idx_products ON stg_products(product_id);
CREATE INDEX idx_sellers ON stg_sellers(seller_id);
CREATE INDEX idx_customers ON stg_customers(customer_id);

CREATE TEMP TABLE item_info AS
SELECT i.order_id, i.order_item_id, i.seller_id, i.price, i.freight_value,
       COALESCE(s.seller_state, 'Unknown') AS seller_state,
       COALESCE(t.product_category_name_english, 'Unknown') AS category
FROM stg_items i
LEFT JOIN stg_sellers s ON s.seller_id = i.seller_id
LEFT JOIN stg_products p ON p.product_id = i.product_id
LEFT JOIN stg_translation t ON t.product_category_name = p.product_category_name;
CREATE INDEX idx_item_info ON item_info(order_id, order_item_id);

-- One row per order BEFORE joining, so nothing is double counted
CREATE TEMP TABLE item_totals AS
SELECT order_id, SUM(price) AS price, SUM(freight_value) AS freight
FROM item_info GROUP BY order_id;
CREATE INDEX idx_totals ON item_totals(order_id);

CREATE TEMP TABLE first_item AS
SELECT order_id, seller_state, category FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY order_item_id IS NULL, order_item_id) AS n
    FROM item_info) WHERE n = 1;
CREATE INDEX idx_first ON first_item(order_id);

CREATE TEMP TABLE latest_review AS
SELECT order_id, review_score FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY order_id
        ORDER BY review_answer_timestamp DESC, review_creation_date DESC, review_id DESC) AS n
    FROM stg_reviews) WHERE n = 1;
CREATE INDEX idx_latest ON latest_review(order_id);

INSERT INTO order_facts
WITH base AS (
    SELECT *,
           CAST(julianday(date(order_delivered_customer_date))
                - julianday(date(order_estimated_delivery_date)) AS INTEGER) AS days_late,
           CAST(julianday(date(order_estimated_delivery_date))
                - julianday(date(order_purchase_timestamp)) AS INTEGER) AS promised_days,
           CAST(julianday(date(order_delivered_customer_date))
                - julianday(date(order_purchase_timestamp)) AS INTEGER) AS actual_days
    FROM stg_orders
    WHERE order_status = 'delivered'
      AND order_purchase_timestamp IS NOT NULL
      AND order_delivered_customer_date IS NOT NULL
      AND order_estimated_delivery_date IS NOT NULL
      AND order_delivered_customer_date >= order_purchase_timestamp
)
SELECT b.order_id, c.customer_unique_id, COALESCE(c.customer_state, 'Unknown'),
       COALESCE(f.seller_state, 'Unknown'), COALESCE(f.category, 'Unknown'),
       date(b.order_purchase_timestamp), strftime('%Y-%m', b.order_purchase_timestamp),
       (CAST(strftime('%w', b.order_purchase_timestamp) AS INTEGER) + 6) % 7,
       b.days_late, b.days_late > 0,
       CASE WHEN b.days_late <= 0 THEN 'On time/Early' WHEN b.days_late <= 3 THEN '1-3'
            WHEN b.days_late <= 7 THEN '4-7' WHEN b.days_late <= 14 THEN '8-14' ELSE '15+' END,
       b.days_late > :extreme_days,
       b.promised_days, b.actual_days,
       t.price, t.freight, r.review_score,
       CASE WHEN order_approved_at >= order_purchase_timestamp
            THEN julianday(order_approved_at) - julianday(order_purchase_timestamp) END,
       CASE WHEN order_delivered_carrier_date >= order_approved_at
            THEN julianday(order_delivered_carrier_date) - julianday(order_approved_at) END,
       CASE WHEN order_delivered_customer_date >= order_delivered_carrier_date
            THEN julianday(order_delivered_customer_date) - julianday(order_delivered_carrier_date) END
FROM base b
LEFT JOIN stg_customers c ON c.customer_id = b.customer_id
LEFT JOIN item_totals t ON t.order_id = b.order_id
LEFT JOIN first_item f ON f.order_id = b.order_id
LEFT JOIN latest_review r ON r.order_id = b.order_id
ORDER BY b.order_id;

INSERT INTO order_links
SELECT DISTINCT order_id, seller_id, seller_state, category FROM item_info
WHERE order_id IN (SELECT order_id FROM order_facts)
ORDER BY order_id, seller_id, category;
CREATE INDEX idx_links ON order_links(order_id);
