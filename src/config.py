"""Central configuration for the E-Commerce Customer Retention & Churn Analysis project."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_RAW_DIR = PROJECT_ROOT / "data" / "raw"
DATA_PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
POWERBI_EXPORT_DIR = PROJECT_ROOT / "data" / "powerbi_exports"
REPORTS_DIR = PROJECT_ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
SQL_DIR = PROJECT_ROOT / "sql"
NOTEBOOKS_DIR = PROJECT_ROOT / "notebooks"

# Business rules & analytical parameters
VALID_ORDER_STATUSES = ("delivered",)
CHURN_INACTIVITY_DAYS = 180  # Customers with no delivered purchase in >180 days are labeled Churned
AT_RISK_INACTIVITY_DAYS = 90  # Customers inactive 91-180 days are At-Risk (pre-churn)
RANDOM_SEED = 42

# Raw Olist dataset filenames
RAW_FILES = {
    "orders": "olist_orders_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
    "products": "olist_products_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}

for _dir in (DATA_RAW_DIR, DATA_PROCESSED_DIR, POWERBI_EXPORT_DIR, FIGURES_DIR):
    _dir.mkdir(parents=True, exist_ok=True)
