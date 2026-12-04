#!/usr/bin/env python3
"""Transparent PostgreSQL v3 wire-protocol RTT delay and round-trip counter proxy.

Used for Issue #274 remote-latency measurements (+0 / +2 / +10 ms RTT) and
exact wire-level accounting of:
  - conns:     TCP connections opened
  - hs_rt:     Handshake round trips (SSLRequest + Startup + SCRAM/Password)
  - query_rt:  Query round trips (SimpleQuery 'Q' + Extended Query Sync 'S')
  - parses:    Parse frames ('P')
  - stmts:     Executed statements ('Q' + Execute 'E')
  - tx_bytes:  Client -> Server bytes
  - rx_bytes:  Server -> Client bytes

Control protocol (newline-delimited JSON on a local Unix socket or TCP port):
  - {"cmd": "stats"}  -> returns current counters JSON
  - {"cmd": "reset"}  -> resets counters to zero and returns previous counters JSON
  - {"cmd": "set_rtt", "rtt_ms": 2.0} -> updates injected RTT (ms) live
"""

from __future__ import annotations

import argparse
import json
import queue
import socket
import struct
import threading
import time
from dataclasses import asdict, dataclass
from typing import Optional


@dataclass
class WireCounters:
    conns: int = 0
    hs_rt: int = 0
    query_rt: int = 0
    parses: int = 0
    stmts: int = 0
    tx_bytes: int = 0
    rx_bytes: int = 0

    def to_dict(self) -> dict[str, int]:
        d = asdict(self)
        d["total_rt"] = self.hs_rt + self.query_rt
        return d


