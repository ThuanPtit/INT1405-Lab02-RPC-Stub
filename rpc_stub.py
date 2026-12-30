"""rpc_stub.py - RPC Stub có marshalling, chạy trên TCP socket thật.

Kiến trúc:
    ClientStub.call(method, *args)
        -> marshal(request)            # đóng gói dữ liệu có kiểu
        -> gửi frame [4 byte độ dài][payload]
        -> ServerSkeleton nhận frame
        -> unmarshal(request)          # giải nén dữ liệu
        -> gọi hàm xử lý (dispatch)
        -> marshal(response) -> gửi trả frame
        -> ClientStub unmarshal(response) -> trả kết quả hoặc raise RemoteError

Định dạng marshalling (mã hóa nhị phân, mỗi giá trị có thẻ kiểu):
    N                   None
    T / F               True / False
    i<số>;              int      (ví dụ: i42;)
    f<số>;              float    (ví dụ: f3.5;)
    s<độ dài>:<bytes>   str      (UTF-8, độ dài tính bằng byte)
    x<độ dài>:<bytes>   bytes
    l<số phần tử>:...   list/tuple
    d<số cặp>:...       dict     (khóa là str)

Chỉ dùng thư viện chuẩn của Python.
"""

from __future__ import annotations

import itertools
import socket
import struct
import threading
from typing import Any, Callable, Dict, List, Tuple

MAX_FRAME_BYTES = 1 << 20          # 1 MiB: chặn frame quá lớn gây lỗi bộ nhớ
_LOG_LOCK = threading.Lock()


class MarshalError(Exception):
    """Dữ liệu không hợp lệ khi marshalling/unmarshalling."""


class RemoteError(Exception):
    """Lỗi do phía server trả về (hoặc server báo lời gọi thất bại)."""


def log(prefix: str, message: str) -> None:
    """In log có khóa để các thread không xen kẽ ký tự."""
    with _LOG_LOCK:
        print(f"{prefix} {message}", flush=True)


def format_args(args: Tuple[Any, ...] | List[Any]) -> str:
    return "(" + ", ".join(repr(a) for a in args) + ")"


# ---------------------------------------------------------------------------
# Marshalling / Unmarshalling
# ---------------------------------------------------------------------------
def marshal(obj: Any) -> bytes:
    """Đóng gói một giá trị Python thành bytes có thẻ kiểu."""
    if obj is None:
        return b"N"
    if isinstance(obj, bool):
        return b"T" if obj else b"F"
    if isinstance(obj, int):
        return b"i" + str(obj).encode("ascii") + b";"
    if isinstance(obj, float):
        return b"f" + repr(obj).encode("ascii") + b";"
    if isinstance(obj, str):
        raw = obj.encode("utf-8")
        return b"s" + str(len(raw)).encode("ascii") + b":" + raw
    if isinstance(obj, (bytes, bytearray)):
        raw = bytes(obj)
        return b"x" + str(len(raw)).encode("ascii") + b":" + raw
    if isinstance(obj, (list, tuple)):
        parts = b"".join(marshal(item) for item in obj)
        return b"l" + str(len(obj)).encode("ascii") + b":" + parts
    if isinstance(obj, dict):
        parts = []
        for key, value in obj.items():
            if not isinstance(key, str):
                raise MarshalError(f"khóa dict phải là str, nhận {type(key).__name__}")
            parts.append(marshal(key))
            parts.append(marshal(value))
        return b"d" + str(len(obj)).encode("ascii") + b":" + b"".join(parts)
    raise MarshalError(f"kiểu không hỗ trợ: {type(obj).__name__}")


def _read_until(data: bytes, marker: bytes, start: int) -> Tuple[int, int]:
    """Tìm `marker` từ vị trí `start`, trả (vị trí, vị trí sau marker)."""
    pos = data.find(marker, start)
    if pos < 0:
        raise MarshalError("dữ liệu bị cắt hoặc thiếu dấu phân cách")
    return pos, pos + len(marker)


