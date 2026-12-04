import json
import subprocess
import sys
import unittest
from pathlib import Path

V1_DIR = Path(__file__).resolve().parent
ROOT_DIR = V1_DIR.parent
sys.path.insert(0, str(V1_DIR))

from checkout import calculate_order

class TestCheckout(unittest.TestCase):
    #biên giảm giá 8% cho subtotal > 500,000
    def test_discount_boundary(self):
        self.assertEqual(
            calculate_order({"id": "B0", "subtotal": 0, "shipping": 30_000}),
            {"id": "B0", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30_000, "total": 30_000},
        )
        self.assertEqual(
            calculate_order({"id": "B1", "subtotal": 500_000, "shipping": 30_000}),
            {"id": "B1", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30_000, "total": 530_000},
        )
        self.assertEqual(
            calculate_order({"id": "B2", "subtotal": 500_001, "shipping": 30_000}),
            {"id": "B2", "automatic_discount": 40_000, "voucher_discount": 0, "shipping": 30_000, "total": 490_001},
        )
        
    #biên miễn phí giao hàng cho subtotal >= 1,050,000, trần 90,000 (từ 1,125,000) và biên 1 tỷ
    def test_freeship_and_cap_boundary(self):
        self.assertEqual(
            calculate_order({"id": "F1", "subtotal": 1_049_999,  "shipping": 30_000}),
            {"id": "F1", "automatic_discount": 83_999, "voucher_discount": 0, "shipping": 30_000, "total": 996_000},
        )
        self.assertEqual(
            calculate_order({"id": "F2", "subtotal": 1_050_000,  "shipping": 30_000}),
            {"id": "F2", "automatic_discount": 84_000, "voucher_discount": 0, "shipping": 0, "total": 966_000},
        )
        self.assertEqual(
            calculate_order({"id": "F3", "subtotal": 1_125_000,  "shipping": 30_000}),
            {"id": "F3", "automatic_discount": 90_000, "voucher_discount": 0, "shipping": 0, "total": 1_035_000},
        )
        self.assertEqual(
            calculate_order({"id": "F4", "subtotal": 1_000_000_000,  "shipping": 1_000_000_000}),
            {"id": "F4", "automatic_discount": 90_000, "voucher_discount": 0, "shipping": 0, "total": 999_910_000},
        )
        
    #dữ liệu sai (bool, float, str, None, ngoài biên, thiếu key)
    def test_invalid_input(self):
        invalid_cases = [
            {"id": "E1", "subtotal": True, "shipping": 30_000},
            {"id": "E2", "subtotal": 600_000, "shipping": False},
            {"id": "E3", "subtotal": 600_000.0, "shipping": 30_000},
            {"id": "E4", "subtotal": "600000", "shipping": 30_000},
            {"id": "E5", "subtotal": None, "shipping": 30_000},
            {"id": "E6", "subtotal": -1, "shipping": 30_000},
            {"id": "E7", "subtotal": 1_000_000_001, "shipping": 30_000},
            {"id": "E8", "subtotal": 600_000},  
        ]
        for case in invalid_cases:
            with self.subTest(case = case["id"]):
                self.assertEqual(
                    calculate_order(case),
                    {"id": case["id"], "error": "INVALID_INPUT"}
                )
    #trường dư bị skip
    def test_extra_fields_ignored(self):
        res = calculate_order({"id": "X1", "subtotal": 600_000, "shipping": 20_000, "voucher": "SALE50", "note": "Hi"})
        self.assertEqual(
            res,
            {"id": "X1", "automatic_discount": 48_000, "voucher_discount": 0, "shipping": 20_000, "total": 572_000},
        )
        
    #CLI đọc file sample_input.json và đọc stdin có trộn đơn lỗi
    def test_cli_file_and_stdin(self):
        # Test chế độ file vói sample_input.json
        proc_file = subprocess.run(
            [sys.executable, str(V1_DIR / "checkout.py"), str(ROOT_DIR / "sample_v1.json")],
            capture_output=True, text=True, check=True,
        )
        out_file = json.loads(proc_file.stdout)
        self.assertEqual([x["id"] for x in out_file], ["S1", "S2", "S3"])
        self.assertEqual([x["total"] for x in out_file], [30_000, 30_001, 529_999])
        # Test chế độ stdin: 1 đơn lỗi nằm giữa không làm dừng mảng
        mixed = [
            {"id": "M1", "subtotal": 600_000, "shipping": 20_000},
            {"id": "M2", "subtotal": True, "shipping": 20_000},
            {"id": "M3", "subtotal": 1_050_000, "shipping": 20_000},
        ]
        proc_stdin = subprocess.run(
            [sys.executable, str(V1_DIR / "checkout.py")],
            input=json.dumps(mixed),
            capture_output=True, text=True, check=True,
        )
        out_stdin = json.loads(proc_stdin.stdout)
        self.assertEqual(len(out_stdin), 3)
        self.assertEqual(out_stdin[0]["total"], 572_000)
        self.assertEqual(out_stdin[1], {"id": "M2", "error": "INVALID_INPUT"})
        self.assertEqual(out_stdin[2]["total"], 966_000)
if __name__ == "__main__":
    unittest.main()