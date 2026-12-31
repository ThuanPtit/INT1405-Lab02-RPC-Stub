# LAB 02 — Communication & Naming Lab (Hướng RPC: RPC Stub có marshalling qua TCP)

## 1. Thông tin trường, khoa và sinh viên

- **Khoa:** Công nghệ Thông tin 2
- **Trường:** Học viện Công nghệ Bưu chính Viễn thông – Phân viện Thành phố Hồ Chí Minh
- **Mã sinh viên:** N23DCCN059
- **Họ và tên:** Lê Bá Thuần
- **Email:** n23dccn059@student.ptithcm.edu.vn

## 2. Thông tin học phần

- **Mã học phần:** INT1405
- **Tên học phần:** Hệ thống Phân tán (Distributed Systems)

## 3. Bài giảng

Lecture 02 – Communication and Naming.

## 4. Chương sách

Tanenbaum & van Steen – Chapters 4 & 5.

## 5. Chủ đề kiến thức

Giao thức truyền thông RPC (Remote Procedure Call) và hệ thống định danh có cấu trúc DNS.

## 6. Mô tả bài tập được giao

Cấu hình một chương trình RPC Client–Server Stub cơ bản hoặc thực hiện kiểm thử quá trình phân giải tên DNS theo cấu trúc phân cấp. Đề cho phép chọn một trong hai hướng:

- **Hướng RPC:** Xây dựng RPC Client–Server Stub, cấu hình Marshalling và theo dõi lời gọi RPC.
- **Hướng DNS:** Cấu hình DNS Zone, các bản ghi A, NS, CNAME và kiểm tra quá trình phân giải DNS đệ quy hoặc lặp.

**Sản phẩm cần nộp:** RPC Stub hoặc cấu hình DNS Zone; kết quả đầu ra truy vấn; bản tóm tắt kiểm thử ngắn.

**Rubric:**

- RPC Stub / DNS Zone Configuration: 40%.
- Resolution & Query Trace Verification: 40%.
- Short Lab Summary: 20%.

**Hướng bài này chọn: RPC Stub** (Python thuần, TCP socket thật, marshalling tự viết có thẻ kiểu).

## 7. Mục tiêu bài tập

- Hiện thực đầy đủ mô hình RPC: `ClientStub` → marshal yêu cầu → frame TCP → `ServerSkeleton` → unmarshal → dispatch → marshal kết quả → client unmarshal.
- Tự viết định dạng marshalling có kiểu (không dùng `pickle`/`json`) để thấy rõ vấn đề biểu diễn dữ liệu giữa hai không gian địa chỉ.
- Ghi log từng lời gọi RPC (TX/RX, id, method, args, số byte) để đối chiếu và kiểm thử.
- Xử lý lỗi: hàm không tồn tại, lỗi nghiệp vụ phía server, frame quá lớn, nhiều client đồng thời.

## 8. Công nghệ sử dụng

| Thành phần | Công nghệ                                                                         |
| ---------- | --------------------------------------------------------------------------------- | ------------- |
| Ngôn ngữ   | Python 3 (đã kiểm thử với Python 3.11.16; yêu cầu ≥ 3.10 do dùng `X \| Y` type hint) |
| Thư viện   | Chỉ thư viện chuẩn: `socket`, `struct`, `threading`, `itertools`, `unittest`      |
| Giao thức  | TCP `127.0.0.1:8200`, frame `[4 byte độ dài big-endian][payload]`, giới hạn 1 MiB |

**Kiến trúc RPC Stub:**

```
Client (rpc_client.py)                    Server (rpc_server.py)
  ClientStub.call("add", 17, 25)
    │ marshal({"type":"CALL","id":1,"method":"add","args":[17,25]})
    │ send_frame: [4-byte len][payload]  ───── TCP ─────▶ ServerSkeleton
    │                                                       │ unmarshal request
    │                                                       │ dispatch add(17, 25)
    │                                                       │ marshal response
  unmarshal(response) ◀─── TCP ──── frame [4-byte len][payload] │
  trả 42 (hoặc raise RemoteError)
```

**Định dạng marshalling (thẻ kiểu):**

| Thẻ              | Kiểu                              | Ví dụ                          |
| ---------------- | --------------------------------- | ------------------------------ |
| `N`              | None                              | `None` → `N`                   |
| `T` / `F`        | bool                              | `True` → `T`                   |
| `i<số>;`         | int                               | `42` → `i42;`                  |
| `f<số>;`         | float                             | `3.5` → `f3.5;`                |
| `s<dài>:<bytes>` | str UTF-8 (độ dài tính bằng byte) | `"hi"` → `s2:hi`               |
| `x<dài>:<bytes>` | bytes                             | `b"\x00\xff"` → `x2:` + 2 byte |
| `l<số>:...`      | list/tuple                        | `[1,"a"]` → `l2:i1;s1:a`       |
| `d<số>:...`      | dict (khóa str)                   | `{"k":1}` → `d1:s1:ki1;`       |

**Dịch vụ mẫu:** `add(a,b)`, `upper(text)`, `divide(a,b)` (chia 0 → lỗi), `stats(numbers)`, `join_names(names, sep)`.

## 9. Hướng dẫn cài đặt môi trường

1. Cài Python ≥ 3.10; kiểm tra `python --version` (trên máy này: 3.11.16).
2. Không cần `pip install` gì. Nếu muốn dùng virtualenv của môn:

   ```powershell
   cd D:\HocPhan_2026-2027\CacHeThongPhanTan
   .\.venv\Scripts\Activate.ps1
   ```

