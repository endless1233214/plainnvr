"""Disposable RTSP interruption rehearsal using published native media binaries.

Requires local Docker, WSL ffmpeg/libx264 and no production endpoints. The
    containers use a dedicated Docker network; only loopback fixture ports are bound.
"""
import http.cookiejar
import json
import subprocess
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit
import uuid
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
NVR_IMAGE = "ghcr.io/endless1233214/plainnvr:0.1.10@sha256:a459ac14e49d5e9c97108611bda6b34af29f62bc646ddbc6e46f4ea37d2f72ac"
RTSP_IMAGE = "bluenviron/mediamtx@sha256:6f34ff2cb70de9822abf090b51e9a99cebf90f763b764e2364931df9cc27219a"
PREFIX = "pnr-recovery-" + uuid.uuid4().hex[:8]
NETWORK, RELAY, NVR = (PREFIX + suffix for suffix in ("-network", "-relay", "-nvr"))
DATA, RECORDINGS = PREFIX + "-data", PREFIX + "-recordings"
PASSWORD = "synthetic-fixture-password-2026"


def docker(*args, check=True):
    return subprocess.run(["docker", *args], check=check, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.strip()


def wait_for(condition, label, seconds=75):
    end = time.monotonic() + seconds
    last = None
    while time.monotonic() < end:
        try:
            value = condition()
            if value:
                return value
        except Exception as error:
            last = error
        time.sleep(2)
    raise RuntimeError(f"Timed out waiting for {label}: {last}")


def start_producer(url):
    return subprocess.Popen([
        "ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error", "-re",
        "-f", "lavfi", "-i", "testsrc=size=320x180:rate=10", "-an",
        "-c:v", "libx264", "-preset", "ultrafast", "-tune", "zerolatency",
        "-pix_fmt", "yuv420p", "-g", "10", "-f", "rtsp",
        "-rtsp_transport", "tcp", url,
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def stop_producer(process):
    if process and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=8)


def main():
    producer = None
    created = []
    try:
        docker("network", "create", NETWORK)
        created.append(("network", NETWORK))
        for volume in (DATA, RECORDINGS):
            docker("volume", "create", volume)
            created.append(("volume", volume))
        docker("run", "-d", "--name", RELAY, "--network", NETWORK,
               "-p", "127.0.0.1::8554", RTSP_IMAGE)
        created.append(("container", RELAY))
        relay_port = docker("port", RELAY, "8554/tcp").rsplit(":", 1)[1]
        docker("run", "-d", "--name", NVR, "--network", NETWORK,
               "-p", "127.0.0.1::8787", "-e", "NVR_AUTH_USERNAME=fixture-admin",
               "-e", "NVR_AUTH_PASSWORD=" + PASSWORD,
               "--mount", f"type=bind,src={ROOT / 'app'},dst=/app/app,readonly",
               "--mount", f"type=bind,src={ROOT / 'static'},dst=/app/static,readonly",
               "--mount", f"type=volume,src={DATA},dst=/data",
               "--mount", f"type=volume,src={RECORDINGS},dst=/recordings",
               NVR_IMAGE)
        created.append(("container", NVR))
        nvr_port = docker("port", NVR, "8787/tcp").rsplit(":", 1)[1]
        base = f"http://127.0.0.1:{nvr_port}"
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

        def get(path):
            with opener.open(base + path, timeout=5) as response:
                return response.read()

        def post(path, value):
            request = urllib.request.Request(base + path,
                data=json.dumps(value).encode(), headers={"Content-Type": "application/json"})
            with opener.open(request, timeout=5) as response:
                return json.load(response)

        wait_for(lambda: json.loads(get("/api/health"))["ok"], "NVR health")
        post("/api/auth/login", {"username": "fixture-admin", "password": PASSWORD})
        camera = post("/api/cameras", {"name": "synthetic fixture",
            "rtsp_url": f"rtsp://{RELAY}:8554/fixture", "segment_seconds": 10,
            "record_audio": False})
        camera_id = camera["id"]
        producer = start_producer(f"rtsp://127.0.0.1:{relay_port}/fixture")
        wait_for(lambda: producer.poll() is None, "synthetic RTSP publisher", 10)

        def playlist_ready():
            body = get(f"/live/{camera_id}/stream.m3u8").decode()
            return body if "#EXTM3U" in body else None

        def segment_ready():
            playlist = playlist_ready()
            for _ in range(2):
                media = [line.strip() for line in playlist.splitlines()
                         if line.strip() and not line.startswith("#")]
                if not media:
                    return None
                path = urlsplit(media[0]).path
                if not path.startswith(f"/live/{camera_id}/"):
                    raise RuntimeError("Fixture playlist escaped its camera route")
                if path.endswith(".m3u8"):
                    playlist = get(media[0]).decode()
                    continue
                payload = get(media[0])
                return len(payload) if payload else None
            return None

        first_playlist = wait_for(playlist_ready, "initial HLS playlist", 75)
        first_segment_bytes = wait_for(segment_ready, "initial HLS media segment", 75)
        def complete_segments():
            return json.loads(get(f"/api/segments?camera_id={camera_id}"))["segments"]
        initial = wait_for(complete_segments, "first finalized recording", 75)
        stop_producer(producer)
        producer = None
        time.sleep(12)
        producer = start_producer(f"rtsp://127.0.0.1:{relay_port}/fixture")
        wait_for(lambda: producer.poll() is None, "reconnected publisher", 10)
        recovered_playlist = wait_for(playlist_ready, "recovered HLS playlist", 90)
        recovered_segment_bytes = wait_for(segment_ready, "recovered HLS media segment", 90)
        def new_segment_count():
            count = len(complete_segments())
            return count if count > len(initial) else None
        recovered = wait_for(new_segment_count, "new finalized recording after interruption", 90)
        print(json.dumps({"result": "PASS", "first_playlist": first_playlist.startswith("#EXTM3U"),
                          "recovered_playlist": recovered_playlist.startswith("#EXTM3U"),
                          "hls_segment_bytes_before": first_segment_bytes,
                          "hls_segment_bytes_after": recovered_segment_bytes,
                          "recordings_before": len(initial), "recordings_after": recovered}))
    finally:
        stop_producer(producer)
        for kind, name in reversed(created):
            if kind == "container":
                docker("rm", "-f", name, check=False)
            elif kind == "volume":
                docker("volume", "rm", name, check=False)
            else:
                docker("network", "rm", name, check=False)


if __name__ == "__main__":
    main()
