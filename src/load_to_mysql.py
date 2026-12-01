"""Load cleaned Olist tables into MySQL 8.0 and create analytical views.

Usage:
    set MYSQL_USER=root
    set MYSQL_PASSWORD=your_password
    set MYSQL_HOST=localhost
    set MYSQL_PORT=3306
    python -m src.load_to_mysql
"""

from __future__ import annotations

import os
from pathlib import Path
import pandas as pd
import sqlalchemy as sa

from src.config import DATA_PROCESSED_DIR, SQL_DIR


def get_mysql_engine(database: str | None = None) -> sa.Engine:
    """Create a SQLAlchemy MySQL engine from environment variables."""
    user = os.getenv("MYSQL_USER", "root")
    password = os.getenv("MYSQL_PASSWORD", "")
    host = os.getenv("MYSQL_HOST", "localhost")
    port = os.getenv("MYSQL_PORT", "3306")
    db_part = f"/{database}" if database else ""
    url = f"mysql+mysqlconnector://{user}:{password}@{host}:{port}{db_part}?charset=utf8mb4"
    return sa.create_engine(url, pool_pre_ping=True)


def load_tables_to_mysql(
    processed_dir: Path = DATA_PROCESSED_DIR,
    sql_dir: Path = SQL_DIR,
    db_name: str = "olist_retention_db",
) -> None:
    """Create database schema from sql/01_schema_and_load.sql and bulk-load cleaned tables."""
    # 1. Create database if not exists
    root_engine = get_mysql_engine()
    with root_engine.begin() as conn:
        conn.execute(
            sa.text(
                f"CREATE DATABASE IF NOT EXISTS {db_name} "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        )

    # 2. Load cleaned CSVs in dependency-safe order
    db_engine = get_mysql_engine(db_name)
    table_files = {
        "customers_clean": "customers_clean.csv",
        "products_clean": "products_clean.csv",
        "orders_delivered_clean": "orders_delivered_clean.csv",
        "order_items_clean": "order_items_clean.csv",
        "order_payments_clean": "order_payments_clean.csv",
        "order_reviews_clean": "order_reviews_clean.csv",
    }

    for table_name, filename in table_files.items():
        df = pd.read_csv(processed_dir / filename)
        print(f"[MYSQL LOAD] {table_name} ({len(df):,} rows)...")
        df.to_sql(
            name=table_name,
            con=db_engine,
            if_exists="replace",
            index=False,
            chunksize=5000,
        )

    # 3. Create vw_fact_orders_analytical view (from sql/01_schema_and_load.sql)
    schema_sql = (sql_dir / "01_schema_and_load.sql").read_text(encoding="utf-8")
    view_marker = "CREATE VIEW vw_fact_orders_analytical AS"
    view_sql = schema_sql[schema_sql.index(view_marker) :].strip().rstrip(";")
    with db_engine.begin() as conn:
        conn.execute(sa.text("DROP VIEW IF EXISTS vw_fact_orders_analytical"))
        conn.execute(sa.text(view_sql))
    print(f"[OK] All cleaned tables and vw_fact_orders_analytical loaded into MySQL `{db_name}`.")


if __name__ == "__main__":
    load_tables_to_mysql()
