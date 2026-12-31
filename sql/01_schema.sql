CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE quality (section TEXT, name TEXT, value INTEGER);
CREATE TABLE order_facts (
    order_id TEXT PRIMARY KEY, customer_unique_id TEXT, customer_state TEXT,
    main_seller_state TEXT, main_category TEXT,
    purchase_date TEXT, purchase_month TEXT, weekday INTEGER,
    days_late INTEGER, is_late INTEGER, delay_bucket TEXT, extreme_flag INTEGER,
    promised_days INTEGER, actual_days INTEGER,
    price REAL, freight REAL, review_score INTEGER,
    approval_days REAL, handover_days REAL, transit_days REAL
);
CREATE TABLE order_links (order_id TEXT, seller_id TEXT, seller_state TEXT, category TEXT);
