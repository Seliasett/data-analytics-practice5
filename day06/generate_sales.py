from pathlib import Path
import numpy as np
import pandas as pd


SEED = 42
ROW_COUNT = 100_000
ORDER_COUNT = 60_000
BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "sales_100k.csv"

PRODUCTS = {
    "Электроника": [("Ноутбук", 420000), ("Смартфон", 185000), ("Наушники", 32000)],
    "Компьютеры": [("Клавиатура", 24000), ("Мышь", 9000), ("Монитор", 95000)],
    "Бытовая техника": [("Кофемашина", 110000), ("Пылесос", 78000), ("Чайник", 18000)],
    "Книги": [("Python для аналитики", 6500), ("Роман", 4200), ("Детектив", 3900)],
    "Одежда": [("Кроссовки", 35000), ("Куртка", 72000), ("Футболка", 12000)],
}


def generate_sales():
    rng = np.random.default_rng(SEED)
    categories = list(PRODUCTS)
    regions = ["Алматы", "Астана", "Шымкент", "Караганда", "Актобе"]
    channels = ["Онлайн", "Магазин", "Мобильное приложение"]

    order_ids = np.arange(1, ORDER_COUNT + 1)
    order_dates = pd.to_datetime(
        rng.choice(pd.date_range("2025-01-01", "2025-12-31"), size=ORDER_COUNT)
    )
    order_regions = rng.choice(regions, size=ORDER_COUNT)
    order_channels = rng.choice(channels, size=ORDER_COUNT)

    selected_order_ids = list(order_ids)
    selected_order_ids.extend(rng.integers(1, ORDER_COUNT + 1, size=ROW_COUNT - ORDER_COUNT).tolist())
    rng.shuffle(selected_order_ids)

    rows = []
    for order_id in selected_order_ids:
        index = int(order_id) - 1
        category = rng.choice(categories)
        product, base_price = PRODUCTS[category][rng.integers(0, len(PRODUCTS[category]))]
        quantity = int(rng.integers(1, 5))
        discount = float(rng.choice([0, 0.05, 0.10, 0.15], p=[0.55, 0.20, 0.15, 0.10]))
        unit_price = float(round(base_price * rng.uniform(0.95, 1.05), 2))
        revenue = round(quantity * unit_price * (1 - discount), 2)

        rows.append({
            "order_id": int(order_id),
            "line_id": len(rows) + 1,
            "sale_date": order_dates[index].strftime("%Y-%m-%d"),
            "region": order_regions[index],
            "channel": order_channels[index],
            "category": category,
            "product": product,
            "quantity": quantity,
            "unit_price": unit_price,
            "discount": discount,
            "revenue": revenue,
        })

    data = pd.DataFrame(rows)
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(DATA_PATH, index=False)
    print(f"Создано строк продаж: {len(data):,}")
    print(f"Уникальных заказов: {data['order_id'].nunique():,}")
    print(f"Файл: {DATA_PATH}")


if __name__ == "__main__":
    generate_sales()
