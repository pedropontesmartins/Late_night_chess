import json
import queue
import socket
import threading
from typing import List, Optional


class NetworkClient:
    """Non-blocking socket client for connecting to ChessServer."""

    def __init__(self, host: str = "127.0.0.1", port: int = 5555):
        self.host = host
        self.port = port
        self._sock: Optional[socket.socket] = None
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self.incoming: "queue.Queue[dict]" = queue.Queue()
        self.assigned_color: Optional[str] = None

    @property
    def connected(self) -> bool:
        return self._running and self._sock is not None

    def connect(self, timeout: float = 5.0) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        sock.connect((self.host, self.port))
        sock.settimeout(0.5)
        self._sock = sock
        self._running = True
        self._thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._thread.start()

    def _listen_loop(self) -> None:
        assert self._sock is not None
        buffer = ""
        try:
            while self._running:
                try:
                    data = self._sock.recv(4096)
                except socket.timeout:
                    continue
                if not data:
                    self.incoming.put({"type": "disconnected"})
                    break
                buffer += data.decode("utf-8")
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    if not line.strip():
                        continue
                    message = json.loads(line)
                    if message.get("type") == "welcome":
                        self.assigned_color = message.get("color")
                    self.incoming.put(message)
        except (OSError, json.JSONDecodeError):
            self.incoming.put({"type": "disconnected"})
        finally:
            self._running = False

    def send(self, payload: dict) -> bool:
        if not self._sock or not self._running:
            return False
        try:
            raw = (json.dumps(payload) + "\n").encode("utf-8")
            self._sock.sendall(raw)
            return True
        except OSError:
            return False

    def send_move(self, uci_move: str) -> bool:
        return self.send({"type": "move", "uci": uci_move})

    def send_reset(self) -> bool:
        return self.send({"type": "reset"})

    def poll_messages(self) -> List[dict]:
        messages = []
        while not self.incoming.empty():
            messages.append(self.incoming.get_nowait())
        return messages

    def close(self) -> None:
        self._running = False
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None