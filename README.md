# Bài thực hành A05

## 1. Cấu trúc file nộp

```text
A05/
├── orders.csv            # dữ liệu đầu vào Bài 1
├── report.txt            # báo cáo đề
├── part1_clean.py        # script làm sạch dữ liệu Bài 1 (Python chuẩn)
├── Bai_1.ipynb           # notebook tách từng bước lọc để soi data & đối chiếu pandas
├── clean.csv             # kết quả Bài 1 (20 đơn hợp lệ)
├── excluded.csv          # kết quả Bài 1 (30 dòng bị loại)
├── summary.json          # tổng hợp Bài 1
├── sample_v1.json        # mẫu đầu vào v1
├── sample_v2.json        # mẫu đầu vào v2
├── v1/
│   ├── checkout.py       # Bài 2 (v1)
│   └── test_v1.py        # unit test v1
├── v2/
│   ├── checkout.py       # Bài 3 (v2)
│   └── test_v2.py        # unit test v2 + regression test với v1
└── README.md
```

Môi trường: Python 3.12 (các file `.py` và bộ test chỉ dùng thư viện chuẩn, không cần cài thêm package).

## 2. Cách chạy

Đứng tại thư mục gốc `A05/`:

```bash
# Bài 1: tạo lại clean.csv, excluded.csv, summary.json
python part1_clean.py

# Bài 2 (v1): đọc từ file hoặc stdin
python v1/checkout.py sample_v1.json
Get-Content sample_v1.json -Raw | python v1/checkout.py   # PowerShell

# Bài 3 (v2): đọc từ file hoặc stdin
python v2/checkout.py sample_v2.json
Get-Content sample_v2.json -Raw | python v2/checkout.py   # PowerShell

# Chạy toàn bộ bộ kiểm thử tự động (v1, v2 và regression test)
python -m unittest -v v1/test_v1.py v2/test_v2.py
```

## 3. Phân tích Bài 1

### Sai sót trong báo cáo nháp (`report.txt`)
Báo cáo nháp ghi có 50 dòng, doanh thu = 24,470,150 VND là do cộng trực tiếp toàn bộ cột `amount` của dữ liệu thô (gồm cả những dòng không hợp lệ):
- Chưa loại bản sao (`DUPLICATE`): có 5 dòng trùng (`O012`, `O030`, `O002`, `O001`, `O006`), làm lệch 1,550,025 theo giá trị thô cột `amount`.
- Tính cả đơn chưa hoàn thành (`STATUS`): gồm 22 đơn không phải `COMPLETED`, trong đó 7 đơn `CANCELLED` (5,450,000), 8 đơn `PENDING` (4,560,000) và 7 đơn `REFUNDED` (3,940,000), tổng cộng đội thêm 13,950,000 VND.
- Không lọc dữ liệu lỗi (`MISSING_AMOUNT`, `NEGATIVE_AMOUNT`): không loại đơn `O012` bị thiếu tiền và cộng luôn số âm `-100` của đơn `O018`.
- Bỏ qua đơn vị tiền tệ (`CURRENCY`): cộng thẳng `200 EUR` (`O024`, tiền tệ không hỗ trợ) như 200 VND, và cộng `25 USD` (`O006`) như 25 VND thay vì quy đổi `25 * 24,500 = 612,500 VND` (thiếu 612,475 VND).
- Kết luận trong báo cáo suy diễn khách có doanh thu cao nhất là khách có lợi nhuận cao nhất và đề xuất cấp toàn bộ ngân sách ưu đãi cho khách đó là không đủ cơ sở.

Sau khi làm sạch, chỉ còn **20 đơn hợp lệ** với tổng doanh thu **9,582,500 VND** (30 dòng bị loại).

