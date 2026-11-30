import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "shop.db"
CHARTS_DIR = BASE_DIR / "charts"


def load_data():
    if not DB_PATH.exists():
        raise FileNotFoundError("shop.db не найдена. Запустите setup_db.py")

    with sqlite3.connect(DB_PATH) as connection:
        query = """
        SELECT s.id, s.sale_date, p.name AS product, p.category,
               p.price, s.quantity,
               p.price * s.quantity AS revenue
        FROM sales s
        JOIN products p ON p.id = s.product_id
        """
        data = pd.read_sql_query(query, connection)

    data["sale_date"] = pd.to_datetime(data["sale_date"])
    return data


def calculate_metrics(data):
    return {
        "revenue": float(data["revenue"].sum()),
        "orders": int(data["id"].nunique()),
        "units": int(data["quantity"].sum()),
        "average_order": float(data["revenue"].mean()),
        "products": int(data["product"].nunique()),
    }


def create_charts(data):
    CHARTS_DIR.mkdir(exist_ok=True)

    product_sales = (
        data.groupby("product", as_index=False)["revenue"]
        .sum()
        .sort_values("revenue", ascending=False)
    )
    plt.figure(figsize=(10, 6))
    plt.barh(product_sales["product"].head(10), product_sales["revenue"].head(10))
    plt.gca().invert_yaxis()
    plt.title("Топ-10 товаров по выручке")
    plt.xlabel("Выручка")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "products.png", dpi=150)
    plt.close()

    category_sales = data.groupby("category", as_index=False)["revenue"].sum()
    plt.figure(figsize=(8, 8))
    plt.pie(
        category_sales["revenue"],
        labels=category_sales["category"],
        autopct="%1.1f%%",
        startangle=90,
    )
    plt.title("Доля категорий в выручке")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "categories.png", dpi=150)
    plt.close()

    daily_sales = data.groupby("sale_date", as_index=False)["revenue"].sum()
    plt.figure(figsize=(11, 6))
    plt.plot(daily_sales["sale_date"], daily_sales["revenue"], marker="o")
    plt.title("Динамика выручки по дням")
    plt.xlabel("Дата")
    plt.ylabel("Выручка")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "daily.png", dpi=150)
    plt.close()


def print_summary(data):
    metrics = calculate_metrics(data)
    print("=== Аналитика интернет-магазина ===")
    print(f"Общая выручка: {metrics['revenue']:,.0f}")
    print(f"Количество продаж: {metrics['orders']}")
    print(f"Продано единиц: {metrics['units']}")
    print(f"Средний чек: {metrics['average_order']:,.0f}")
    print(f"Количество товаров: {metrics['products']}")


if __name__ == "__main__":
    sales_data = load_data()
    print_summary(sales_data)
    create_charts(sales_data)
