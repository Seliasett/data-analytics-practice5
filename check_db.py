import sqlite3
from pathlib import Path


def check_database():
    db_path = Path(__file__).resolve().parent / "shop.db"
    if not db_path.exists():
        raise FileNotFoundError("shop.db не найдена. Сначала запустите setup_db.py")

    with sqlite3.connect(db_path) as connection:
        cursor = connection.cursor()
        for table in ("products", "sales"):
            count = cursor.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]
            print(f"{table}: {count} записей")

        print("\nПервые 5 продаж:")
        rows = cursor.execute(
            """
            SELECT s.id, p.name, p.category, s.quantity, s.sale_date
            FROM sales s
            JOIN products p ON p.id = s.product_id
            ORDER BY s.id
            LIMIT 5
            """
        ).fetchall()
        for row in rows:
            print(row)


if __name__ == "__main__":
    check_database()
