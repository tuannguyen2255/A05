import json
import sys 

MAX_AMOUNT = 1_000_000_000
DISCOUNT_THRESHOLD = 500_000
DISCOUNT_RATE_PCT = 8
DISCOUNT_CAP = 90_000
FREESHIP_THRESHOLD = 1_050_000

def is_valid_amount(val) -> bool:
    return type(val) is int and 0 <= val <= MAX_AMOUNT


def calculate_order(item: dict) -> dict:
    item_id = item.get("id") if isinstance(item, dict) else None

    if not isinstance(item, dict) or not isinstance(item_id, str) or item_id.strip() == "":
        return {"id": item_id, "error": "INVALID_INPUT"}

    if "subtotal" not in item or "shipping" not in item or "eligible" not in item:
        return {"id": item_id, "error": "INVALID_INPUT"}

    subtotal = item["subtotal"]
    shipping = item["shipping"]
    eligible = item["eligible"]
    if not is_valid_amount(subtotal) or not is_valid_amount(shipping):
        return {"id": item_id, "error": "INVALID_INPUT"}
    if type(eligible) is not int or not (0 <= eligible <= subtotal):
        return {"id": item_id, "error": "INVALID_INPUT"}

    # Giảm tự động 8% trên eligible (> 500,000), làm tròn xuống, tối đa 90,000
    if eligible > DISCOUNT_THRESHOLD:
        automatic_discount = min((eligible * DISCOUNT_RATE_PCT) // 100, DISCOUNT_CAP)
    else:
        automatic_discount = 0

    voucher_discount = 0
    # Miễn phí giao hàng và tổng thanh toán vẫn dựa trên subtotal đầy đủ
    shipping = 0 if subtotal >= FREESHIP_THRESHOLD else shipping
    total = subtotal - automatic_discount - voucher_discount + shipping

    return {
        "id": item_id,
        "automatic_discount": automatic_discount,
        "voucher_discount": voucher_discount,
        "shipping": shipping,
        "total": total,
    }
    
def main():
    if len(sys.argv) > 1:
        with open(sys.argv[1], mode="r", encoding="utf-8") as f:
            rows = json.load(f)
    else:
        rows = json.load(sys.stdin)
    results = [calculate_order(x) for x in rows]
    print(json.dumps(results, ensure_ascii=False, indent=2))
if __name__ == "__main__":
    main()