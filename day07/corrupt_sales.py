import argparse
import csv
import random
from pathlib import Path


SEED = 42
CORRUPTION_COUNT = 15
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RAW_PATH = DATA_DIR / "sales_raw.csv"
CORRUPT_PATH = DATA_DIR / "sales_corrupt.csv"
FIELDS = [
    "order_id",
    "line_id",
    "sale_date",
    "region",
    "channel",
    "category",
    "product",
    "quantity",
    "unit_price",
    "discount",
    "revenue",
]


def read_csv(path):
    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        return reader.fieldnames or [], list(reader)


def write_csv(path, fieldnames, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def load_clean_source(count):
    source = BASE_DIR.parent / "day06" / "data" / "sales_100k.csv"
    if source.exists():
        _, rows = read_csv(source)
        if len(rows) >= count:
            return rows[:count]

    rng = random.Random(SEED)
    categories = [
        ("Электроника", ["Ноутбук", "Смартфон", "Наушники"]),
        ("Компьютеры", ["Клавиатура", "Мышь", "Монитор"]),
        ("Бытовая техника", ["Кофемашина", "Пылесос", "Чайник"]),
        ("Книги", ["Python для аналитики", "Роман", "Детектив"]),
        ("Одежда", ["Кроссовки", "Куртка", "Футболка"]),
    ]
    rows = []
    for index in range(1, count + 1):
        category, products = rng.choice(categories)
        quantity = rng.randint(1, 4)
        unit_price = round(rng.uniform(3900, 420000), 2)
        discount = rng.choice([0.0, 0.05, 0.10, 0.15])
        rows.append({
            "order_id": str(rng.randint(1, max(1, count - 400))),
            "line_id": str(index),
            "sale_date": "2025-{:02d}-{:02d}".format(rng.randint(1, 12), rng.randint(1, 28)),
            "region": rng.choice(["Алматы", "Астана", "Шымкент", "Караганда", "Актобе"]),
            "channel": rng.choice(["Онлайн", "Магазин", "Мобильное приложение"]),
            "category": category,
            "product": rng.choice(products),
            "quantity": str(quantity),
            "unit_price": str(unit_price),
            "discount": str(discount),
            "revenue": str(round(quantity * unit_price * (1 - discount), 2)),
        })
    return rows


def generate_corrupt_sales(raw_path=RAW_PATH, corrupt_path=CORRUPT_PATH, count=1000):
    raw_path = Path(raw_path)
    corrupt_path = Path(corrupt_path)
    rows = load_clean_source(count)
    rows = [dict(row) for row in rows]

    write_csv(raw_path, FIELDS, rows)
    corrupted = [dict(row) for row in rows]

    corrupted[10]["region"] = ""
    corrupted[11]["channel"] = ""
    corrupted[12]["product"] = ""
    corrupted[13]["sale_date"] = "31-02-2025"
    corrupted[14]["sale_date"] = "2025/12/01"
    corrupted[15]["quantity"] = "0"
    corrupted[16]["quantity"] = "-3"
    corrupted[17]["unit_price"] = "0"
    corrupted[18]["unit_price"] = "-500"
    corrupted[19]["discount"] = "-0.10"
    corrupted[20]["discount"] = "1.20"
    corrupted[21]["category"] = "Неизвестная категория"
    corrupted[22]["category"] = "Хозтовары"

    # Две последние строки являются точными дублями уже имеющихся строк.
    corrupted[23] = dict(corrupted[8])
    corrupted[24] = dict(corrupted[8])

    write_csv(corrupt_path, FIELDS, corrupted)
    print("Исходные строки сохранены: {}".format(len(rows)))
    print("Внесено детерминированных ошибок: {}".format(CORRUPTION_COUNT))
    print("Файл сырья: {}".format(raw_path))
    print("Файл с ошибками: {}".format(corrupt_path))


def parse_args():
    parser = argparse.ArgumentParser(description="Генерация синтетического набора с воспроизводимыми ошибками.")
    parser.add_argument("--raw", type=Path, default=RAW_PATH)
    parser.add_argument("--corrupt", type=Path, default=CORRUPT_PATH)
    parser.add_argument("--count", type=int, default=1000)
    return parser.parse_args()


if __name__ == "__main__":
    arguments = parse_args()
    generate_corrupt_sales(arguments.raw, arguments.corrupt, arguments.count)
