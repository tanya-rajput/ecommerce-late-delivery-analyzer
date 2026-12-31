"""All paths, column lists and business rules in one place."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
DB_PATH = Path(os.getenv("DELIVERY_DB_PATH", ROOT / "data" / "processed" / "delivery.db"))
SQL_DIR = ROOT / "sql"
LOG_DIR = ROOT / "logs"

SCHEMA_VERSION = "2"
MAX_DB_MB = 50
MIN_ORDERS = 30
EXTREME_DAYS = 30
MONTH_MIN_ORDERS = 100
AI_MAX_CALLS = 5
AI_TIMEOUT_MS = 20_000
BUCKETS = ["On time/Early", "1-3", "4-7", "8-14", "15+"]
BUFFER_BUCKETS = ["<0", "0-10", "11-20", "21-30", "31+"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
GEOJSON_PATH = ROOT / "app" / "assets" / "brazil_states.geojson"
BRAZIL_STATE_NAMES = {
    "AC": "Acre", "AL": "Alagoas", "AP": "Amapá", "AM": "Amazonas", "BA": "Bahia",
    "CE": "Ceará", "DF": "Distrito Federal", "ES": "Espírito Santo", "GO": "Goiás",
    "MA": "Maranhão", "MT": "Mato Grosso", "MS": "Mato Grosso do Sul", "MG": "Minas Gerais",
    "PA": "Pará", "PB": "Paraíba", "PR": "Paraná", "PE": "Pernambuco", "PI": "Piauí",
    "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte", "RS": "Rio Grande do Sul",
    "RO": "Rondônia", "RR": "Roraima", "SC": "Santa Catarina", "SP": "São Paulo",
    "SE": "Sergipe", "TO": "Tocantins", "Unknown": "Unknown",
}
STATE_NAMES = BRAZIL_STATE_NAMES
CREDIT = "Data: E-Commerce Delivery Public Dataset (CC BY-NC-SA 4.0), non-commercial use only."

# table name -> (file name, required columns, primary key)
TABLES = {
    "orders": ("olist_orders_dataset.csv",
               ["order_id", "customer_id", "order_status", "order_purchase_timestamp",
                "order_approved_at", "order_delivered_carrier_date",
                "order_delivered_customer_date", "order_estimated_delivery_date"],
               ["order_id"]),
    "items": ("olist_order_items_dataset.csv",
              ["order_id", "order_item_id", "product_id", "seller_id", "price", "freight_value"],
              ["order_id", "order_item_id"]),
    "customers": ("olist_customers_dataset.csv",
                  ["customer_id", "customer_unique_id", "customer_city", "customer_state"],
                  ["customer_id"]),
    "sellers": ("olist_sellers_dataset.csv",
                ["seller_id", "seller_city", "seller_state"], ["seller_id"]),
    "reviews": ("olist_order_reviews_dataset.csv",
                ["review_id", "order_id", "review_score", "review_creation_date",
                 "review_answer_timestamp"],
                ["review_id", "order_id"]),
    "products": ("olist_products_dataset.csv",
                 ["product_id", "product_category_name"], ["product_id"]),
    "translation": ("product_category_name_translation.csv",
                    ["product_category_name", "product_category_name_english"],
                    ["product_category_name"]),
}
