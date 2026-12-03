import argparse
import sqlite3
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "data" / "sales_million.csv"
DB_PATH = BASE_DIR / "data" / "analytics.db"
BATCH_SIZE = 25_000


def drop_indexes(connection):
    for name in ("idx_sales_sale_date", "idx_sales_region", "idx_sales_region_channel"):
        connection.execute("DROP INDEX IF EXISTS {}".format(name))


def create_sales_table(connection):
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS sales (
            order_id INTEGER,
            line_id INTEGER,
            sale_date TEXT,
            region TEXT,
            channel TEXT,
            category TEXT,
            product TEXT,
            quantity INTEGER,
            unit_price REAL,
            discount REAL,
            revenue REAL
        )
        """
    )


def load_to_sqlite(csv_path=CSV_PATH, db_path=DB_PATH, batch_size=BATCH_SIZE):
    csv_path = Path(csv_path)
    db_path = Path(db_path)
    if not csv_path.exists():
        raise FileNotFoundError(
            "CSV не найден: {}. Запустите py day09/generate_sales.py".format(csv_path)
        )

    db_path.parent.mkdir(parents=True, exist_ok=True)
    required_columns = [
        "order_id", "line_id", "sale_date", "region", "channel",
        "category", "product", "quantity", "unit_price", "discount", "revenue",
    ]

    source_rows = 0
    source_revenue = 0.0
    reader = pd.read_csv(csv_path, chunksize=batch_size)
    with sqlite3.connect(db_path) as connection:
        drop_indexes(connection)
        connection.execute("DROP TABLE IF EXISTS sales")
        create_sales_table(connection)

        for chunk_number, chunk in enumerate(reader, start=1):
            missing = sorted(set(required_columns).difference(chunk.columns))
            if missing:
                raise ValueError("В CSV отсутствуют поля: {}".format(", ".join(missing)))
            source_rows += len(chunk)
            source_revenue += float(chunk["revenue"].sum())
            chunk[required_columns].to_sql(
                "sales",
                connection,
                if_exists="append",
                index=False,
                chunksize=batch_size,
            )
            print("Загружен батч {:,}: {:,} строк".format(chunk_number, source_rows))

        db_rows = int(connection.execute("SELECT COUNT(*) FROM sales").fetchone()[0])
        db_revenue = float(connection.execute(
            "SELECT COALESCE(SUM(revenue), 0) FROM sales"
        ).fetchone()[0])
        db_orders = int(connection.execute(
            "SELECT COUNT(DISTINCT order_id) FROM sales"
        ).fetchone()[0])

    balance_ok = db_rows == source_rows
    revenue_ok = abs(db_revenue - source_revenue) < 0.01
    print("Контроль строк CSV: {:,}".format(source_rows))
    print("Контроль строк SQLite: {:,}".format(db_rows))
    print("Баланс строк: {}".format("OK" if balance_ok else "ОШИБКА"))
    print("Контроль выручки: {}".format("OK" if revenue_ok else "ОШИБКА"))
    print("Уникальных заказов в SQLite: {:,}".format(db_orders))
    print("База данных: {}".format(db_path))

    if not balance_ok or not revenue_ok:
        raise RuntimeError("Контроль загрузки не пройден")

    return {
        "source_rows": source_rows,
        "db_rows": db_rows,
        "source_revenue": source_revenue,
        "db_revenue": db_revenue,
        "db_orders": db_orders,
        "balance_ok": balance_ok,
        "revenue_ok": revenue_ok,
    }


def parse_args():
    parser = argparse.ArgumentParser(description="Пакетная загрузка CSV в SQLite.")
    parser.add_argument("--input", type=Path, default=CSV_PATH)
    parser.add_argument("--database", type=Path, default=DB_PATH)
    parser.add_argument("--batch-size", type=int, default=BATCH_SIZE)
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    if args.batch_size <= 0:
        raise ValueError("--batch-size должен быть больше нуля")
    load_to_sqlite(args.input, args.database, args.batch_size)
