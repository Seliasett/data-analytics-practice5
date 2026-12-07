import unittest
from pathlib import Path
import sys

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from forecast import temporal_forecast


class ForecastTests(unittest.TestCase):
    def test_temporal_split_and_mae(self):
        index = pd.date_range("2026-10-01", periods=10, freq="D")
        daily = pd.Series([100, 100, 100, 100, 100, 100, 100, 200, 100, 100], index=index)

        train, test, forecasts, mae = temporal_forecast(
            daily,
            test_days=3,
            window=3,
        )

        self.assertEqual(len(train), 7)
        self.assertEqual(len(test), 3)
        self.assertEqual(forecasts["date"].tolist(), [
            "2026-10-08",
            "2026-10-09",
            "2026-10-10",
        ])
        self.assertTrue(all(forecasts["naive_abs_error"] >= 0))
        self.assertTrue(all(forecasts["moving_average_abs_error"] >= 0))
        self.assertGreater(mae["moving_average"], 0)


if __name__ == "__main__":
    unittest.main()
