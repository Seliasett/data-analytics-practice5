import sqlite3
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "shop.db"


def create_database():
    if DB_PATH.exists():
        DB_PATH.unlink()

    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    cursor.executescript(
        """
        CREATE TABLE products (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL
        );

        CREATE TABLE sales (
            id INTEGER PRIMARY KEY,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            sale_date TEXT NOT NULL,
            FOREIGN KEY (product_id) REFERENCES products(id)
        );
        """
    )

    products = [
        (1, "Ноутбук A15", "Электроника", 420000),
        (2, "Смартфон Nova", "Электроника", 185000),
        (3, "Наушники AirSound", "Электроника", 32000),
        (4, "Умные часы Fit", "Электроника", 68000),
        (5, "Клавиатура RGB", "Компьютеры", 24000),
        (6, "Мышь Office", "Компьютеры", 9000),
        (7, "Монитор 24", "Компьютеры", 95000),
        (8, "Флешка 128GB", "Компьютеры", 7500),
        (9, "Кофемашина Mini", "Бытовая техника", 110000),
        (10, "Пылесос Clean", "Бытовая техника", 78000),
        (11, "Чайник Smart", "Бытовая техника", 18000),
        (12, "Миксер Plus", "Бытовая техника", 22000),
        (13, "Книга Python", "Книги", 6500),
        (14, "Роман История", "Книги", 4200),
        (15, "Детектив Тайна", "Книги", 3900),
        (16, "Атлас мира", "Книги", 8000),
        (17, "Кроссовки Run", "Одежда", 35000),
        (18, "Куртка Urban", "Одежда", 72000),
        (19, "Футболка Basic", "Одежда", 12000),
        (20, "Рюкзак Travel", "Аксессуары", 28000),
        (21, "Кружка Ceramic", "Аксессуары", 5500),
        (22, "Зонт Compact", "Аксессуары", 15000),
    ]
    cursor.executemany("INSERT INTO products VALUES (?, ?, ?, ?)", products)

    sales = []
    sale_id = 1
    for day in range(1, 31):
        date = f"2026-10-{day:02d}"
        for product_id in range(1, 23):
            quantity = ((day * 3 + product_id * 2) % 7) + 1
            sales.append((sale_id, product_id, quantity, date))
            sale_id += 1

    cursor.executemany(
        "INSERT INTO sales (id, product_id, quantity, sale_date) VALUES (?, ?, ?, ?)",
        sales,
    )

    connection.commit()
    connection.close()
    print(f"База данных создана: {DB_PATH}")
    print(f"Товаров: {len(products)}, продаж: {len(sales)}")


if __name__ == "__main__":
    create_database()
