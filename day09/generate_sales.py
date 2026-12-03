import argparse
from pathlib import Path

import numpy as np
import pandas as pd


SEED = 42
ROW_COUNT = 1_000_000
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_PATH = DATA_DIR / "sales_million.csv"

PRODUCTS = {
    "Электроника": [("Ноутбук", 420000), ("Смартфон", 185000), ("Наушники", 32000)],
    "Компьютеры": [("Клавиатура", 24000), ("Мышь", 9000), ("Монитор", 95000)],
    "Бытовая техника": [("Кофемашина", 110000), ("Пылесос", 78000), ("Чайник", 18000)],
    "Книги": [("Python для аналитики", 6500), ("Роман", 4200), ("Детектив", 3900)],
    "Одежда": [("Кроссовки", 35000), ("Куртка", 72000), ("Футболка", 12000)],
}


def generate_sales(rows=ROW_COUNT, seed=SEED, output_path=DATA_PATH):
    rng = np.random.default_rng(seed)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    order_count = max(1, int(rows * 0.6))
    order_ids = np.arange(1, order_count + 1)
    order_dates = rng.choice(
        pd.date_range("2025-01-01", "2025-12-31"),
        size=order_count,
    )
    order_regions = rng.choice(
        ["Алматы", "Астана", "Шымкент", "Караганда", "Актобе"],
        size=order_count,
    )
    order_channels = rng.choice(
        ["Онлайн", "Магазин", "Мобильное приложение"],
        size=order_count,
    )

    selected_orders = np.resize(order_ids, rows)
    rng.shuffle(selected_orders)

    categories = np.array(list(PRODUCTS), dtype=object)
    selected_categories = rng.choice(categories, size=rows)

    names = []
    prices = []
    for category in selected_categories:
        product_options = PRODUCTS[str(category)]
        choice = rng.integers(0, len(product_options))
        name, price = product_options[int(choice)]
        names.append(name)
        prices.append(price)

    quantities = rng.integers(1, 5, size=rows)
    discounts = rng.choice(
        [0.0, 0.05, 0.10, 0.15],
        size=rows,
        p=[0.55, 0.20, 0.15, 0.10],
    )
    unit_prices = np.array(prices) * rng.uniform(0.95, 1.05, size=rows)
    unit_prices = np.round(unit_prices, 2)
    revenues = np.round(
        quantities * unit_prices * (1.0 - discounts),
        2,
    )

    indices = selected_orders - 1
    data = pd.DataFrame({
        "order_id": selected_orders,
        "line_id": np.arange(1, rows + 1),
        "sale_date": pd.DatetimeIndex(order_dates)[indices].strftime("%Y-%m-%d"),
        "region": np.asarray(order_regions)[indices],
        "channel": np.asarray(order_channels)[indices],
        "category": selected_categories,
        "product": names,
        "quantity": quantities,
        "unit_price": unit_prices,
        "discount": discounts,
        "revenue": revenues,
    })

    data.to_csv(output_path, index=False)
    print("Создано строк продаж: {:,}".format(len(data)))
    print("Уникальных заказов: {:,}".format(data["order_id"].nunique()))
    print("Файл: {}".format(output_path))
    return data


def parse_args():
    parser = argparse.ArgumentParser(description="Генератор миллиона строк продаж.")
    parser.add_argument("--rows", type=int, default=ROW_COUNT)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--output", type=Path, default=DATA_PATH)
    return parser.parse_args()


if __name__ == "__main__":
    arguments = parse_args()
    if arguments.rows <= 0:
        raise ValueError("--rows должен быть больше нуля")
    generate_sales(arguments.rows, arguments.seed, arguments.output)
