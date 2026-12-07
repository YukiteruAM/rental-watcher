import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class HealthState:
    def __init__(self, max_age: float):
        self.max_age = max_age
        self.started = time.time()
        self.last_cycle: float | None = None
        self.errors: dict[str, int] = {}
        self.lock = threading.Lock()

    def cycle_done(self) -> None:
        with self.lock:
            self.last_cycle = time.time()

    def source_error(self, name: str) -> None:
        with self.lock:
            self.errors[name] = self.errors.get(name, 0) + 1

    def source_ok(self, name: str) -> None:
        with self.lock:
            self.errors[name] = 0

    def snapshot(self) -> tuple[bool, dict]:
        with self.lock:
            ref = self.last_cycle or self.started
            ok = (time.time() - ref) < self.max_age
            return ok, {"ok": ok, "last_cycle": self.last_cycle, "source_errors": dict(self.errors)}


def serve(state: HealthState, port: int) -> ThreadingHTTPServer:
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            ok, body = state.snapshot()
            data = json.dumps(body).encode()
            self.send_response(200 if ok else 503)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("0.0.0.0", port), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv
