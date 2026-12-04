import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

V2_DIR = Path(__file__).resolve().parent
ROOT_DIR = V2_DIR.parent

# Nạp tách biệt v1 và v2 bằng importlib để tránh trùng tên module "checkout"
def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

v1 = load_module("checkout_v1", ROOT_DIR / "v1" / "checkout.py")
v2 = load_module("checkout_v2", V2_DIR / "checkout.py")


class TestCheckoutV2(unittest.TestCase):
    #Các case đặc trưng của eligible < subtotal
    def test_eligible_less_than_subtotal(self):
        # subtotal >= 1,050,000 (được freeship) nhưng eligible <= 500,000 (không giảm giá)
        self.assertEqual(
            v2.calculate_order({"id": "V1", "subtotal": 1_100_000, "eligible": 400_000, "shipping": 30_000}),
            {"id": "V1", "automatic_discount": 0, "voucher_discount": 0, "shipping": 0, "total": 1_100_000},
        )
        # Giảm 8% trên eligible (600k -> 48k), freeship và total vẫn tính theo subtotal (1,200k)
        self.assertEqual(
            v2.calculate_order({"id": "V2", "subtotal": 1_200_000, "eligible": 600_000, "shipping": 30_000}),
            {"id": "V2", "automatic_discount": 48_000, "voucher_discount": 0, "shipping": 0, "total": 1_152_000},
        )
        # eligible đúng mốc biên 500,000 (không giảm) vs 500,001 (giảm 40,000)
        self.assertEqual(
            v2.calculate_order({"id": "V3", "subtotal": 900_000, "eligible": 500_000, "shipping": 25_000}),
            {"id": "V3", "automatic_discount": 0, "voucher_discount": 0, "shipping": 25_000, "total": 925_000},
        )
        self.assertEqual(
            v2.calculate_order({"id": "V4", "subtotal": 900_000, "eligible": 500_001, "shipping": 25_000}),
            {"id": "V4", "automatic_discount": 40_000, "voucher_discount": 0, "shipping": 25_000, "total": 885_000},
        )
        # eligible chạm trần 90,000 (>= 1,125,000)
        self.assertEqual(
            v2.calculate_order({"id": "V5", "subtotal": 2_000_000, "eligible": 1_500_000, "shipping": 30_000}),
            {"id": "V5", "automatic_discount": 90_000, "voucher_discount": 0, "shipping": 0, "total": 1_910_000},
        )

    #Validate lỗi riêng của eligible
    def test_invalid_eligible(self):
        invalid_cases = [
            {"id": "E1", "subtotal": 600_000, "eligible": 600_001, "shipping": 30_000},  # eligible > subtotal
            {"id": "E2", "subtotal": 600_000, "eligible": -1, "shipping": 30_000},       # âm
            {"id": "E3", "subtotal": 600_000, "eligible": True, "shipping": 30_000},     # bool
            {"id": "E4", "subtotal": 600_000, "eligible": 500_000.0, "shipping": 30_000},# float
            {"id": "E5", "subtotal": 600_000, "eligible": "500000", "shipping": 30_000}, # str
            {"id": "E6", "subtotal": 600_000, "eligible": None, "shipping": 30_000},     # null
            {"id": "E7", "subtotal": 600_000, "shipping": 30_000},                       # thiếu eligible
        ]
        for case in invalid_cases:
            with self.subTest(case=case["id"]):
                self.assertEqual(v2.calculate_order(case), {"id": case["id"], "error": "INVALID_INPUT"})

    #Regression Test — khi eligible == subtotal, v2 phải ra GIỐNG HỆT v1
    def test_regression_matches_v1_when_eligible_equals_subtotal(self):
        subtotals = [0, 1, 499_999, 500_000, 500_001, 750_000, 1_049_999, 1_050_000, 1_125_000, 2_000_000, 1_000_000_000]
        shippings = [0, 30_000, 1_000_000_000]
        for s in subtotals:
            for sh in shippings:
                oid = f"R_{s}_{sh}"
                res_v1 = v1.calculate_order({"id": oid, "subtotal": s, "shipping": sh})
                res_v2 = v2.calculate_order({"id": oid, "subtotal": s, "eligible": s, "shipping": sh})
                self.assertEqual(res_v2, res_v1)

    #CLI đọc sample_v2.json và đọc stdin
    def test_cli_file_and_stdin(self):
        proc_file = subprocess.run(
            [sys.executable, str(V2_DIR / "checkout.py"), str(ROOT_DIR / "sample_v2.json")],
            capture_output=True, text=True, check=True,
        )
        out_file = json.loads(proc_file.stdout)
        self.assertEqual([x["id"] for x in out_file], ["S1", "S2", "S3"])
        self.assertEqual([x["total"] for x in out_file], [30_000, 30_001, 529_999])

        mixed = [
            {"id": "M1", "subtotal": 1_100_000, "eligible": 400_000, "shipping": 30_000},
            {"id": "M2", "subtotal": 500_000, "eligible": 600_000, "shipping": 30_000},
            {"id": "M3", "subtotal": 1_200_000, "eligible": 600_000, "shipping": 30_000},
        ]
        proc_stdin = subprocess.run(
            [sys.executable, str(V2_DIR / "checkout.py")],
            input=json.dumps(mixed),
            capture_output=True, text=True, check=True,
        )
        out_stdin = json.loads(proc_stdin.stdout)
        self.assertEqual(out_stdin[0]["total"], 1_100_000)
        self.assertEqual(out_stdin[1], {"id": "M2", "error": "INVALID_INPUT"})
        self.assertEqual(out_stdin[2]["total"], 1_152_000)


if __name__ == "__main__":
    unittest.main()