### Khách hàng có doanh thu cao nhất
Khách hàng `C02` có doanh thu `COMPLETED` cao nhất: **2,290,000 VND** (gồm 4 đơn: `O043`, `O001`, `O036`, `O008`). Tiếp theo là `C07` với 1,792,500 VND (3 đơn, giá trị trung bình mỗi đơn là 597,500 VND, cao hơn `C02` là 572,500 VND) và `C03` với 1,620,000 VND (4 đơn, trong đó có 1 đơn 0 VND).

### Có xác định được lợi nhuận và nên phân bổ toàn bộ ngân sách cho `C02` không?
- Không thể xác định lợi nhuận vì hiện tại dữ liệu chỉ có doanh thu, không có giá vốn, chi phí vận hành/giao hàng/khuyến mãi/hoàn hủy và thuế đi kèm nên doanh thu cao chưa đủ cơ sở để kết luận lợi nhuận cao.
- Không nên phân bổ toàn bộ ngân sách ưu đãi cho `C02` vì số đơn của `C02` rất nhỏ (`C02` chỉ hơn `C07` đúng 1 đơn; ngoài ra `C04` còn có đơn 200 EUR bị loại do chưa hỗ trợ tiền tệ nên bảng xếp hạng chưa phản ánh hết tiềm năng), rủi ro tập trung cao, và chưa có cơ sở chứng minh ưu đãi sẽ tạo ra doanh thu tăng thêm (incremental uplift) thay vì trợ giá cho các đơn khách vốn đã tự mua.

### Dữ liệu cần bổ sung
- Giá vốn bán hàng hoặc biên lợi nhuận theo sản phẩm/đơn hàng.
- Chi phí vận chuyển, đóng gói, phí thanh toán, chi phí khuyến mãi (số voucher đã áp dụng, mức giảm trên từng sản phẩm/đơn) và chi phí xử lý đơn hủy/hoàn trả.
- Lịch sử mua hàng theo thời gian, tần suất mua lặp lại và tỷ lệ giữ chân khách hàng.
- Dữ liệu phản ứng của khách hàng với các chiến dịch khuyến mãi trước đây, tổng ngân sách và mục tiêu của chiến dịch.

### Cách đối chiếu kết quả
- Kiểm tra bảo toàn (`assert`): xác nhận `valid_orders (20) + excluded (30) = 50` dòng gốc; không có `order_id` trùng trong `clean.csv`; tổng `revenue_by_customer` bằng đúng `revenue_vnd` (9,582,500 VND).
- Đối chiếu cầu nối doanh thu (Revenue Bridge): quy đổi từng nhóm sai lệch từ 24,470,150 về 9,582,500 khớp từng đồng (`24,470,150 - 1,550,025 - 13,950,000 + 100 - 200 + 612,475 = 9,582,500`).
- Đối chiếu độc lập: cài đặt lại logic lọc bằng `pandas` (`drop_duplicates`, boolean mask, `groupby`) trong `Bai_1.ipynb` và kiểm tra khớp 100% với luồng chính viết bằng thư viện chuẩn `csv`.

## 4. Thay đổi từ v1 sang v2 (Bài 3)

So với `v1/checkout.py`, bản `v2/checkout.py` sửa đúng 3 chỗ:
1. Bắt buộc thêm trường `eligible` ở input và kiểm tra `type(eligible) is int` và `0 <= eligible <= subtotal` (sai trả `INVALID_INPUT`).
2. Đổi điều kiện và công thức giảm giá 8% từ `subtotal` sang `eligible`: nếu `eligible > 500,000` thì giảm `min((eligible * 8) // 100, 90_000)`, ngược lại bằng `0`.
3. Giữ nguyên điều kiện miễn phí giao hàng (`subtotal >= 1,050,000`) và công thức tổng (`total = subtotal - automatic_discount - voucher_discount + shipping`) dựa trên `subtotal` đầy đủ.

Để chắc chắn không làm hỏng hành vi cũ của v1, trong `v2/test_v2.py` có thêm bài test `test_regression_matches_v1_when_eligible_equals_subtotal` chạy qua các mốc biên với `eligible == subtotal` và so sánh kết quả trực tiếp với `v1/checkout.py`.

