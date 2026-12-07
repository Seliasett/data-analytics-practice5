import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent


def run(command):
    subprocess.run(command, cwd=BASE_DIR, check=True)


def sha256(path):
    path = Path(path)
    if not path.exists():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_pipeline(mode="quick", run_number=1):
    if mode not in {"quick", "full"}:
        raise ValueError("--mode должен быть quick или full")

    py = sys.executable
    run([py, "setup_db.py"])
    run([py, "analysis.py"])
    run([
        py,
        "day07/corrupt_sales.py",
        "--raw",
        "day07/data/sales_raw.csv",
        "--corrupt",
        "day07/data/sales_corrupt.csv",
        "--count",
        "1000",
    ])
    run([
        py,
        "day07/clean_sales.py",
        "--raw",
        "day07/data/sales_raw.csv",
        "--corrupt",
        "day07/data/sales_corrupt.csv",
        "--clean",
        "day07/data/sales_clean.csv",
        "--quarantine",
        "day07/data/quarantine.csv",
        "--report",
        "day07/data/cleaning_report.json",
    ])
    run([py, "day06/generate_sales.py"])
    run([py, "day06/analysis.py"])
    run([py, "day08/segment.py"])
    run([py, "day10/forecast.py"])

    day09_rows = 1000 if mode == "quick" else 1000000
    run([
        py,
        "day09/generate_sales.py",
        "--rows",
        str(day09_rows),
        "--seed",
        "42",
        "--output",
        "day09/data/sales_million.csv",
    ])
    run([py, "day09/load_to_sqlite.py"])
    run([py, "day09/benchmark.py"])

    artifacts = [
        "day07/data/cleaning_report.json",
        "day07/data/sales_clean.csv",
        "day07/data/quarantine.csv",
        "day08/data/segments.csv",
        "day10/data/test_forecasts.csv",
        "day09/data/benchmark_results.csv",
    ]
    result = {
        "run_number": run_number,
        "mode": mode,
        "day09_rows": day09_rows,
        "sha256": {
            path: sha256(BASE_DIR / path)
            for path in artifacts
        },
    }
    report_dir = BASE_DIR / "results"
    report_dir.mkdir(exist_ok=True)
    report_path = report_dir / "run_{}_{}.json".format(mode, run_number)
    report_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print("Отчёт повторного запуска: {}".format(report_path))
    return result


def parse_args():
    parser = argparse.ArgumentParser(
        description="Итоговый воспроизводимый конвейер дней 1–10."
    )
    parser.add_argument("--mode", choices=("quick", "full"), default="quick")
    parser.add_argument("--run-number", type=int, default=1)
    return parser.parse_args()


if __name__ == "__main__":
    arguments = parse_args()
    if arguments.run_number < 1:
        raise ValueError("--run-number должен быть больше нуля")
    run_pipeline(arguments.mode, arguments.run_number)
