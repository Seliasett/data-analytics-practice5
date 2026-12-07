import unittest
from pathlib import Path
import sys


BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

import run_pipeline


class PipelineTests(unittest.TestCase):
    def test_sha256_is_none_for_missing_file(self):
        missing = BASE_DIR / "missing-final-artifact.csv"
        self.assertIsNone(run_pipeline.sha256(missing))

    def test_invalid_pipeline_mode_is_rejected(self):
        with self.assertRaises(ValueError):
            run_pipeline.run_pipeline("invalid", 1)


if __name__ == "__main__":
    unittest.main()
