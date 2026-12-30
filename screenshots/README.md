# Ảnh minh chứng — LAB 02

Thư mục này đang **trống** (chưa có ảnh thực tế). Chụp trên máy của bạn rồi lưu đúng tên dưới đây.

| Tệp | Cách chụp | Phải thấy gì |
|---|---|---|
| `rpc-execution.png` | Chạy `python run_demo.py`; chụp cửa sổ terminal (có thể chụp 2 ảnh hoặc thu nhỏ font để thấy cả Phần 1 và Phần 2) | Phần marshalling mẫu (int/float/str/list/dict) và các lời gọi RPC: `add(17, 25) -> 42`, `upper('xin chào') -> 'XIN CHÀO'`, `stats([...]) -> {...}`, `RemoteError: ValueError: chia cho 0` |
| `rpc-trace-log.png` | Mở `trace_output.log` (Notepad/VS Code) hoặc chụp 2 terminal server + client; lấy đoạn đầu | Các dòng `[CLIENT] TX id=1 | CALL add(17, 25) | marshalled N bytes`, `[SKELETON] RX id=1 | unmarshalled N bytes | ...`, `[CLIENT] RX id=1 | ... result=42` |
| `unit-test.png` | Chạy `python test_rpc_stub.py`; chụp cuối output | `Ran 12 tests in ...` và `OK` |

## Cách chụp nhanh trên Windows

1. `Win + Shift + S` → chọn vùng → lưu vào thư mục này với tên đúng bảng trên.
2. Nếu muốn thấy log dài: mở Windows Terminal, chạy `python run_demo.py`, chụp 2 ảnh (Phần 1, Phần 2).
3. Sau khi có ảnh: mở `../README.md`, mục 11, thay ghi chú bằng `![mô tả](screenshots/rpc-execution.png)` v.v.

Không dùng ảnh từ Internet hoặc ảnh dựng lại từ kết quả không chạy.