## 5. Kết quả chạy thực tế

Bài 1 (`python part1_clean.py`):
```text
Done: valid_orders=20, excluded=30, revenue_vnd=9582500
```

### Bài 2 (`python v1/checkout.py sample_v1.json`)
```json
[
  {
    "id": "S1",
    "automatic_discount": 0,
    "voucher_discount": 0,
    "shipping": 30000,
    "total": 30000
  },
  {
    "id": "S2",
    "automatic_discount": 0,
    "voucher_discount": 0,
    "shipping": 30000,
    "total": 30001
  },
  {
    "id": "S3",
    "automatic_discount": 0,
    "voucher_discount": 0,
    "shipping": 30000,
    "total": 529999
  }
]
```

### Bài 3 (`python v2/checkout.py sample_v2.json`)
```json
[
  {
    "id": "S1",
    "automatic_discount": 0,
    "voucher_discount": 0,
    "shipping": 30000,
    "total": 30000
  },
  {
    "id": "S2",
    "automatic_discount": 0,
    "voucher_discount": 0,
    "shipping": 30000,
    "total": 30001
  },
  {
    "id": "S3",
    "automatic_discount": 0,
    "voucher_discount": 0,
    "shipping": 30000,
    "total": 529999
  }
]
```

Kết quả bộ kiểm thử (`python -m unittest -v v1/test_v1.py v2/test_v2.py`):
```text
test_cli_file_and_stdin (v1.test_v1.TestCheckout.test_cli_file_and_stdin) ... ok
test_discount_boundary (v1.test_v1.TestCheckout.test_discount_boundary) ... ok
test_extra_fields_ignored (v1.test_v1.TestCheckout.test_extra_fields_ignored) ... ok
test_freeship_and_cap_boundary (v1.test_v1.TestCheckout.test_freeship_and_cap_boundary) ... ok
test_invalid_input (v1.test_v1.TestCheckout.test_invalid_input) ... ok
test_cli_file_and_stdin (v2.test_v2.TestCheckoutV2.test_cli_file_and_stdin) ... ok
test_eligible_less_than_subtotal (v2.test_v2.TestCheckoutV2.test_eligible_less_than_subtotal) ... ok
test_invalid_eligible (v2.test_v2.TestCheckoutV2.test_invalid_eligible) ... ok
test_regression_matches_v1_when_eligible_equals_subtotal (v2.test_v2.TestCheckoutV2.test_regression_matches_v1_when_eligible_equals_subtotal) ... ok

----------------------------------------------------------------------
Ran 9 tests in 0.108s

OK
```

## 6. Giả định, giới hạn & cách dùng AI

- Bài 1 giả định các giá trị khác rỗng của cột `amount` đều là số nguyên hợp lệ, chỉ hỗ trợ `VND` và `USD` với tỷ giá cố định 24,500 VND/USD. Lúc đầu mình tách từng bước lọc ra từng cell trong `Bai_1.ipynb` để soi dữ liệu và từng bị hụt dòng `excluded` do chạy lại cell không theo thứ tự, nên đã thêm các dòng `assert` kiểm tra bảo toàn và đóng gói lại thành `part1_clean.py` để chạy 1 mạch ổn định.
- Bài 2 và 3 giả định đầu vào là một mảng JSON hợp lệ, mỗi phần tử có `id` là chuỗi không rỗng. Dùng `type(val) is int` để chặn `bool` (vì trong Python `bool` là lớp con của `int`) và dùng phép chia nguyên `(x * 8) // 100` để tránh sai số số thực.
- Cách dùng AI: có dùng AI để giải thích kỹ các yêu cầu dễ nhầm của đề, review lỗi trong code/test (ví dụ tên key `shipping`, điều kiện biên `eligible`, lỗi chạy ngược cell notebook) và gợi ý cấu trúc bộ test tự động. Toàn bộ code, số liệu và 9/9 test case đều đã tự chạy kiểm tra lại trên máy.
