import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path


DAY09_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DAY09_DIR))

import benchmark
import generate_sales
import load_to_sqlite


class Day09Tests(unittest.TestCase):
    def test_generated_rows_and_revenue_balance(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp_dir:
            root = Path(temp_dir)
            csv_path = root / "sales.csv"
            db_path = root / "analytics.db"
            generate_sales.generate_sales(1000, 42, csv_path)
            result = load_to_sqlite.load_to_sqlite(csv_path, db_path, 200)
            self.assertEqual(result["source_rows"], 1000)
            self.assertEqual(result["db_rows"], 1000)
            self.assertTrue(result["balance_ok"])
            self.assertTrue(result["revenue_ok"])

    def test_benchmark_writes_five_runs_per_phase(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp_dir:
            root = Path(temp_dir)
            csv_path = root / "sales.csv"
            db_path = root / "analytics.db"
            results_path = root / "benchmark.csv"
            plans_path = root / "plans.txt"
            generate_sales.generate_sales(1000, 42, csv_path)
            load_to_sqlite.load_to_sqlite(csv_path, db_path, 200)
            results, summary = benchmark.run_benchmark(
                db_path, results_path, plans_path, 5
            )
            self.assertEqual(len(results), 20)
            self.assertEqual(results.groupby(["query", "phase"]).size().min(), 5)
            self.assertEqual(set(summary), set(benchmark.QUERIES))
            self.assertTrue(results_path.exists())
            self.assertTrue(plans_path.exists())

            with sqlite3.connect(db_path) as connection:
                indexes = {
                    row[0]
                    for row in connection.execute(
                        "SELECT name FROM sqlite_master WHERE type='index'"
                    ).fetchall()
                }
            self.assertIn("idx_sales_sale_date", indexes)
            self.assertIn("idx_sales_region", indexes)


if __name__ == "__main__":
    unittest.main()
