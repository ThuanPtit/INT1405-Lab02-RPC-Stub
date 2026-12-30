# Báo cáo thiết kế — Lab 02: RPC Stub có marshalling

## 1. Mục tiêu
Xây dựng chương trình RPC Client–Server cơ bản trong Python, làm rõ ba thành phần:
- **Marshalling**: chuyển tham số/kết quả thành chuỗi byte có kiểu để truyền qua mạng.
- **Stub phía client**: đóng gói lời gọi, gửi đi, giải nén kết quả.
- **Skeleton phía server**: giải nén yêu cầu, gọi hàm xử lý, đóng gói kết quả.

## 2. Thiết kế

### 2.1 Marshalling (`rpc_stub.py`)
Mỗi giá trị có thẻ kiểu ở đầu:
`N` (None), `T`/`F` (bool), `i...;` (int), `f...;` (float),
`s<len>:<bytes>` (str UTF-8), `x<len>:<bytes>` (bytes),
`l<count>:...` (list/tuple), `d<count>:...` (dict khóa str).
Chuỗi dùng độ dài tính bằng **byte** và mã hóa UTF-8, nên tiếng Việt có dấu
truyền đúng. Khi giải nén, `unmarshal_all()` báo lỗi nếu dữ liệu bị cắt,
sai thẻ kiểu hoặc còn byte dư.

### 2.2 Đóng khung TCP
Mỗi bản tin có tiền tố 4 byte độ dài (big-endian), tối đa 1 MiB.
`recv_frame()` đọc đủ số byte đã báo, nên một lời gọi luôn nằm trọn trong một frame.
Nếu frame vượt 1 MiB hoặc header sai, `recv_frame()` raise `MarshalError`;
`ServerSkeleton._handle_connection` bắt lỗi này, gửi lại frame `{"id": None,
"ok": False, "error": "framing_error: ..."}` cho client rồi đóng kết nối, thread
kết thúc gọn gàng và server vẫn nhận kết nối mới.

### 2.3 ClientStub
- Mỗi lời gọi có `id` tăng dần (1, 2, 3...).
- Request: `{"type": "CALL", "id": ..., "method": ..., "args": [...]}`.
- In log trước khi gửi: tên hàm, tham số, số byte sau marshalling.
- Sau khi nhận: kiểm tra `id` khớp, trả `result` nếu `ok = true`, nếu không thì
  raise `RemoteError(error)`.

### 2.4 ServerSkeleton
- `register(name, func)` đăng ký hàm dịch vụ.
- Mỗi kết nối client được xử lý bởi một thread riêng; nhiều client gọi đồng thời được.
- Với mỗi frame: unmarshal → dispatch → marshal response.
- Lỗi nghiệp vụ (ví dụ chia cho 0) được trả về dưới dạng `ok = false`, `error = "ValueError: chia cho 0"`.
- Hàm không tồn tại trả `unknown_method: <tên>`.
- Request hỏng trả `bad_request: ...`, server không sập.

## 3. Nhật ký lời gọi (trong `trace_output.log`)
Mỗi lời gọi có chuỗi log:
```
[CLIENT-STUB] TX id=1 | CALL add(17, 25) | marshalled 72 bytes
[SKELETON] RX id=1 | unmarshalled 72 bytes | method=add args=[17, 25]
[SERVER] id=1 exec add(17, 25) -> 42
[SKELETON] TX id=1 | ok=True | marshalled 25 bytes
[CLIENT-STUB] RX id=1 | unmarshalled 25 bytes | result=42
```
Nhờ đó thấy rõ: marshalling xảy ra ở client trước khi gửi, unmarshalling xảy ra ở
server, rồi lặp lại theo chiều ngược lại cho kết quả.

## 4. Tóm tắt kiểm thử
`test_rpc_stub.py` gồm 12 test (có thêm 2 test chặn frame > 1 MiB ở server và client):
- Marshalling: roundtrip nhiều kiểu (kể cả list/dict lồng nhau), UTF-8 tiếng Việt,
  từ chối byte dư, dữ liệu bị cắt, thẻ kiểu sai, kiểm tra vị trí kết thúc.
- Qua socket thật: gọi `add`, `upper`, `stats`; lỗi chia cho 0 trả `RemoteError`
  và kết nối vẫn dùng tiếp được; hàm không tồn tại trả lỗi; 5 client đồng thời.

## 5. Hành vi giao tiếp quan sát được
- Client và server chỉ trao đổi byte; hai bên tự hiểu nhau nhờ quy ước marshalling.
- Mỗi lời gọi là một cặp request/response trên cùng kết nối TCP.
- Kết quả trả về đúng kiểu Python ban đầu (`int`, `str`, `dict`...).
- Lỗi được truyền về có kiểm soát, không cần đóng kết nối.

## 6. Minh chứng
- Mã nguồn: `rpc_stub.py`, `rpc_server.py`, `rpc_client.py`, `run_demo.py`, `test_rpc_stub.py`.
- Log console: `trace_output.log`.
- Chạy lại: `python run_demo.py`, `python test_rpc_stub.py`.
