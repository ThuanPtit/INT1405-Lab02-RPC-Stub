"""rpc_server.py - Server RPC mẫu dùng ServerSkeleton.

Chạy riêng:
    python rpc_server.py --host 127.0.0.1 --port 8200
"""

from __future__ import annotations

import argparse
from typing import Any, Dict, List

from rpc_stub import ServerSkeleton


# ---------------------------------------------------------------------------
# Dịch vụ mẫu (mỗi hàm nhận tham số Python đã được unmarshal)
# ---------------------------------------------------------------------------
def add(a: int, b: int) -> int:
    if not isinstance(a, int) or not isinstance(b, int):
        raise TypeError("add cần hai số nguyên")
    return a + b


def upper(text: str) -> str:
    if not isinstance(text, str):
        raise TypeError("upper cần một chuỗi")
    return text.upper()


def divide(a: float, b: float) -> float:
    if b == 0:
        raise ValueError("chia cho 0")
    return a / b


def stats(numbers: List[float]) -> Dict[str, Any]:
    if not isinstance(numbers, list) or not numbers:
        raise ValueError("stats cần danh sách số không rỗng")
    total = sum(numbers)
    return {
        "count": len(numbers),
        "sum": total,
        "min": min(numbers),
        "max": max(numbers),
        "mean": total / len(numbers),
    }


def join_names(names: List[str], sep: str = ", ") -> str:
    if not isinstance(names, list):
        raise TypeError("join_names cần một danh sách")
    return sep.join(str(n) for n in names)


def build_service() -> ServerSkeleton:
    """Tạo skeleton và đăng ký các hàm dịch vụ."""
    skeleton = ServerSkeleton()
    skeleton.register("add", add)
    skeleton.register("upper", upper)
    skeleton.register("divide", divide)
    skeleton.register("stats", stats)
    skeleton.register("join_names", join_names)
    return skeleton


def main() -> int:
    parser = argparse.ArgumentParser(description="RPC server có marshalling (Lab 02)")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8200)
    args = parser.parse_args()

    skeleton = ServerSkeleton(host=args.host, port=args.port)
    skeleton.register("add", add)
    skeleton.register("upper", upper)
    skeleton.register("divide", divide)
    skeleton.register("stats", stats)
    skeleton.register("join_names", join_names)
    print(f"[SERVER] RPC server sẵn sàng tại {args.host}:{args.port}")
    print("[SERVER] Dịch vụ: add, upper, divide, stats, join_names")
    print("[SERVER] Nhấn Ctrl+C để dừng.")
    try:
        skeleton.serve_forever()
    except KeyboardInterrupt:
        print("\n[SERVER] Đang dừng...")
    finally:
        skeleton.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
