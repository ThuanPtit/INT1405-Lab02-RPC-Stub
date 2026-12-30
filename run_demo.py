"""run_demo.py - Lab 02: demo RPC Stub có marshalling qua TCP socket.

Chạy: python run_demo.py
Server chạy trong tiến trình này (thread nền), client kết nối qua TCP thật.
Toàn bộ log được in ra console và lưu vào trace_output.log (UTF-8).
"""

from __future__ import annotations

import sys
from typing import TextIO

from rpc_client import demo_calls
from rpc_server import build_service
from rpc_stub import MarshalError, marshal, unmarshal_all


class Tee:
    """Ghi đồng thời ra console và file log."""

    def __init__(self, *streams: TextIO) -> None:
        self.streams = streams

    def write(self, data: str) -> int:
        for stream in self.streams:
            stream.write(data)
        return len(data)

    def flush(self) -> None:
        for stream in self.streams:
            stream.flush()


def banner(text: str) -> None:
    print("\n" + "=" * 78)
    print("  " + text)
    print("=" * 78)


def demo_marshalling_offline() -> None:
    """In ví dụ marshalling không cần socket để thấy rõ định dạng byte."""
    samples = [
        ("int", 42),
        ("float", 3.5),
        ("bool", True),
        ("None", None),
        ("str UTF-8", "xin chào"),
        ("list", [1, "hai", False]),
        ("dict", {"id": 7, "items": ["a", "b"]}),
    ]
    print("Ví dụ marshalling (giá trị -> bytes -> giá trị):")
    for label, value in samples:
        encoded = marshal(value)
        decoded = unmarshal_all(encoded)
        assert decoded == value
        shown = encoded[:60] + (b"..." if len(encoded) > 60 else b"")
        print(f"  {label:<10} {value!r:<30} -> {shown!r} ({len(encoded)} bytes)")


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    log_file = open("trace_output.log", "w", encoding="utf-8")
    original = sys.stdout
    sys.stdout = Tee(original, log_file)

    server = None
    try:
        print("=" * 78)
        print("  LAB 02 - RPC STUB CÓ MARSHALLING (TCP SOCKET, PYTHON THUẦN)")
        print("=" * 78)
        print("Kiến trúc: Client --[TCP frame]--> ServerSkeleton --dispatch--> hàm dịch vụ")
        print("Marshalling: mỗi giá trị có thẻ kiểu (i, f, s, x, l, d, T, F, N).")

        banner("PHẦN 1: MINH HỌA MARSHALLING")
        demo_marshalling_offline()

        server = build_service()
        server.serve_in_thread()
        print(f"\n[DEMO] Server skeleton đang lắng nghe tại 127.0.0.1:{server.port}")

        banner("PHẦN 2: CÁC LỜI GỌI RPC QUA SOCKET")
        demo_calls(server.port)

        banner("PHẦN 3: KẾT LUẬN")
        print("1. ClientStub marshall tên hàm + tham số thành bytes trước khi gửi.")
        print("2. ServerSkeleton unmarshall yêu cầu, dispatch tới hàm, marshall kết quả trả về.")
        print("3. Lỗi nghiệp vụ (chia cho 0) và hàm không tồn tại được trả về dưới dạng")
        print("   RemoteError, không làm sập kết nối.")
        print("4. Chuỗi UTF-8 được mã hóa theo độ dài byte nên tiếng Việt không bị lỗi.")
        print("\n[HOÀN TẤT] Đã lưu log vào trace_output.log")
        return 0
    except (MarshalError, OSError) as exc:
        print(f"[LỖI] {exc}")
        return 1
    finally:
        if server is not None:
            server.shutdown()
        sys.stdout.flush()
        sys.stdout = original
        log_file.close()


if __name__ == "__main__":
    raise SystemExit(main())