class PgRttProxy:
    """Thread-per-connection PG v3 proxy with exact per-RT latency injection."""

    def __init__(
        self,
        listen_host: str,
        listen_port: int,
        target_host: str,
        target_port: int,
        rtt_ms: float = 0.0,
        control_port: Optional[int] = None,
    ) -> None:
        self.listen_host = listen_host
        self.listen_port = listen_port
        self.target_host = target_host
        self.target_port = target_port
        self._rtt_ms = float(rtt_ms)
        self.control_port = control_port

        self._lock = threading.Lock()
        self._counters = WireCounters()
        self._stop = threading.Event()
        self._server_sock: Optional[socket.socket] = None
        self._ctrl_sock: Optional[socket.socket] = None

    @property
    def rtt_ms(self) -> float:
        with self._lock:
            return self._rtt_ms

    def set_rtt_ms(self, rtt_ms: float) -> None:
        with self._lock:
            self._rtt_ms = max(0.0, float(rtt_ms))

    def snapshot(self, reset: bool = False) -> dict[str, int]:
        with self._lock:
            out = self._counters.to_dict()
            if reset:
                self._counters = WireCounters()
            return out

    def _add(
        self,
        *,
        conns: int = 0,
        hs_rt: int = 0,
        query_rt: int = 0,
        parses: int = 0,
        stmts: int = 0,
        tx_bytes: int = 0,
        rx_bytes: int = 0,
    ) -> None:
        with self._lock:
            self._counters.conns += conns
            self._counters.hs_rt += hs_rt
            self._counters.query_rt += query_rt
            self._counters.parses += parses
            self._counters.stmts += stmts
            self._counters.tx_bytes += tx_bytes
            self._counters.rx_bytes += rx_bytes

    def _inject_rtt(self, rts: int) -> None:
        if rts <= 0:
            return
        ms = self.rtt_ms
        if ms > 0.0:
            time.sleep((ms / 1000.0) * rts)

    def _recv_exact(self, sock: socket.socket, n: int) -> Optional[bytes]:
        buf = bytearray()
        while len(buf) < n:
            try:
                chunk = sock.recv(n - len(buf))
            except OSError:
                return None
            if not chunk:
                return None
            buf.extend(chunk)
        return bytes(buf)

    def _pipe_sender(
        self,
        q: "queue.Queue[Optional[tuple[float, bytes]]]",
        dst: socket.socket,
    ) -> None:
        """Deliver queued bytes once their one-way propagation delay expires.

        Modelling each direction as a constant-latency pipe (delay = rtt/2)
        ensures serial request/response cycles incur full RTT while pipelined
        multi-statement flights (e.g. batched Parse/Sync) travel together in
        one flight, matching real TCP network physics.
        """
        try:
            while True:
                item = q.get()
                if item is None:
                    break
                deliver_at, data = item
                now = time.monotonic()
                if deliver_at > now:
                    time.sleep(deliver_at - now)
                dst.sendall(data)
        except OSError:
            pass
        finally:
            try:
                dst.shutdown(socket.SHUT_WR)
            except OSError:
                pass

    def _relay_s2c(self, src: socket.socket, dst: socket.socket) -> None:
        q: "queue.Queue[Optional[tuple[float, bytes]]]" = queue.Queue()
        sender = threading.Thread(target=self._pipe_sender, args=(q, dst), daemon=True)
        sender.start()
        try:
            while not self._stop.is_set():
                data = src.recv(65536)
                if not data:
                    break
                self._add(rx_bytes=len(data))
                half = (self.rtt_ms / 2000.0) if self.rtt_ms > 0.0 else 0.0
                q.put((time.monotonic() + half, data))
        except OSError:
            pass
        finally:
            q.put(None)
            sender.join(timeout=2.0)

    def _handle_client(self, client: socket.socket) -> None:
        try:
            client.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            upstream = socket.create_connection((self.target_host, self.target_port), timeout=10.0)
            upstream.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            upstream.settimeout(None)
        except OSError:
            client.close()
            return

        self._add(conns=1)
        s2c = threading.Thread(target=self._relay_s2c, args=(upstream, client), daemon=True)
        s2c.start()
        c2s_q: "queue.Queue[Optional[tuple[float, bytes]]]" = queue.Queue()
        c2s_sender = threading.Thread(target=self._pipe_sender, args=(c2s_q, upstream), daemon=True)
        c2s_sender.start()

        def send_upstream(frame: bytes) -> None:
            half = (self.rtt_ms / 2000.0) if self.rtt_ms > 0.0 else 0.0
            c2s_q.put((time.monotonic() + half, frame))

        try:
            # Phase 1: Startup / SSLRequest (untagged 4-byte length + 4-byte code)
            startup_done = False
            while not startup_done and not self._stop.is_set():
                hdr = self._recv_exact(client, 8)
                if hdr is None:
                    return
                length, code = struct.unpack("!II", hdr)
                if length < 8 or length > 10_000_000:
                    return
                rest = self._recv_exact(client, length - 8) if length > 8 else b""
                if rest is None:
                    return
                frame = hdr + rest
                self._add(tx_bytes=len(frame), hs_rt=1)
                send_upstream(frame)
                if code == 80877103:  # SSLRequest (PG responds 'N' or 'S')
                    continue
                elif code == 80877102:  # CancelRequest (closes connection)
                    return
                else:
                    # StartupMessage (protocol 3.0 = 196608)
                    startup_done = True

            # Phase 2: Standard tagged PG v3 frontend messages: [1-byte tag][4-byte len][payload]
            while not self._stop.is_set():
                hdr = self._recv_exact(client, 5)
                if hdr is None:
                    break
                tag = chr(hdr[0])
                (length,) = struct.unpack("!I", hdr[1:5])
                if length < 4 or length > 256 * 1024 * 1024:
                    break
                rest = self._recv_exact(client, length - 4) if length > 4 else b""
                if rest is None:
                    break
                frame = hdr + rest

                hs = 1 if tag == "p" else 0
                qrt = 1 if tag in ("Q", "S") else 0
                parses = 1 if tag == "P" else 0
                stmts = 1 if tag in ("Q", "E") else 0

                self._add(
                    tx_bytes=len(frame),
                    hs_rt=hs,
                    query_rt=qrt,
                    parses=parses,
                    stmts=stmts,
                )
                send_upstream(frame)
                if tag == "X":  # Terminate
                    break
        except OSError:
            pass
        finally:
            c2s_q.put(None)
            c2s_sender.join(timeout=2.0)
            s2c.join(timeout=2.0)
            try:
                upstream.close()
            except OSError:
                pass
            try:
                client.close()
            except OSError:
                pass

    def _serve_control(self) -> None:
        assert self._ctrl_sock is not None
        while not self._stop.is_set():
            try:
                conn, _ = self._ctrl_sock.accept()
            except OSError:
                break
            try:
                data = conn.recv(4096).decode("utf-8").strip()
                req = json.loads(data) if data else {"cmd": "stats"}
                cmd = req.get("cmd", "stats")
                if cmd == "reset":
                    resp = self.snapshot(reset=True)
                elif cmd == "set_rtt":
                    self.set_rtt_ms(float(req.get("rtt_ms", 0.0)))
                    resp = {"ok": True, "rtt_ms": self.rtt_ms}
                else:
                    resp = self.snapshot(reset=False)
                conn.sendall((json.dumps(resp) + "\n").encode("utf-8"))
            except Exception as exc:
                try:
                    conn.sendall((json.dumps({"error": str(exc)}) + "\n").encode("utf-8"))
                except OSError:
                    pass
            finally:
                conn.close()

    def start(self) -> None:
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((self.listen_host, self.listen_port))
        self.listen_port = srv.getsockname()[1]
        srv.listen(128)
        self._server_sock = srv

        if self.control_port is not None:
            ctrl = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            ctrl.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            ctrl.bind((self.listen_host, self.control_port))
            self.control_port = ctrl.getsockname()[1]
            ctrl.listen(16)
            self._ctrl_sock = ctrl
            threading.Thread(target=self._serve_control, daemon=True).start()

        threading.Thread(target=self._accept_loop, daemon=True).start()

    def _accept_loop(self) -> None:
        assert self._server_sock is not None
        while not self._stop.is_set():
            try:
                client, _ = self._server_sock.accept()
            except OSError:
                break
            threading.Thread(target=self._handle_client, args=(client,), daemon=True).start()

    def stop(self) -> None:
        self._stop.set()
        for s in (self._server_sock, self._ctrl_sock):
            if s is not None:
                try:
                    s.close()
                except OSError:
                    pass


def main() -> int:
    ap = argparse.ArgumentParser(description="PostgreSQL v3 RTT & wire-counter proxy")
    ap.add_argument("--listen-host", default="127.0.0.1")
    ap.add_argument("--listen-port", type=int, default=54330)
    ap.add_argument("--target-host", default="127.0.0.1")
    ap.add_argument("--target-port", type=int, default=54329)
    ap.add_argument("--rtt-ms", type=float, default=0.0)
    ap.add_argument("--control-port", type=int, default=54331)
    args = ap.parse_args()

    proxy = PgRttProxy(
        listen_host=args.listen_host,
        listen_port=args.listen_port,
        target_host=args.target_host,
        target_port=args.target_port,
        rtt_ms=args.rtt_ms,
        control_port=args.control_port,
    )
    proxy.start()
    print(
        f"[pg_rtt_proxy] listening {args.listen_host}:{args.listen_port} -> "
        f"{args.target_host}:{args.target_port} (rtt={args.rtt_ms}ms, ctrl={args.control_port})",
        flush=True,
    )
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        proxy.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
