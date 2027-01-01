"""Verify the running candidate's management boundary inside its container."""
import http.client
import json
import os
from pathlib import Path
import socket
import stat

assert os.getuid() == os.getgid() == 568
config = json.loads(Path("/data/go2rtc.json").read_text())
api = config["api"]
assert api["listen"] == ""
path = Path(api["unix_listen"])
assert stat.S_ISSOCK(path.stat().st_mode)
assert stat.S_IMODE(path.parent.stat().st_mode) == 0o700
assert path.parent.stat().st_uid == path.stat().st_uid == 568
assert set(config["app"]["modules"]) == {
    "api", "ws", "http", "rtsp", "webrtc", "mp4", "hls", "mjpeg", "mpegts", "srtp",
}
allowed = {
    "/api/streams", "/api/ws", "/api/stream.m3u8", "/api/hls/playlist.m3u8",
    "/api/hls/segment.ts", "/api/hls/init.mp4", "/api/hls/segment.m4s",
}
assert set(api["allow_paths"]) == allowed
with socket.socket() as probe:
    assert probe.connect_ex(("127.0.0.1", 1984)) != 0
for route, status in [("/api/streams", 200), ("/api/config", 404),
                      ("/api/frame.jpeg", 404), ("/api/restart", 404)]:
    with socket.socket(socket.AF_UNIX) as sock:
        sock.connect(str(path))
        conn = http.client.HTTPConnection("localhost", timeout=5)
        conn.sock = sock
        conn.request("GET", route)
        response = conn.getresponse()
        assert response.status == status, (route, response.status)
        response.read()
        conn.close()
print("UID/GID 568, private socket owner/mode, closed TCP management, module and route restrictions verified")