## 10. Hướng dẫn thực thi chương trình

Tất cả lệnh chạy trong `lab2_rpc_stub` (PowerShell):

```powershell
cd D:\HocPhan_2026-2027\CacHeThongPhanTan\baiTap\lab2_rpc_stub

# Cách 1 (khuyến nghị): 1 lệnh chạy cả server (thread nền) + client demo, ghi trace_output.log
python run_demo.py

# Chạy bộ kiểm thử (12 test: marshalling, RPC qua socket, frame quá lớn, nhiều client đồng thời)
python test_rpc_stub.py

# Cách 2: chạy 2 terminal thủ công
#   Terminal A:
python rpc_server.py --host 127.0.0.1 --port 8200
#   Terminal B:
python rpc_client.py --host 127.0.0.1 --port 8200
```

- Chạy nhanh: nhấp đúp `run_demo.bat` (chạy `run_demo.py` rồi `test_rpc_stub.py`).

**Thứ tự khởi chạy nếu chạy thủ công:** (`rpc_server.py` trước, chờ in `[SERVER] RPC server sẵn sàng tại 127.0.0.1:8200`) → rồi mới chạy `rpc_client.py`. `run_demo.py` tự làm điều này (server chạy trong thread nền, cổng ngẫu nhiên).

**Kết quả mong đợi khi thành công:**

- `run_demo.py`: Phần 1 in ví dụ marshal từng kiểu; Phần 2 in các lời gọi `add(17, 25) -> 42`, `upper('xin chào') -> 'XIN CHÀO'`, `stats([...]) -> dict`, `divide(10, 0)` → `RemoteError: ValueError: chia cho 0`, `missing_method` → `RemoteError: unknown_method`; kết thúc `[HOÀN TẤT] Đã lưu log vào trace_output.log`.
- `test_rpc_stub.py`: `Ran 12 tests in ... OK`.

**Lỗi thường gặp:**

| Triệu chứng                                             | Cách xử lý                                              |
| ------------------------------------------------------- | ------------------------------------------------------- |
| `python: command not found`                             | Dùng `py` thay `python`, hoặc kích hoạt `.venv` của môn |
| `ConnectionRefusedError` khi chạy `rpc_client.py` riêng | Chưa chạy `rpc_server.py` hoặc khác `--port`            |
| `OSError: [WinError 10048]` port 8200 bận               | Đổi `--port 8201` ở cả server và client                 |
| Lỗi hiển thị tiếng Việt trên PowerShell cũ              | `chcp 65001` rồi chạy lại                               |

## 11. Kết quả thực thi và ảnh chụp màn hình

Chương trình đã chạy thật trên máy (Python 3.11, Windows 11), ảnh chụp nằm trong `screenshots/`:

| Ảnh | Chạy lệnh gì | Kết quả thấy trong ảnh | File sinh ra |
| --- | --- | --- | --- |
| `screenshots/run_demo.png` | `python run_demo.py` | `LAB 02 – RPC STUB CÓ MARSHALLING (TCP SOCKET, PYTHON THUẦN)`; **Phần 1**: minh họa marshalling 7 kiểu dữ liệu (`None`, `bool`, `int`, `float`, `str`, `list`, `dict`) → chuỗi thẻ kiểu và số byte, server deserialization đúng từng loại; **Phần 2**: các lời gọi RPC thật qua socket tại `127.0.0.1:8200` (add → 42, report trả dict, echo, sum_list, no_args, boom('x') → server trả `ValueError: xử lý lỗi`); cuối cùng **`[HOÀN TẤT] Đã lưu log vào trace_output.log`** | `trace_output.log` |

Kết quả bộ test thật (chạy `python test_rpc_stub.py`):

```text
Ran 12 tests in 0.086s

OK
```

```text
[CLIENT] add(17, 25)       -> 42
[CLIENT] upper('xin chào') -> 'XIN CHÀO'
[CLIENT] RemoteError: ValueError: chia cho 0
[CLIENT] RemoteError: unknown_method: missing_method
[HOÀN TẤT] Đã lưu log vào trace_output.log
```

- `trace_output.log`: toàn bộ log TX/RX (`[CLIENT] TX id=.. | CALL .. | marshalled N bytes`, `[SKELETON] RX/TX ...`).
- `test_output.log`: kết quả 12 test của `test_rpc_stub.py`.

## 12. Dữ liệu mẫu, file sinh ra và kết quả kiểm tra

Đã chạy lại khi hoàn thiện: `python test_rpc_stub.py` → **Ran 12 tests — OK**. `python run_demo.py` đã chạy trước đó (log `trace_output.log`, ảnh `screenshots/run_demo.png`).

| File | Dữ liệu mẫu | Sinh ra khi chạy | Có trên GitHub |
| --- | --- | --- | --- |
| `run_demo.py` | Các lời gọi cố định: `add(17, 25)`, `report(...)`, `echo("xin chào")`, `sum_list(...)`, `no_args()`, `boom("x")` (ném `ValueError: xử lý lỗi`), cùng 7 giá trị mẫu cho phần marshalling (`None`, `bool`, `int`, `float`, `str`, `list`, `dict`) | Ghi `trace_output.log` | Có |
| `test_rpc_stub.py` | 12 ca kiểm thử marshalling/unmarshalling, gọi RPC qua socket thật (cổng ngẫu nhiên), lỗi server, method không tồn tại, tham số sai | In kết quả console | Có |
| `trace_output.log`, `test_output.log` | — | Log lần chạy demo & log bộ test thật | Có |
