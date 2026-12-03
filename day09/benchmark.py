import argparse
import sqlite3
import statistics
import time
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "analytics.db"
RESULTS_PATH = BASE_DIR / "data" / "benchmark_results.csv"
PLANS_PATH = BASE_DIR / "data" / "explain_plans.txt"

QUERIES = {
    "q1_sale_date_categories": """
        SELECT category, SUM(revenue) AS revenue
        FROM sales
        WHERE sale_date = '2025-12-31'
        GROUP BY category
        ORDER BY revenue DESC
    """,
    "q2_region_channels": """
        SELECT channel, SUM(revenue) AS revenue
        FROM sales
        WHERE region = 'Алматы' AND channel = 'Онлайн'
        GROUP BY channel
        ORDER BY revenue DESC
    """,
}


def explain_query(connection, sql):
    rows = connection.execute("EXPLAIN QUERY PLAN " + sql).fetchall()
    return "; ".join(str(row) for row in rows)


def measure_query(connection, sql, runs=5):
    connection.execute(sql).fetchall()
    durations = []
    for _ in range(runs):
        started = time.perf_counter()
        connection.execute(sql).fetchall()
        durations.append((time.perf_counter() - started) * 1000)
    return durations


def run_benchmark(db_path=DB_PATH, results_path=RESULTS_PATH,
                  plans_path=PLANS_PATH, runs=5):
    db_path = Path(db_path)
    results_path = Path(results_path)
    plans_path = Path(plans_path)
    if not db_path.exists():
        raise FileNotFoundError(
            "База данных не найдена: {}. Сначала выполните загрузку.".format(db_path)
        )
    results_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as connection:
        connection.execute("DROP INDEX IF EXISTS idx_sales_sale_date")
        connection.execute("DROP INDEX IF EXISTS idx_sales_region")
        connection.execute("DROP INDEX IF EXISTS idx_sales_region_channel")

        before_plans = {
            name: explain_query(connection, sql)
            for name, sql in QUERIES.items()
        }
        before_results = {
            name: measure_query(connection, sql, runs)
            for name, sql in QUERIES.items()
        }

        connection.execute(
            "CREATE INDEX idx_sales_sale_date ON sales(sale_date)"
        )
        connection.execute(
            "CREATE INDEX idx_sales_region ON sales(region)"
        )
        connection.execute(
            "CREATE INDEX idx_sales_region_channel ON sales(region, channel)"
        )

        after_plans = {
            name: explain_query(connection, sql)
            for name, sql in QUERIES.items()
        }
        after_results = {
            name: measure_query(connection, sql, runs)
            for name, sql in QUERIES.items()
        }

    rows = []
    summary = {}
    for name in QUERIES:
        for run_number, duration in enumerate(before_results[name], start=1):
            rows.append({
                "query": name,
                "phase": "before",
                "run": run_number,
                "time_ms": round(duration, 3),
            })
        for run_number, duration in enumerate(after_results[name], start=1):
            rows.append({
                "query": name,
                "phase": "after",
                "run": run_number,
                "time_ms": round(duration, 3),
            })
        before_median = statistics.median(before_results[name])
        after_median = statistics.median(after_results[name])
        improvement = (
            (before_median - after_median) / before_median * 100
            if before_median else 0.0
        )
        summary[name] = (before_median, after_median, improvement)

    results = pd.DataFrame(rows)
    results.to_csv(results_path, index=False)

    plan_text = []
    plan_text.append("EXPLAIN QUERY PLAN: до индексов")
    for name, plan in before_plans.items():
        plan_text.append("{}: {}".format(name, plan))
    plan_text.append("")
    plan_text.append("EXPLAIN QUERY PLAN: после индексов")
    for name, plan in after_plans.items():
        plan_text.append("{}: {}".format(name, plan))
    plan_text.append("")
    plan_text.append("Медианы из пяти запусков")
    for name, values in summary.items():
        plan_text.append(
            "{}: до={:.3f} мс; после={:.3f} мс; изменение={:.2f}%".format(
                name, values[0], values[1], values[2]
            )
        )
    plans_path.write_text("\n".join(plan_text), encoding="utf-8")

    print("Результаты пяти измерений: {}".format(results_path))
    print("Планы и медианы: {}".format(plans_path))
    for name, values in summary.items():
        print(
            "{}: медиана до {:.3f} мс, после {:.3f} мс, "
            "изменение {:.2f}%".format(name, values[0], values[1], values[2])
        )

    return results, summary


def parse_args():
    parser = argparse.ArgumentParser(description="Benchmark двух SQL-запросов.")
    parser.add_argument("--database", type=Path, default=DB_PATH)
    parser.add_argument("--output", type=Path, default=RESULTS_PATH)
    parser.add_argument("--plans", type=Path, default=PLANS_PATH)
    parser.add_argument("--runs", type=int, default=5)
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    if args.runs <= 0:
        raise ValueError("--runs должен быть больше нуля")
    run_benchmark(args.database, args.output, args.plans, args.runs)
