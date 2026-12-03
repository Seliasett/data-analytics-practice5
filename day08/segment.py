import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import math
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_INPUT = BASE_DIR.parent / "day06" / "data" / "sales_100k.csv"
DATA_DIR = BASE_DIR / "data"
SEGMENTS_PATH = DATA_DIR / "segments.csv"
CHARTS_DIR = BASE_DIR / "charts"
OBSERVATION_DATE = "2026-01-01"


def load_sales(path=DEFAULT_INPUT):
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"Данные не найдены: {path}. Создайте файл продаж или передайте --input."
        )
    data = pd.read_csv(path)
    required = {"sale_date", "revenue"}
    missing = sorted(required.difference(data.columns))
    if missing:
        raise ValueError("В данных отсутствуют обязательные поля: {}".format(", ".join(missing)))
    data["sale_date"] = pd.to_datetime(data["sale_date"], errors="raise")
    data["revenue"] = pd.to_numeric(data["revenue"], errors="raise")
    return data


def get_customer_id_column(data):
    for name in ("customer_id", "client_id", "order_id"):
        if name in data.columns:
            return name
    raise ValueError("Нужен столбец customer_id, client_id или order_id.")


def percentile_score(series, higher_is_better=True):
    if series.empty:
        return pd.Series(dtype="int64")
    rank = series.rank(method="average", pct=True)
    score = (rank * 5).clip(lower=1, upper=5).apply(lambda value: int(math.ceil(value)))
    if not higher_is_better:
        score = 6 - score
    return score


def assign_segments(rfm):
    rfm = rfm.copy()
    r_score = percentile_score(rfm["recency_days"], higher_is_better=False)
    f_score = percentile_score(rfm["frequency"], higher_is_better=True)
    m_score = percentile_score(rfm["monetary"], higher_is_better=True)

    rfm["r_score"] = r_score.astype("int64")
    rfm["f_score"] = f_score.astype("int64")
    rfm["m_score"] = m_score.astype("int64")
    rfm["rfm_score"] = (
        rfm["r_score"].astype(str)
        + rfm["f_score"].astype(str)
        + rfm["m_score"].astype(str)
    )

    conditions = [
        (rfm["r_score"] >= 4) & (rfm["f_score"] >= 4) & (rfm["m_score"] >= 4),
        (rfm["r_score"] >= 3) & (rfm["f_score"] >= 3) & (rfm["m_score"] >= 3),
        (rfm["r_score"] >= 4) & (rfm["f_score"] >= 2),
        (rfm["r_score"] <= 2) & (rfm["f_score"] >= 3),
        rfm["r_score"] <= 2,
    ]
    choices = ["Champions", "Loyal", "Potential", "At Risk", "Hibernating"]
    rfm["segment"] = "Others"
    for condition, name in zip(conditions, choices):
        rfm.loc[condition & (rfm["segment"] == "Others"), "segment"] = name
    return rfm


def calculate_rfm(data, observation_date=OBSERVATION_DATE):
    data = data.copy()
    data["sale_date"] = pd.to_datetime(data["sale_date"], errors="raise")
    observation = pd.Timestamp(observation_date)
    if data["sale_date"].max() > observation:
        raise ValueError("Дата наблюдения раньше максимальной даты продаж.")

    customer_column = get_customer_id_column(data)
    if customer_column == "order_id":
        data = data.assign(customer_id=data["order_id"].astype(str).radd("client_"))
        customer_column = "customer_id"

    rfm = (
        data.groupby(customer_column, as_index=False)
        .agg(
            last_purchase=("sale_date", "max"),
            frequency=("order_id", "nunique") if "order_id" in data.columns else (customer_column, "nunique"),
            monetary=("revenue", "sum"),
        )
        .rename(columns={customer_column: "customer_id"})
    )
    rfm["recency_days"] = (observation - rfm["last_purchase"]).dt.days
    rfm["frequency"] = rfm["frequency"].fillna(0).astype("int64")
    rfm["monetary"] = rfm["monetary"].round(2)
    rfm["observation_date"] = observation.strftime("%Y-%m-%d")
    return assign_segments(rfm)


def create_charts(rfm):
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    counts = rfm["segment"].value_counts().sort_values(ascending=True)
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(counts.index, counts.values)
    ax.set_title("Количество клиентов по сегментам")
    ax.set_xlabel("Клиенты")
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "segment_counts.png", dpi=150)
    plt.close(fig)

    average_monetary = (
        rfm.groupby("segment", as_index=False)["monetary"]
        .mean()
        .sort_values("monetary", ascending=True)
    )
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(average_monetary["segment"], average_monetary["monetary"])
    ax.set_title("Средний Monetary по сегментам")
    ax.set_xlabel("Средняя выручка")
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "segment_monetary.png", dpi=150)
    plt.close(fig)


def save_segments(rfm, path=SEGMENTS_PATH):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    rfm.to_csv(path, index=False, encoding="utf-8")


def print_summary(rfm):
    print("Дата наблюдения: {}".format(rfm["observation_date"].iloc[0]))
    print("Всего клиентов: {:,}".format(len(rfm)))
    print("Сегменты:")
    counts = rfm["segment"].value_counts().sort_index()
    for segment, count in counts.items():
        print("  {}: {:,}".format(segment, count))


def parse_args():
    parser = argparse.ArgumentParser(description="RFM-сегментация клиентов.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=SEGMENTS_PATH)
    parser.add_argument("--observation-date", default=OBSERVATION_DATE)
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    sales = load_sales(args.input)
    rfm_table = calculate_rfm(sales, args.observation_date)
    save_segments(rfm_table, args.output)
    create_charts(rfm_table)
    print_summary(rfm_table)
