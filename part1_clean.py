import csv
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
USD_TO_VND = 24_500
SUPPORTED_CURRENCIES = {"VND", "USD"}


def process_orders(input_path: Path):
    seen_orders = set()
    clean_rows = []
    excluded_rows = []
    revenue_by_customer = {}
    total_rows = 0

    with open(input_path, mode="r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row_num, r in enumerate(reader, start=2):
            total_rows += 1
            order_id = r["order_id"].strip()
            customer_id = r["customer_id"].strip()
            status = r["status"].strip()
            raw_amount = r["amount"].strip()
            currency = r["currency"].strip()

            # Thứ tự ưu tiên lý do loại: DUPLICATE -> STATUS -> MISSING_AMOUNT -> NEGATIVE_AMOUNT -> CURRENCY
            if order_id in seen_orders:
                excluded_rows.append({"row": row_num, "order_id": order_id, "reason": "DUPLICATE"})
                continue
            seen_orders.add(order_id)

            if status != "COMPLETED":
                excluded_rows.append({"row": row_num, "order_id": order_id, "reason": "STATUS"})
                continue

            if raw_amount == "":
                excluded_rows.append({"row": row_num, "order_id": order_id, "reason": "MISSING_AMOUNT"})
                continue

            amount = int(raw_amount)
            if amount < 0:
                excluded_rows.append({"row": row_num, "order_id": order_id, "reason": "NEGATIVE_AMOUNT"})
                continue

            if currency not in SUPPORTED_CURRENCIES:
                excluded_rows.append({"row": row_num, "order_id": order_id, "reason": "CURRENCY"})
                continue

            # Giữ nguyên đơn có amount == 0; quy đổi USD sang VND
            revenue_vnd = amount * USD_TO_VND if currency == "USD" else amount
            clean_rows.append({
                "order_id": order_id,
                "customer_id": customer_id,
                "revenue_vnd": revenue_vnd,
            })
            revenue_by_customer[customer_id] = revenue_by_customer.get(customer_id, 0) + revenue_vnd

    total_revenue = sum(x["revenue_vnd"] for x in clean_rows)
    assert len(clean_rows) + len(excluded_rows) == total_rows, "Tổng dòng bảo toàn không khớp!"
    assert len({x["order_id"] for x in clean_rows}) == len(clean_rows), "clean_rows còn trùng order_id!"
    assert sum(revenue_by_customer.values()) == total_revenue, "Tổng theo khách không khớp tổng doanh thu!"

    summary = {
        "valid_orders": len(clean_rows),
        "revenue_vnd": total_revenue,
        "revenue_by_customer": dict(sorted(revenue_by_customer.items())),
    }
    return clean_rows, excluded_rows, summary


def main():
    clean_rows, excluded_rows, summary = process_orders(BASE_DIR / "orders.csv")

    with open(BASE_DIR / "clean.csv", mode="w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["order_id", "customer_id", "revenue_vnd"])
        writer.writeheader()
        writer.writerows(clean_rows)

    with open(BASE_DIR / "excluded.csv", mode="w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["row", "order_id", "reason"])
        writer.writeheader()
        writer.writerows(excluded_rows)

    with open(BASE_DIR / "summary.json", mode="w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(f"Done: valid_orders={summary['valid_orders']}, excluded={len(excluded_rows)}, revenue_vnd={summary['revenue_vnd']}")


if __name__ == "__main__":
    main()
