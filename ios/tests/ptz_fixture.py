"""Disposable loopback API for the real Swift client/ViewModel; no camera I/O."""
import argparse
import json
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

lock = threading.Lock()
state = {"events": [], "config": {}, "leases": 0, "active": 0}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def reply(self, value, status=200):
        body = json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/fixture/state":
            with lock:
                snapshot = {"events": list(state["events"]), "active": state["active"]}
            self.reply(snapshot)
        elif self.path == "/api/health":
            self.reply({"ok": True})
        elif self.path == "/api/auth/state":
            self.reply({"authenticated": True, "setup_required": False, "username": "synthetic"})
        elif self.path == "/api/status":
            cameras = [{"id": name, "name": "Synthetic " + name, "enabled": True,
                        "segment_seconds": 300, "retention_days": 1, "ptz_enabled": True,
                        "ptz_type": "onvif", "ptz_speed": 0.1, "ptz_features": ["pt"]}
                       for name in ("one", "two")]
            self.reply({"cameras": cameras, "recorders": {}, "disk": {"total": 100, "used": 0, "free": 100},
                        "events": [], "stream_token": "synthetic-only", "username": "synthetic"})
        else:
            self.reply({"error": "Unknown fixture endpoint"}, 404)

    def do_POST(self):
        payload = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))))
        if self.path == "/fixture/reset":
            with lock:
                if state["active"]:
                    self.reply({"error": "Fixture requests still active"}, 409)
                    return
                state.update(events=[], config=payload, leases=0)
            self.reply({"ok": True})
            return
        parts = self.path.split("/")
        if len(parts) != 5 or parts[1:3] != ["api", "cameras"] or parts[4] != "ptz" or parts[3] not in ("one", "two"):
            self.reply({"error": "Only synthetic camera PTZ is supported"}, 404)
            return
        action = payload.get("action")
        event = {"camera": parts[3], "action": action, "phase": "request",
                 "lease": payload.get("lease"), "sequence": payload.get("sequence"),
                 "duration": payload.get("duration_ms")}
        with lock:
            state["active"] += 1
            state["events"].append(event)
            config = dict(state["config"])
            if action == "lease":
                state["leases"] += 1
                token = "synthetic-lease-" + str(state["leases"])
            fail_stop = action == "stop" and state["config"].get("fail_stops", 0) > 0
            if fail_stop:
                state["config"]["fail_stops"] -= 1
        try:
            delay = config.get("lease_delay_ms" if action == "lease" else
                               "stop_delay_ms" if action == "stop" else "move_delay_ms", 0)
            time.sleep(min(max(delay, 0), 1000) / 1000)
            if action not in ("lease", "stop") and config.get("drop_movement_response"):
                # The request was fully received. Simulate uncertain response delivery.
                self.connection.shutdown(socket.SHUT_RDWR)
                self.connection.close()
                return
            self.reply({"error": "Synthetic Stop failure"} if fail_stop else
                       {"lease": token} if action == "lease" else {"ok": True}, 503 if fail_stop else 200)
            with lock:
                state["events"].append({**event, "phase": "response"})
        finally:
            with lock:
                state["active"] -= 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--address-file", type=Path, required=True)
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    args.address_file.write_text(f"http://127.0.0.1:{server.server_port}\n")
    server.serve_forever()
