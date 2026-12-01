import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "sales_100k.csv"
CHARTS_DIR = BASE_DIR / "charts"


def load_data(path=DATA_PATH):
    if not path.exists():
        raise FileNotFoundError(
            f"Данные не найдены: {path}. Запустите py day06/generate_sales.py"
        )
    data = pd.read_csv(path)
    data["sale_date"] = pd.to_datetime(data["sale_date"])
    return data


def calculate_metrics(data):
    if data.empty:
        return {
            "revenue": 0.0,
            "rows": 0,
            "orders": 0,
            "units": 0,
            "average_order": 0.0,
        }
    return {
        "revenue": float(data["revenue"].sum()),
        "rows": int(len(data)),
        "orders": int(data["order_id"].nunique()),
        "units": int(data["quantity"].sum()),
        "average_order": float(data.groupby("order_id")["revenue"].sum().mean()),
    }


def create_charts(data):
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    category = data.groupby("category", as_index=False)["revenue"].sum().sort_values("revenue")
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(category["category"], category["revenue"])
    ax.set_title("Выручка по категориям")
    ax.set_xlabel("Выручка")
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "category_revenue.png", dpi=150)
    plt.close(fig)

    product = data.groupby("product", as_index=False)["revenue"].sum()
    product = product.sort_values("revenue", ascending=False).head(10)
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.bar(product["product"], product["revenue"])
    ax.set_title("Топ-10 товаров по выручке")
    ax.set_ylabel("Выручка")
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "top_products.png", dpi=150)
    plt.close(fig)

    daily = data.groupby("sale_date", as_index=False)["revenue"].sum()
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(daily["sale_date"], daily["revenue"], linewidth=1)
    ax.set_title("Динамика выручки по дням")
    ax.set_xlabel("Дата")
    ax.set_ylabel("Выручка")
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "daily_revenue.png", dpi=150)
    plt.close(fig)


def print_summary(data):
    metrics = calculate_metrics(data)
    print("=== Анализ 100 000 строк продаж ===")
    print(f"Выручка: {metrics['revenue']:,.2f}")
    print(f"Строк в выборке: {metrics['rows']:,}")
    print(f"Уникальных заказов: {metrics['orders']:,}")
    print(f"Продано единиц: {metrics['units']:,}")
    print(f"Средний чек: {metrics['average_order']:,.2f}")

    if not data.empty:
        top_category = data.groupby("category")["revenue"].sum().idxmax()
        top_product = data.groupby("product")["revenue"].sum().idxmax()
        print(f"Лидер категории: {top_category}")
        print(f"Лидер товара: {top_product}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DATA_PATH)
    args = parser.parse_args()
    sales = load_data(args.input)
    print_summary(sales)
    create_charts(sales)
