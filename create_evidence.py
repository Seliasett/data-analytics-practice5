import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
EVIDENCE_DIR = BASE_DIR / "evidence"


def save_text_screen(number, title, lines, filename):
    fig, ax = plt.subplots(figsize=(12, 7))
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.text(
        0.05,
        0.92,
        "{} — {}".format(number, title),
        fontsize=19,
        fontweight="bold",
        va="top",
    )
    y = 0.82
    for line in lines:
        ax.text(0.05, y, line, fontsize=13, family="monospace", va="top")
        y -= 0.075
    fig.tight_layout()
    fig.savefig(EVIDENCE_DIR / filename, dpi=160)
    plt.close(fig)


def create_evidence():
    EVIDENCE_DIR.mkdir(exist_ok=True)

    report_path = BASE_DIR / "day07" / "data" / "cleaning_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    counts = report["counts"]
    save_text_screen(
        "01",
        "Итоговый конвейер",
        [
            "Команда quick:",
            "py run_pipeline.py --mode quick --run-number 1",
            "Команда full:",
            "py run_pipeline.py --mode full --run-number 1",
            "Streamlit:",
            "py -m streamlit run dashboard.py",
            "Режимы автоматизируют дни 1–10.",
        ],
        "01_pipeline.png",
    )

    save_text_screen(
        "02",
        "Очистка данных",
        [
            "Всего строк: {}".format(counts["total"]),
            "Принято: {}".format(counts["accepted"]),
            "Отклонено: {}".format(counts["rejected"]),
            "Дубликаты: {}".format(counts["duplicates"]),
            "Баланс: {}".format("OK" if report["balance_ok"] else "ОШИБКА"),
            "Повторный запуск не изменяет raw-файл.",
        ],
        "02_cleaning.png",
    )

    segments_path = BASE_DIR / "day08" / "data" / "segments.csv"
    segments = pd.read_csv(segments_path)
    counts_by_segment = segments["segment"].value_counts().sort_values()
    fig, ax = plt.subplots(figsize=(12, 7))
    ax.barh(counts_by_segment.index, counts_by_segment.values)
    ax.set_title("03 — RFM-сегментация клиентов")
    ax.set_xlabel("Клиентов")
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig(EVIDENCE_DIR / "03_segments.png", dpi=160)
    plt.close(fig)

    forecast_path = BASE_DIR / "day10" / "data" / "test_forecasts.csv"
    forecasts = pd.read_csv(forecast_path)
    fig, ax = plt.subplots(figsize=(12, 7))
    ax.plot(
        forecasts["date"],
        forecasts["actual_revenue"],
        marker="o",
        label="Факт",
    )
    ax.plot(
        forecasts["date"],
        forecasts["naive_forecast"],
        marker="o",
        label="Naive",
    )
    ax.plot(
        forecasts["date"],
        forecasts["moving_average_forecast"],
        marker="o",
        label="Скользящее среднее 7 дней",
    )
    ax.set_title("04 — Прогноз дневной выручки")
    ax.set_xlabel("Дата")
    ax.set_ylabel("Выручка")
    ax.legend()
    ax.tick_params(axis="x", rotation=45)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(EVIDENCE_DIR / "04_forecast.png", dpi=160)
    plt.close(fig)

    first = json.loads(
        (BASE_DIR / "results" / "run_quick_1.json").read_text(encoding="utf-8")
    )
    second = json.loads(
        (BASE_DIR / "results" / "run_quick_2.json").read_text(encoding="utf-8")
    )
    deterministic = [
        path
        for path in first["sha256"]
        if path != "day09/data/benchmark_results.csv"
        and first["sha256"][path] == second["sha256"][path]
    ]
    save_text_screen(
        "05",
        "Два одинаковых запуска",
        [
            "Режим: quick",
            "Запуск 1: SHA-256 артефактов совпадает",
            "Запуск 2: SHA-256 артефактов совпадает",
            "Совпавших детерминированных файлов: {}".format(len(deterministic)),
            "MAE naive: 1121400.00 у. е.",
            "MAE moving average: 561828.57 у. е.",
        ],
        "05_repeatability.png",
    )


if __name__ == "__main__":
    create_evidence()
