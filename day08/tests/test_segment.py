import sys
import unittest
from pathlib import Path

import pandas as pd


DAY08_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DAY08_DIR))
import segment


class SegmentTests(unittest.TestCase):
    def test_rfm_and_mutually_exclusive_segments(self):
        sales = pd.DataFrame({
            "customer_id": ["A", "A", "B", "C"],
            "sale_date": ["2025-12-30", "2025-12-31", "2025-12-01", "2025-01-01"],
            "order_id": [1, 1, 2, 3],
            "revenue": [100.0, 200.0, 300.0, 50.0],
        })
        rfm = segment.calculate_rfm(sales, "2026-01-01")

        self.assertEqual(rfm["customer_id"].nunique(), len(rfm))
        self.assertFalse(rfm["segment"].isna().any())
        self.assertEqual(rfm["observation_date"].unique().tolist(), ["2026-01-01"])
        self.assertEqual(rfm["segment"].value_counts().sum(), len(rfm))

    def test_frequency_and_monetary(self):
        sales = pd.DataFrame({
            "order_id": [10, 10, 11],
            "sale_date": ["2025-12-29", "2025-12-29", "2025-12-30"],
            "revenue": [100.0, 150.0, 250.0],
        })
        rfm = segment.calculate_rfm(sales, "2026-01-01")
        first = rfm[rfm["customer_id"] == "client_10"].iloc[0]
        self.assertEqual(first["frequency"], 1)
        self.assertEqual(first["monetary"], 250.0)


if __name__ == "__main__":
    unittest.main()