def unmarshal(data: bytes, offset: int = 0) -> Tuple[Any, int]:
    """Giải nén một giá trị từ `data` tại `offset`. Trả (giá trị, vị trí kế tiếp)."""
    if offset >= len(data):
        raise MarshalError("thiếu dữ liệu")
    tag = data[offset:offset + 1]
    pos = offset + 1

    if tag == b"N":
        return None, pos
    if tag == b"T":
        return True, pos
    if tag == b"F":
        return False, pos

    if tag == b"i":
        end, nxt = _read_until(data, b";", pos)
        try:
            return int(data[pos:end].decode("ascii")), nxt
        except (ValueError, UnicodeDecodeError) as exc:
            raise MarshalError(f"int không hợp lệ: {exc}") from exc

    if tag == b"f":
        end, nxt = _read_until(data, b";", pos)
        try:
            return float(data[pos:end].decode("ascii")), nxt
        except (ValueError, UnicodeDecodeError) as exc:
            raise MarshalError(f"float không hợp lệ: {exc}") from exc

    if tag in (b"s", b"x"):
        end, nxt = _read_until(data, b":", pos)
        try:
            length = int(data[pos:end].decode("ascii"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise MarshalError(f"độ dài không hợp lệ: {exc}") from exc
        if length < 0 or nxt + length > len(data):
            raise MarshalError("độ dài vượt quá dữ liệu")
        raw = data[nxt:nxt + length]
        if tag == b"x":
            return raw, nxt + length
        try:
            return raw.decode("utf-8"), nxt + length
        except UnicodeDecodeError as exc:
            raise MarshalError(f"UTF-8 không hợp lệ: {exc}") from exc

    if tag in (b"l", b"d"):
        end, nxt = _read_until(data, b":", pos)
        try:
            count = int(data[pos:end].decode("ascii"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise MarshalError(f"số phần tử không hợp lệ: {exc}") from exc
        if count < 0:
            raise MarshalError("số phần tử âm")
        cur = nxt
        if tag == b"l":
            items = []
            for _ in range(count):
                value, cur = unmarshal(data, cur)
                items.append(value)
            return items, cur
        result: Dict[Any, Any] = {}
        for _ in range(count):
            key, cur = unmarshal(data, cur)
            if not isinstance(key, str):
                raise MarshalError(f"khóa dict phải là str, nhận {type(key).__name__}")
            value, cur = unmarshal(data, cur)
            result[key] = value
        return result, cur

    raise MarshalError(f"thẻ kiểu không hợp lệ: {tag!r} tại vị trí {offset}")


def unmarshal_all(data: bytes) -> Any:
    """Giải nén đúng một giá trị và báo lỗi nếu còn byte dư."""
    value, end = unmarshal(data, 0)
    if end != len(data):
        raise MarshalError(f"có {len(data) - end} byte dư sau giá trị")
    return value


# ---------------------------------------------------------------------------
# Đóng khung TCP: [4 byte độ dài big-endian][payload]
# ---------------------------------------------------------------------------
def send_frame(sock: socket.socket, payload: bytes) -> None:
    if len(payload) > MAX_FRAME_BYTES:
        raise MarshalError(f"frame {len(payload)} byte vượt giới hạn {MAX_FRAME_BYTES}")
    sock.sendall(struct.pack(">I", len(payload)) + payload)


def _recv_exact(sock: socket.socket, size: int) -> bytes:
    buf = bytearray()
    while len(buf) < size:
        chunk = sock.recv(size - len(buf))
        if not chunk:
            raise ConnectionError("kết nối đóng giữa frame")
        buf.extend(chunk)
    return bytes(buf)


def recv_frame(sock: socket.socket) -> bytes:
    (length,) = struct.unpack(">I", _recv_exact(sock, 4))
    if length > MAX_FRAME_BYTES:
        raise MarshalError(f"frame {length} byte vượt giới hạn {MAX_FRAME_BYTES}")
    return _recv_exact(sock, length)


# ---------------------------------------------------------------------------
# Client Stub
# ---------------------------------------------------------------------------
class ClientStub:
    """Stub phía client: marshalling tham số, gửi đi, unmarshalling kết quả."""

    def __init__(self, host: str = "127.0.0.1", port: int = 8200, timeout: float = 5.0,
                 name: str = "CLIENT-STUB") -> None:
        self.name = name
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(timeout)
        self._ids = itertools.count(1)
        self._lock = threading.Lock()

    def close(self) -> None:
        try:
            self.sock.close()
        except OSError:
            pass

    def __enter__(self) -> "ClientStub":
        return self

    def __exit__(self, *exc_info: Any) -> None:
        self.close()

    def call(self, method: str, *args: Any) -> Any:
        call_id = next(self._ids)
        request = {"type": "CALL", "id": call_id, "method": method, "args": list(args)}
        payload = marshal(request)
        log(f"[{self.name}]",
            f"TX id={call_id} | CALL {method}{format_args(args)} | marshalled {len(payload)} bytes")

        with self._lock:
            send_frame(self.sock, payload)
            raw = recv_frame(self.sock)

        response = unmarshal_all(raw)
        if not isinstance(response, dict):
            raise RemoteError(f"response không phải dict: {response!r}")
        if response.get("id") != call_id:
            # Server có thể trả lỗi khung dữ liệu với id=None trước khi đóng kết nối.
            if response.get("error"):
                raise RemoteError(str(response["error"]))
            raise RemoteError(f"response không khớp id (gửi {call_id}, nhận {response!r})")

        if response.get("ok"):
            result = response.get("result")
            log(f"[{self.name}]",
                f"RX id={call_id} | unmarshalled {len(raw)} bytes | result={result!r}")
            return result

        error = str(response.get("error", "lỗi không rõ"))
        log(f"[{self.name}]",
            f"RX id={call_id} | unmarshalled {len(raw)} bytes | error={error!r}")
        raise RemoteError(error)


# ---------------------------------------------------------------------------
# Server Skeleton
# ---------------------------------------------------------------------------
class ServerSkeleton:
    """Skeleton phía server: unmarshalling yêu cầu, dispatch, marshalling kết quả."""

    def __init__(self, host: str = "127.0.0.1", port: int = 0) -> None:
        self.host = host
        self._handlers: Dict[str, Callable[..., Any]] = {}
        self._stop = threading.Event()
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind((host, port))
        self._sock.listen(8)
        self._sock.settimeout(0.5)
        self.port = self._sock.getsockname()[1]
        self._thread: threading.Thread | None = None

    def register(self, name: str, func: Callable[..., Any]) -> None:
        self._handlers[name] = func

    def serve_in_thread(self) -> "ServerSkeleton":
        self._thread = threading.Thread(target=self.serve_forever, name="rpc-skeleton", daemon=True)
        self._thread.start()
        return self

    def serve_forever(self) -> None:
        log("[SKELETON]", f"lắng nghe tại {self.host}:{self.port}")
        while not self._stop.is_set():
            try:
                conn, addr = self._sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            conn.settimeout(None)
            worker = threading.Thread(target=self._handle_connection, args=(conn, addr),
                                      name=f"rpc-conn-{addr[1]}", daemon=True)
            worker.start()

    def shutdown(self) -> None:
        self._stop.set()
        try:
            self._sock.close()
        except OSError:
            pass

    def _handle_connection(self, conn: socket.socket, addr: Tuple[str, int]) -> None:
        peer = f"{addr[0]}:{addr[1]}"
        log("[SERVER]", f"kết nối mới từ {peer}")
        with conn:
            while True:
                try:
                    raw = recv_frame(conn)
                except MarshalError as exc:
                    # Frame quá lớn hoặc header không hợp lệ: báo lỗi cho client
                    # rồi đóng kết nối, không để thread chết im lặng.
                    log("[SKELETON]", f"frame lỗi: {exc} -> gửi lỗi và đóng kết nối")
                    try:
                        send_frame(conn, marshal({"id": None, "ok": False,
                                                  "error": f"framing_error: {exc}"}))
                    except (OSError, MarshalError):
                        pass
                    break
                except (ConnectionError, OSError):
                    break

                response: Dict[str, Any]
                try:
                    request = unmarshal_all(raw)
                    if not isinstance(request, dict):
                        raise MarshalError("request phải là dict")
                    call_id = request.get("id")
                    method = request.get("method")
                    args = request.get("args")
                    if not isinstance(method, str) or not isinstance(args, list):
                        raise MarshalError("request thiếu method/args hợp lệ")
                    log("[SKELETON]",
                        f"RX id={call_id} | unmarshalled {len(raw)} bytes | "
                        f"method={method} args={args!r}")

                    if method not in self._handlers:
                        response = {"id": call_id, "ok": False,
                                    "error": f"unknown_method: {method}"}
                        log("[SERVER]", f"id={call_id} method '{method}' không tồn tại")
                    else:
                        try:
                            result = self._handlers[method](*args)
                            response = {"id": call_id, "ok": True, "result": result}
                            log("[SERVER]",
                                f"id={call_id} exec {method}{format_args(args)} -> {result!r}")
                        except Exception as exc:  # lỗi nghiệp vụ trả về client
                            response = {"id": call_id, "ok": False,
                                        "error": f"{type(exc).__name__}: {exc}"}
                            log("[SERVER]",
                                f"id={call_id} exec {method} lỗi -> {response['error']}")
                except Exception as exc:
                    call_id = None
                    response = {"id": None, "ok": False, "error": f"bad_request: {exc}"}
                    log("[SKELETON]", f"request lỗi: {exc}")

                payload = marshal(response)
                log("[SKELETON]",
                    f"TX id={response.get('id')} | ok={response['ok']} | marshalled {len(payload)} bytes")
                try:
                    send_frame(conn, payload)
                except (OSError, MarshalError):
                    break
        log("[SERVER]", f"đóng kết nối {peer}")
