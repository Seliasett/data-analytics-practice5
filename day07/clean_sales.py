import argparse
import csv
import json
from datetime import datetime
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RAW_PATH = DATA_DIR / "sales_raw.csv"
CORRUPT_PATH = DATA_DIR / "sales_corrupt.csv"
CLEAN_PATH = DATA_DIR / "sales_clean.csv"
QUARANTINE_PATH = DATA_DIR / "quarantine.csv"
REPORT_PATH = DATA_DIR / "cleaning_report.json"

FIELDS = [
    "order_id",
    "line_id",
    "sale_date",
    "region",
    "channel",
    "category",
    "product",
    "quantity",
    "unit_price",
    "discount",
    "revenue",
]
VALID_CATEGORIES = {
    "Электроника",
    "Компьютеры",
    "Бытовая техника",
    "Книги",
    "Одежда",
}


def read_csv(path):
    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames or []
        return fieldnames, list(reader)


def write_csv(path, fieldnames, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def clean_text(value):
    return " ".join((value or "").strip().split())


def parse_decimal(value):
    return float(clean_text(value).replace(",", "."))


def validate_row(row):
    reasons = []
    required = [
        "order_id", "line_id", "sale_date", "region", "channel",
        "category", "product", "quantity", "unit_price", "discount", "revenue",
    ]
    for name in required:
        if not clean_text(row.get(name)):
            reasons.append("missing_{}".format(name))

    if not reasons:
        try:
            datetime.strptime(clean_text(row["sale_date"]), "%Y-%m-%d")
        except ValueError:
            reasons.append("invalid_sale_date")

        try:
            quantity = int(clean_text(row["quantity"]))
            if quantity <= 0:
                reasons.append("quantity_must_be_positive")
        except (TypeError, ValueError):
            reasons.append("invalid_quantity")

        for name in ("unit_price", "discount", "revenue"):
            try:
                parse_decimal(row[name])
            except (TypeError, ValueError):
                reasons.append("invalid_{}".format(name))

        try:
            if parse_decimal(row["unit_price"]) <= 0:
                reasons.append("unit_price_must_be_positive")
        except (TypeError, ValueError):
            pass

        try:
            discount = parse_decimal(row["discount"])
            if discount < 0 or discount >= 1:
                reasons.append("discount_out_of_range")
        except (TypeError, ValueError):
            pass

        if clean_text(row["category"]) not in VALID_CATEGORIES:
            reasons.append("invalid_category")

    return reasons


def normalize_row(row):
    normalized = {name: clean_text(row.get(name)) for name in FIELDS}
    normalized["quantity"] = str(int(normalized["quantity"]))
    normalized["unit_price"] = str(round(parse_decimal(normalized["unit_price"]), 2))
    normalized["discount"] = str(round(parse_decimal(normalized["discount"]), 4))
    normalized["revenue"] = str(round(parse_decimal(normalized["revenue"]), 2))
    return normalized


def clean_sales(
    corrupt_path=CORRUPT_PATH,
    raw_path=RAW_PATH,
    clean_path=CLEAN_PATH,
    quarantine_path=QUARANTINE_PATH,
    report_path=REPORT_PATH,
):
    _, rows = read_csv(corrupt_path)
    accepted = []
    quarantined = []
    seen_keys = set()
    journal = []

    for index, source_row in enumerate(rows, start=1):
        reasons = validate_row(source_row)
        key = (
            clean_text(source_row.get("order_id")),
            clean_text(source_row.get("line_id")),
        )

        if key != ("", "") and key in seen_keys:
            quarantined_row = dict(source_row)
            quarantined_row["row_number"] = str(index)
            quarantined_row["reason"] = "duplicate"
            quarantined.append(quarantined_row)
            journal.append({"row_number": index, "outcome": "duplicate", "reasons": ["duplicate"]})
            continue

        if reasons:
            quarantined_row = dict(source_row)
            quarantined_row["row_number"] = str(index)
            quarantined_row["reason"] = ";".join(reasons)
            quarantined.append(quarantined_row)
            journal.append({"row_number": index, "outcome": "rejected", "reasons": reasons})
            continue

        normalized = normalize_row(source_row)
        accepted.append(normalized)
        seen_keys.add(key)
        journal.append({"row_number": index, "outcome": "accepted", "reasons": []})

    quarantined_fields = FIELDS + ["row_number", "reason"]
    write_csv(clean_path, FIELDS, accepted)
    write_csv(quarantine_path, quarantined_fields, quarantined)

    total = len(rows)
    report = {
        "source_file": str(Path(corrupt_path).name),
        "raw_file": str(Path(raw_path).name),
        "rules": {
            "required_fields": FIELDS,
            "sale_date_format": "YYYY-MM-DD",
            "quantity": "integer greater than 0",
            "unit_price": "number greater than 0",
            "discount": "number from 0 (inclusive) to 1 (exclusive)",
            "revenue": "number",
            "categories": sorted(VALID_CATEGORIES),
            "duplicate_key": ["order_id", "line_id"],
        },
        "counts": {
            "total": total,
            "accepted": len(accepted),
            "rejected": sum(1 for item in journal if item["outcome"] == "rejected"),
            "duplicates": sum(1 for item in journal if item["outcome"] == "duplicate"),
        },
        "balance_ok": len(accepted)
        + sum(1 for item in journal if item["outcome"] == "rejected")
        + sum(1 for item in journal if item["outcome"] == "duplicate")
        == total,
        "journal": journal,
    }

    report_path = Path(report_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    counts = report["counts"]
    print("Принято строк: {}".format(counts["accepted"]))
    print("Отклонено строк: {}".format(counts["rejected"]))
    print("Дублей: {}".format(counts["duplicates"]))
    print("Баланс строк: {}".format("OK" if report["balance_ok"] else "ОШИБКА"))
    print("Отчёт: {}".format(report_path))

    return report


def parse_args():
    parser = argparse.ArgumentParser(description="Очистка синтетических продаж.")
    parser.add_argument("--raw", type=Path, default=RAW_PATH)
    parser.add_argument("--corrupt", type=Path, default=CORRUPT_PATH)
    parser.add_argument("--clean", type=Path, default=CLEAN_PATH)
    parser.add_argument("--quarantine", type=Path, default=QUARANTINE_PATH)
    parser.add_argument("--report", type=Path, default=REPORT_PATH)
    return parser.parse_args()


if __name__ == "__main__":
    arguments = parse_args()
    clean_sales(
        arguments.corrupt,
        arguments.raw,
        arguments.clean,
        arguments.quarantine,
        arguments.report,
    )
