"""rpc_client.py - Client RPC mẫu dùng ClientStub.

Chạy riêng (khi rpc_server.py đang chạy):
    python rpc_client.py --host 127.0.0.1 --port 8200
"""

from __future__ import annotations

import argparse

from rpc_stub import ClientStub, RemoteError


def demo_calls(port: int, host: str = "127.0.0.1") -> None:
    """Thực hiện các lời gọi mẫu, in kết quả ra console."""
    with ClientStub(host, port) as stub:
        print("\n--- 1. Lời gọi RPC cơ bản (tham số int) ---")
        print("[CLIENT] add(17, 25)       ->", stub.call("add", 17, 25))
        print("[CLIENT] add(-4, 10)       ->", stub.call("add", -4, 10))

        print("\n--- 2. Chuỗi UTF-8 (độ dài tính bằng byte) ---")
        print("[CLIENT] upper('xin chào') ->", stub.call("upper", "xin chào"))
        print("[CLIENT] join_names([...]) ->",
              stub.call("join_names", ["An", "Bình", "Chi"], " | "))

        print("\n--- 3. Tham số và kết quả phức hợp (list, dict) ---")
        data = [4, 8, 15, 16, 23, 42]
        print(f"[CLIENT] stats({data}) ->", stub.call("stats", data))

        print("\n--- 4. Lỗi nghiệp vụ phía server được marshalling về client ---")
        try:
            stub.call("divide", 10, 0)
        except RemoteError as exc:
            print("[CLIENT] RemoteError:", exc)

        print("\n--- 5. Gọi hàm không tồn tại ---")
        try:
            stub.call("missing_method", 1)
        except RemoteError as exc:
            print("[CLIENT] RemoteError:", exc)


def main() -> int:
    parser = argparse.ArgumentParser(description="RPC client có marshalling (Lab 02)")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8200)
    args = parser.parse_args()
    demo_calls(args.port, args.host)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
