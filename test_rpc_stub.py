"""test_rpc_stub.py - Kiểm thử marshalling và RPC stub qua socket."""

from __future__ import annotations

import socket
import struct
import threading
import unittest

from rpc_server import build_service
from rpc_stub import (
    ClientStub,
    MAX_FRAME_BYTES,
    MarshalError,
    RemoteError,
    marshal,
    recv_frame,
    send_frame,
    unmarshal,
    unmarshal_all,
)


class TestMarshalling(unittest.TestCase):
    def test_roundtrip_nhieu_kieu(self) -> None:
        value = [None, True, False, 0, -7, 123456789, 3.5, -0.25,
                 "xin chào", "", b"\x00\xff\x10", [1, [2, 3]],
                 {"a": 1, "b": [True, None], "c": {"s": "ok"}}]
        self.assertEqual(unmarshal_all(marshal(value)), value)

    def test_unicode_theo_do_dai_byte(self) -> None:
        text = "Tiếng Việt có dấu"
        encoded = marshal(text)
        self.assertTrue(encoded.startswith(b"s" + str(len(text.encode("utf-8"))).encode() + b":"))
        self.assertEqual(unmarshal_all(encoded), text)

    def test_byte_du_bi_tu_choi(self) -> None:
        with self.assertRaises(MarshalError):
            unmarshal_all(b"i1;i2;")

    def test_du_lieu_cat_bi_tu_choi(self) -> None:
        with self.assertRaises(MarshalError):
            unmarshal_all(b"s10:abc")

    def test_the_kieu_sai_bi_tu_choi(self) -> None:
        with self.assertRaises(MarshalError):
            unmarshal(b"Z", 0)

    def test_kiem_tra_vi_tri_ket_thuc(self) -> None:
        value, end = unmarshal(b"i12;i34;", 0)
        self.assertEqual((value, end), (12, 4))
        value2, end2 = unmarshal(b"i12;i34;", end)
        self.assertEqual((value2, end2), (34, 8))


class TestRpcOverSocket(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = build_service()
        cls.server.serve_in_thread()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()

    def test_goi_ham_co_ban(self) -> None:
        with ClientStub(port=self.server.port) as stub:
            self.assertEqual(stub.call("add", 17, 25), 42)
            self.assertEqual(stub.call("upper", "xin chào"), "XIN CHÀO")
            stats = stub.call("stats", [4, 8, 15, 16, 23, 42])
            self.assertEqual(stats["count"], 6)
            self.assertEqual(stats["sum"], 108)

    def test_loi_nghiep_vu_tra_ve_remote_error(self) -> None:
        with ClientStub(port=self.server.port) as stub:
            with self.assertRaises(RemoteError) as ctx:
                stub.call("divide", 10, 0)
            self.assertIn("chia cho 0", str(ctx.exception))
            # Kết nối vẫn dùng tiếp được sau lỗi.
            self.assertEqual(stub.call("add", 1, 2), 3)

    def test_ham_khong_ton_tai(self) -> None:
        with ClientStub(port=self.server.port) as stub:
            with self.assertRaises(RemoteError) as ctx:
                stub.call("khong_co", 1)
            self.assertIn("unknown_method", str(ctx.exception))

    def test_frame_qua_lon_server_bao_loi_va_van_song(self) -> None:
        """Frame > 1 MiB: skeleton gửi lỗi rồi đóng kết nối; server vẫn phục vụ tiếp."""
        with socket.create_connection(("127.0.0.1", self.server.port), timeout=3.0) as raw_sock:
            raw_sock.sendall(struct.pack(">I", MAX_FRAME_BYTES + 1))
            raw = recv_frame(raw_sock)
            response = unmarshal_all(raw)
            self.assertFalse(response["ok"])
            self.assertIn("framing_error", response["error"])
        # Server vẫn nhận kết nối mới và gọi RPC bình thường.
        with ClientStub(port=self.server.port) as stub:
            self.assertEqual(stub.call("add", 2, 3), 5)

    def test_send_frame_qua_lon_bi_chan_o_client(self) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            with self.assertRaises(MarshalError):
                send_frame(sock, b"x" * (MAX_FRAME_BYTES + 1))
        finally:
            sock.close()

    def test_nhieu_client_dong_thoi(self) -> None:
        results = []
        errors = []

        def worker(base: int) -> None:
            try:
                with ClientStub(port=self.server.port) as stub:
                    results.append(stub.call("add", base, 100))
            except Exception as exc:  # pragma: no cover
                errors.append(exc)

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])
        self.assertEqual(sorted(results), [100, 101, 102, 103, 104])


if __name__ == "__main__":
    unittest.main(verbosity=2)
