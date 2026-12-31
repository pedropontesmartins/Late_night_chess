import ipaddress
import json
import socket
import threading
from typing import Dict, Optional, Tuple


class ChessServer:
    """Local-only TCP relay server pairing one White and one Black client."""

    def __init__(self, host: str = "127.0.0.1", port: int = 5555):
        try:
            address = ipaddress.ip_address(host)
        except ValueError as exc:
            raise ValueError("The chess server must bind to the local IPv4 loopback address 127.0.0.1.") from exc
        if not isinstance(address, ipaddress.IPv4Address) or not address.is_loopback:
            raise ValueError("The chess server must bind to the local IPv4 loopback address 127.0.0.1.")

        self.host = str(address)
        self.port = port
        self._sock: Optional[socket.socket] = None
        self._running = False
        self._clients: Dict[str, socket.socket] = {}
        self._lock = threading.Lock()
        self._match_started = False
        self._has_started = False

    @staticmethod
    def _send_json(conn: socket.socket, payload: dict) -> None:
        raw = (json.dumps(payload) + "\n").encode("utf-8")
        conn.sendall(raw)

    def _broadcast(self, payload: dict, sender_color: Optional[str] = None) -> None:
        with self._lock:
            clients = list(self._clients.items())
        for color, conn in clients:
            if sender_color is not None and color == sender_color:
                continue
            try:
                self._send_json(conn, payload)
            except OSError:
                pass

    def _handle_client(self, conn: socket.socket, color: str, addr: Tuple[str, int]) -> None:
        print(f"[SERVER] {color} connected from {addr}")
        try:
            self._send_json(conn, {"type": "welcome", "color": color})
            with self._lock:
                ready_to_start = len(self._clients) == 2 and not self._match_started
                restart_match = ready_to_start and self._has_started
                if ready_to_start:
                    self._match_started = True
                    self._has_started = True
            if ready_to_start:
                if restart_match:
                    self._broadcast({"type": "reset"})
                self._broadcast({"type": "start"})

            buffer = ""
            while self._running:
                data = conn.recv(4096)
                if not data:
                    break
                buffer += data.decode("utf-8")
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    if not line.strip():
                        continue
                    message = json.loads(line)
                    if message.get("type") in ("move", "reset", "chat"):
                        self._broadcast(message, sender_color=color)
        except (ConnectionResetError, json.JSONDecodeError, OSError) as exc:
            print(f"[SERVER] {color} client ended: {exc}")
        finally:
            print(f"[SERVER] {color} disconnected")
            with self._lock:
                if self._clients.get(color) is conn:
                    del self._clients[color]
                    self._match_started = False
            try:
                conn.close()
            except OSError:
                pass
            self._broadcast({"type": "opponent_disconnected", "color": color})

    def start(self) -> None:
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind((self.host, self.port))
        self._sock.listen(2)
        self._sock.settimeout(1.0)
        self._running = True
        print(f"[SERVER] Listening on {self.host}:{self.port}...")

        try:
            while self._running:
                try:
                    conn, addr = self._sock.accept()
                except socket.timeout:
                    continue
                except OSError:
                    if not self._running:
                        break
                    raise

                with self._lock:
                    if "white" not in self._clients:
                        assigned_color = "white"
                        self._clients["white"] = conn
                    elif "black" not in self._clients:
                        assigned_color = "black"
                        self._clients["black"] = conn
                    else:
                        self._send_json(conn, {"type": "error", "message": "Room is full."})
                        conn.close()
                        continue

                thread = threading.Thread(
                    target=self._handle_client,
                    args=(conn, assigned_color, addr),
                    daemon=True,
                )
                thread.start()
        finally:
            self.stop()

    def stop(self) -> None:
        self._running = False
        with self._lock:
            for conn in self._clients.values():
                try:
                    conn.close()
                except OSError:
                    pass
            self._clients.clear()
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None