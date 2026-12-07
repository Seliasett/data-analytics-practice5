import argparse
import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR.parent / "shop.db"
DATA_DIR = BASE_DIR / "data"
FORECASTS_PATH = DATA_DIR / "test_forecasts.csv"
CHART_PATH = BASE_DIR / "charts" / "daily_forecast.png"


def load_daily_revenue(database=DB_PATH):
    database = Path(database)
    if not database.exists():
        raise FileNotFoundError(
            "База данных не найдена: {}. Запустите setup_db.py".format(database)
        )

    with sqlite3.connect(database) as connection:
        data = pd.read_sql_query(
            """
            SELECT s.sale_date,
                   p.price * s.quantity AS revenue
            FROM sales s
            JOIN products p ON p.id = s.product_id
            """,
            connection,
        )

    data["sale_date"] = pd.to_datetime(data["sale_date"], errors="raise")
    daily = (
        data.groupby("sale_date", as_index=True)["revenue"]
        .sum()
        .sort_index()
    )
    if len(daily) < 2:
        raise ValueError("Нужно как минимум две даты продаж.")
    return daily.asfreq("D", fill_value=0)


def temporal_forecast(daily, test_days=7, window=7):
    if test_days <= 0:
        raise ValueError("test_days должен быть больше нуля.")
    if window <= 0:
        raise ValueError("window должен быть больше нуля.")
    if len(daily) <= test_days:
        raise ValueError("Тестовый период должен быть короче всей истории.")

    train = daily.iloc[:-test_days]
    test = daily.iloc[-test_days:]
    rows = []
    history = daily.iloc[:-test_days].copy()

    for date, actual in test.items():
        naive_forecast = history.iloc[-1]
        moving_forecast = history.iloc[-window:].mean() if len(history) >= 1 else 0.0
        rows.append({
            "date": date.strftime("%Y-%m-%d"),
            "actual_revenue": round(float(actual), 2),
            "naive_forecast": round(float(naive_forecast), 2),
            "moving_average_forecast": round(float(moving_forecast), 2),
        })
        history = pd.concat([history, pd.Series([actual], index=[date])])

    forecasts = pd.DataFrame(rows)
    forecasts["naive_abs_error"] = (
        forecasts["actual_revenue"] - forecasts["naive_forecast"]
    ).abs()
    forecasts["moving_average_abs_error"] = (
        forecasts["actual_revenue"] - forecasts["moving_average_forecast"]
    ).abs()

    mae = {
        "naive": round(float(forecasts["naive_abs_error"].mean()), 2),
        "moving_average": round(
            float(forecasts["moving_average_abs_error"].mean()), 2
        ),
    }
    return train, test, forecasts, mae


def save_forecasts(forecasts, path=FORECASTS_PATH):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    forecasts.to_csv(path, index=False, encoding="utf-8")


def create_chart(daily, forecasts, test_days, window, path=CHART_PATH):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    test_dates = pd.to_datetime(forecasts["date"])
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.plot(
        daily.index[-test_days - 14:],
        daily.iloc[-test_days - 14:],
        label="Фактическая выручка",
        marker="o",
    )
    ax.plot(test_dates, forecasts["naive_forecast"], label="Naive: вчера", marker="o")
    ax.plot(
        test_dates,
        forecasts["moving_average_forecast"],
        label="Скользящее среднее {} дней".format(window),
        marker="o",
    )
    ax.set_title("Прогноз дневной выручки")
    ax.set_xlabel("Дата")
    ax.set_ylabel("Выручка")
    ax.tick_params(axis="x", rotation=45)
    ax.legend()
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def parse_args():
    parser = argparse.ArgumentParser(description="Прогноз дневной выручки.")
    parser.add_argument("--database", type=Path, default=DB_PATH)
    parser.add_argument("--output", type=Path, default=FORECASTS_PATH)
    parser.add_argument("--chart", type=Path, default=CHART_PATH)
    parser.add_argument("--test-days", type=int, default=7)
    parser.add_argument("--window", type=int, default=7)
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    daily_revenue = load_daily_revenue(args.database)
    train_data, test_data, forecast_table, mae_values = temporal_forecast(
        daily_revenue,
        test_days=args.test_days,
        window=args.window,
    )
    save_forecasts(forecast_table, args.output)
    create_chart(daily_revenue, forecast_table, args.test_days, args.window, args.chart)
    print("Обучение: {} — {}".format(
        train_data.index.min().strftime("%Y-%m-%d"),
        train_data.index.max().strftime("%Y-%m-%d"),
    ))
    print("Тест: {} — {}".format(
        test_data.index.min().strftime("%Y-%m-%d"),
        test_data.index.max().strftime("%Y-%m-%d"),
    ))
    print("MAE naive: {:.2f}".format(mae_values["naive"]))
    print("MAE moving_average: {:.2f}".format(mae_values["moving_average"]))
    print("Прогнозы: {}".format(args.output))
    print("График: {}".format(args.chart))
