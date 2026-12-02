import csv
import json
import tempfile
import unittest
from pathlib import Path
import sys


DAY07_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DAY07_DIR))

import clean_sales
import corrupt_sales


class CleaningTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def run_cleaning(self):
        raw = self.root / "sales_raw.csv"
        corrupt = self.root / "sales_corrupt.csv"
        clean = self.root / "sales_clean.csv"
        quarantine = self.root / "quarantine.csv"
        report = self.root / "cleaning_report.json"
        corrupt_sales.generate_corrupt_sales(raw, corrupt, 1000)
        clean_sales.clean_sales(corrupt, raw, clean, quarantine, report)
        return raw, corrupt, clean, quarantine, report

    def test_generated_corruption_count_and_balance(self):
        _, corrupt, clean, quarantine, report = self.run_cleaning()

        with report.open("r", encoding="utf-8") as handle:
            data = json.load(handle)

        counts = data["counts"]
        self.assertEqual(counts["total"], 1000)
        self.assertTrue(data["balance_ok"])
        self.assertEqual(counts["accepted"] + counts["rejected"] + counts["duplicates"], 1000)
        self.assertEqual(counts["rejected"] + counts["duplicates"], 15)
        self.assertEqual(len(self.read_csv(clean)), counts["accepted"])
        self.assertEqual(len(self.read_csv(quarantine)), counts["rejected"] + counts["duplicates"])

    def test_duplicate_key_is_detected(self):
        _, _, _, quarantine, report = self.run_cleaning()
        with report.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        self.assertEqual(data["counts"]["duplicates"], 2)
        with quarantine.open("r", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        duplicate_rows = [row for row in rows if row["reason"] == "duplicate"]
        self.assertEqual(len(duplicate_rows), 2)

    def test_cleaning_is_idempotent(self):
        raw, corrupt, clean, quarantine, report = self.run_cleaning()

        clean_bytes = clean.read_bytes()
        quarantine_bytes = quarantine.read_bytes()
        report_bytes = report.read_bytes()
        raw_bytes = raw.read_bytes()

        clean_sales.clean_sales(corrupt, raw, clean, quarantine, report)

        self.assertEqual(clean.read_bytes(), clean_bytes)
        self.assertEqual(quarantine.read_bytes(), quarantine_bytes)
        self.assertEqual(report.read_bytes(), report_bytes)
        self.assertEqual(raw.read_bytes(), raw_bytes)

    @staticmethod
    def read_csv(path):
        with Path(path).open("r", encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))


if __name__ == "__main__":
    unittest.main()
