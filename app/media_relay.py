import http.client
import json
import os
import re
import shutil
import socket
import subprocess
import tempfile
import threading
import time
from collections import deque
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from urllib import error as urllib_error
from urllib.parse import urlencode


LOG_LEVELS = ("trace", "debug", "info", "warn", "error", "fatal")
INCIDENT_LIMIT_BYTES = 256 * 1024
INCIDENT_LINE_LIMIT = 400
PRIVATE_URL = re.compile(r"\b(?:rtsp|rtsps|http|https)://[^\s\"'<>]+", re.IGNORECASE)
PRIVATE_HEADER = re.compile(r"\b(?:authorization|cookie|set-cookie)\s*[:=]\s*[^\r\n]+", re.IGNORECASE)
PRIVATE_VALUE = re.compile(
    r"\b(password|passwd|token|secret|api[_-]?key)\s*[:=]\s*[^\s,;]+",
    re.IGNORECASE,
)


def redact_relay_line(line):
    line = PRIVATE_URL.sub("<redacted-url>", line)
    line = PRIVATE_HEADER.sub("<redacted-header>", line)
    line = PRIVATE_VALUE.sub(lambda match: f"{match.group(1)}=<redacted>", line)
    return "".join(char if char.isprintable() else " " for char in line)[:INCIDENT_LINE_LIMIT]


def safe_codec_name(value):
    name = str(value or "").lower()
    return name if re.fullmatch(r"[a-z0-9+._-]{1,32}", name) else "unknown"


def normalize_log_level(value, default="info"):
    level = str(value or "").strip().lower()
    return level if level in LOG_LEVELS else default


class Go2RTCManager:
    def __init__(
        self,
        *,
        data_dir,
        binary,
        rtsp_host,
        rtsp_port,
        webrtc_port,
        start_timeout_seconds,
        media_stale_seconds,
        stream_url_prefixes,
        log_level_provider=lambda: "info",
    ):
        self.data_dir = Path(data_dir)
        self.binary = binary
        self.runtime_dir = None
        self.rtsp_host = rtsp_host
        self.rtsp_port = int(rtsp_port)
        self.webrtc_port = int(webrtc_port)
        self.start_timeout_seconds = float(start_timeout_seconds)
        self.media_stale_seconds = float(media_stale_seconds)
        self.stream_url_prefixes = tuple(stream_url_prefixes)
        self.log_level_provider = log_level_provider

        self.lock = threading.RLock()
        self.process = None
        self.log_thread = None
        self.log_lines = deque(maxlen=200)
        self.config_path = self.data_dir / "go2rtc.json"
        self.incident_path = self.data_dir / "go2rtc-incidents.jsonl"
        self.started_at = None
        self.launch_count = 0
        self.restart_count = 0
        self.last_exit = None
        self._planned_stop_pids = set()
        self.camera_restarts = {}
        self.codec_snapshot = {}
        self.stream_keys = {}
        self.generations = {}
        self.media_states = {}
        self.last_error = None

    def stream_name(self, camera):
        return f"plainnvr_{camera['id']}"

    def source_key(self, camera):
        return str(camera.get("rtsp_url") or "").strip()

    def binary_path(self):
        return shutil.which(self.binary)

    def running(self):
        with self.lock:
            return bool(self.process and self.process.poll() is None)

    def can_restream(self, camera):
        stream_url = self.source_key(camera)
        audio_url = str(camera.get("audio_url") or "").strip()
        separate_audio = bool(
            camera.get("record_audio", True)
            and audio_url
            and audio_url != stream_url
        )
        return (
            self.running()
            and stream_url.startswith(self.stream_url_prefixes)
            and not separate_audio
        )

    def _config(self, socket_path, log_level="info"):
        networks = [
            item.strip()
            for item in os.environ.get(
                "NVR_GO2RTC_WEBRTC_NETWORKS", "udp4,tcp4"
            ).split(",")
            if item.strip()
        ]
        if not networks or set(networks) - {"udp4", "tcp4", "udp6", "tcp6"}:
            raise ValueError(
                "NVR_GO2RTC_WEBRTC_NETWORKS must contain udp4, tcp4, udp6, or tcp6."
            )
        candidates = [
            item.strip()
            for item in os.environ.get(
                "NVR_GO2RTC_WEBRTC_CANDIDATES", ""
            ).split(",")
            if item.strip()
        ]
        config = {
            "app": {"modules": ["api", "ws", "http", "rtsp", "webrtc", "mp4",
                                "hls", "mjpeg", "mpegts", "srtp"]},
            "log": {"level": normalize_log_level(log_level)},
            "api": {
                "listen": "",
                "unix_listen": str(socket_path),
                "allow_paths": ["/api/streams", "/api/ws", "/api/stream.m3u8",
                                "/api/hls/playlist.m3u8", "/api/hls/segment.ts",
                                "/api/hls/init.mp4", "/api/hls/segment.m4s"],
                "origin": "*",
            },
            "rtsp": {"listen": f"{self.rtsp_host}:{self.rtsp_port}"},
            "webrtc": {
                "listen": f":{self.webrtc_port}",
                "filters": {"networks": networks},
            },
            "streams": {},
        }
        if candidates:
            config["webrtc"]["candidates"] = candidates
        return config

    def start(self, cameras):
        binary = self.binary_path()
        if not binary:
            self.last_error = (
                f"{self.binary} is not installed; live restreaming is unavailable."
            )
            print(self.last_error)
            return False

        self.data_dir.mkdir(parents=True, exist_ok=True)
        with self.lock:
            if self.process and self.process.poll() is None:
                return True
            if self.runtime_dir is None:
                self.runtime_dir = tempfile.TemporaryDirectory(prefix="plainnvr-relay-")
            socket_path = Path(self.runtime_dir.name) / "api.sock"
            self.config_path.write_text(
                json.dumps(self._config(socket_path, self.log_level_provider()), indent=2)
                + "\n", encoding="utf-8"
            )
            self.process = subprocess.Popen(
                [binary, "-config", str(self.config_path)],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            if self.launch_count:
                self.restart_count += 1
            self.launch_count += 1
            self.started_at = datetime.now(timezone.utc).isoformat()
            self._record_incident("started", pid=self.process.pid,
                                  restart_count=self.restart_count)
            self.log_thread = threading.Thread(
                target=self._capture_logs,
                args=(self.process,),
                daemon=True,
            )
            self.log_thread.start()

        deadline = time.time() + self.start_timeout_seconds
        while time.time() < deadline:
            if not self.running():
                break
            try:
                self._request("/api/streams", timeout=1)
                self.last_error = None
                self.reconcile(cameras)
                print("go2rtc is ready; low-latency restreaming enabled.")
                return True
            except (OSError, urllib_error.URLError, urllib_error.HTTPError):
                time.sleep(0.2)

        self.last_error = (
            f"go2rtc did not become ready. {self.log_tail(8)}".strip()
        )
        print(self.last_error)
        self.shutdown()
        return False

    def _capture_logs(self, process):
        stream = process.stdout
        if stream is None:
            return
        recent = deque(maxlen=32)
        first_fault = None
        try:
            for line in stream:
                clean = redact_relay_line(line.rstrip())
                recent.append(clean)
                if first_fault is None and re.search(r"\b(?:panic:|fatal error:|runtime error:)", clean):
                    first_fault = clean
                with self.lock:
                    self.log_lines.append(line.rstrip())
        finally:
            try:
                stream.close()
            except OSError:
                pass
            return_code = process.wait()
            with self.lock:
                expected = process.pid in self._planned_stop_pids
                self._planned_stop_pids.discard(process.pid)
                self.last_exit = {"pid": process.pid, "return_code": return_code,
                                  "expected": expected, "at": datetime.now(timezone.utc).isoformat()}
                self._record_incident("exited", **self.last_exit, fault=first_fault,
                                      tail=list(recent)[-16:], codecs=self.codec_snapshot)

    def _record_incident(self, event, **fields):
        """Keep a small, private, credential-redacted timeline across app restarts."""
        record = {"at": datetime.now(timezone.utc).isoformat(), "event": event, **fields}
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            with self.lock:
                if self.incident_path.exists() and self.incident_path.stat().st_size > INCIDENT_LIMIT_BYTES:
                    self.incident_path.replace(self.incident_path.with_suffix(".previous.jsonl"))
                descriptor = os.open(self.incident_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
                with os.fdopen(descriptor, "a", encoding="utf-8") as output:
                    output.write(json.dumps(record, separators=(",", ":")) + "\n")
        except OSError:
            # Diagnostics must never disable live media or its watchdog.
            pass

    def connect_api(self, timeout):
        runtime_dir = self.runtime_dir
        if runtime_dir is None:
            raise OSError("Relay management is unavailable")
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            sock.settimeout(timeout)
            sock.connect(str(Path(runtime_dir.name) / "api.sock"))
        except OSError:
            sock.close()
            raise
        return sock

    @contextmanager
    def open_api(self, path, method="GET", headers=None, timeout=3):
        connection = http.client.HTTPConnection("localhost", timeout=timeout)
        try:
            connection.sock = self.connect_api(timeout)
            connection.request(method, path, headers=headers or {})
            with connection.getresponse() as response:
                yield response
        except http.client.HTTPException as exc:
            raise OSError("Relay management HTTP failure") from exc
        finally:
            connection.close()

    def _request(self, path, method="GET", timeout=3):
        with self.open_api(path, method=method, timeout=timeout) as response:
            if not 200 <= response.status < 300:
                raise OSError(f"Relay management returned HTTP {response.status}")
            return response.read(1024 * 1024)

    def configure_camera(self, camera):
        if not self.running():
            return False
        source = self.source_key(camera)
        if not source.startswith(self.stream_url_prefixes):
            return False

        audio_url = str(camera.get("audio_url") or "").strip()
        if camera.get("record_audio", True) and audio_url and audio_url != source:
            return False

        name = self.stream_name(camera)
        source_key = self.source_key(camera)
        with self.lock:
            if self.stream_keys.get(camera["id"]) == source_key:
                return True

        query = urlencode({"name": name, "src": source})
        try:
            self._request(f"/api/streams?{query}", method="PATCH")
        except (OSError, urllib_error.URLError, urllib_error.HTTPError) as exc:
            self.last_error = f"Could not configure {camera.get('name')}: {exc}"
            return False

        with self.lock:
            self.stream_keys[camera["id"]] = source_key
            self.generations[camera["id"]] = (
                self.generations.get(camera["id"], 0) + 1
            )
            self.media_states.pop(camera["id"], None)
        return True

    def delete_camera(self, camera_id):
        with self.lock:
            self.stream_keys.pop(camera_id, None)
            self.generations.pop(camera_id, None)
            self.media_states.pop(camera_id, None)

        if not self.running():
            return

        name = f"plainnvr_{camera_id}"
        try:
            self._request(
                f"/api/streams?{urlencode({'src': name})}",
                method="DELETE",
            )
        except (OSError, urllib_error.URLError, urllib_error.HTTPError):
            pass

    def restart_camera(self, camera):
        if not self.can_restream(camera):
            return False

        camera_id = camera["id"]
        name = self.stream_name(camera)
        with self.lock:
            previous_generation = self.generations.get(camera_id, 0)
            self.stream_keys.pop(camera_id, None)
            self.generations[camera_id] = previous_generation

        try:
            self._request(
                f"/api/streams?{urlencode({'src': name})}",
                method="DELETE",
            )
        except (OSError, urllib_error.URLError, urllib_error.HTTPError):
            pass
        restarted = self.configure_camera(camera)
        if restarted:
            with self.lock:
                self.camera_restarts[camera_id] = self.camera_restarts.get(camera_id, 0) + 1
                self._record_incident("camera-restarted", camera_id=camera_id,
                                      reason="stalled", pid=self.process.pid if self.running() else None)
        return restarted

    def reconcile(self, cameras):
        if not self.running():
            with self.lock:
                if self.process is not None:
                    self._record_incident("watchdog-restart", previous_pid=self.process.pid,
                                          previous_return_code=self.process.poll())
                self.stream_keys.clear()
                self.media_states.clear()
            self.start(cameras)
            return

        active_ids = set()
        for camera in cameras:
            if not camera.get("enabled") or not self.can_restream(camera):
                continue
            active_ids.add(camera["id"])
            self.configure_camera(camera)

        with self.lock:
            stale_ids = set(self.stream_keys) - active_ids
        for camera_id in stale_ids:
            self.delete_camera(camera_id)

        self.sample_media(cameras)
        for camera in cameras:
            if camera["id"] not in active_ids:
                continue
            if self.camera_status(camera)["media_state"] == "stalled":
                self.restart_camera(camera)

    def sample_media(self, cameras):
        try:
            streams = json.loads(self._request("/api/streams").decode("utf-8"))
            if not isinstance(streams, dict):
                return
        except (OSError, ValueError, urllib_error.URLError):
            return

        now = time.monotonic()
        with self.lock:
            for camera in cameras:
                camera_id = camera["id"]
                if camera_id not in self.stream_keys:
                    continue

                stream = streams.get(self.stream_name(camera)) or {}
                producers = stream.get("producers") or []
                consumers = stream.get("consumers") or []
                self.codec_snapshot[camera_id] = {
                    "video": sorted({safe_codec_name((receiver.get("codec") or {}).get("codec_name"))
                                     for producer in producers for receiver in producer.get("receivers") or []
                                     if (receiver.get("codec") or {}).get("codec_type") == "video"}),
                    "consumers": len(consumers),
                }
                counters = tuple(
                    sorted(
                        (
                            str(receiver.get("id", "")),
                            int(receiver.get("packets") or 0),
                        )
                        for producer in producers
                        for receiver in producer.get("receivers") or []
                        if (receiver.get("codec") or {}).get("codec_type")
                        == "video"
                    )
                )

                previous = self.media_states.get(camera_id, {})
                active = bool(consumers)
                changed = counters != previous.get("counters") and any(
                    count > 0 for _, count in counters
                )
                progress_at = (
                    now if changed else previous.get("progress_at")
                )
                active_since = (
                    previous.get("active_since", now)
                    if previous.get("active")
                    else now
                )

                if not active:
                    phase = "idle"
                    progress_at = None
                elif (
                    progress_at is not None
                    and now - progress_at < self.media_stale_seconds
                ):
                    phase = "streaming"
                elif now - active_since < self.media_stale_seconds:
                    phase = "starting"
                else:
                    phase = "stalled"

                self.media_states[camera_id] = {
                    "counters": counters,
                    "progress_at": progress_at,
                    "sampled_at": now,
                    "active": active,
                    "active_since": active_since,
                    "state": phase,
                }

    def source_camera(self, camera):
        if not self.can_restream(camera) or not self.configure_camera(camera):
            raise RuntimeError(
                "go2rtc restream is unavailable for this camera."
            )

        cloned = dict(camera)
        cloned["rtsp_url"] = (
            f"rtsp://{self.rtsp_host}:{self.rtsp_port}/"
            f"{self.stream_name(camera)}"
        )
        cloned["audio_url"] = ""
        cloned["rtsp_transport"] = "tcp"
        cloned["_relay_generation"] = self.generations.get(camera["id"], 0)
        cloned["_relay_backend"] = "go2rtc"
        return cloned

    def camera_status(self, camera):
        with self.lock:
            configured = (
                self.stream_keys.get(camera["id"]) == self.source_key(camera)
            )
            media = dict(self.media_states.get(camera["id"], {}))

        now = time.monotonic()
        progress_at = media.get("progress_at")
        age = now - progress_at if progress_at is not None else None
        phase = media.get("state", "starting")
        if (
            phase == "streaming"
            and (age is None or age >= self.media_stale_seconds)
        ):
            phase = "stalled"

        return {
            "running": self.running(),
            "healthy": self.running()
            and configured
            and phase == "streaming",
            "available": self.running() and configured,
            "media_state": (
                phase if self.running() and configured else "unavailable"
            ),
            "media_age_seconds": round(age, 2) if age is not None else None,
            "pid": self.process.pid if self.running() else None,
            "started_at": self.started_at,
            "last_error": self.last_error,
            "source": (
                f"rtsp://{self.rtsp_host}:{self.rtsp_port}/"
                f"{self.stream_name(camera)}"
            ),
            "generation": self.generations.get(camera["id"], 0),
            "restart_count": self.restart_count + self.camera_restarts.get(camera["id"], 0),
            "backend": "go2rtc",
            "stream": self.stream_name(camera),
        }

    def stream_info(self, camera):
        if not self.can_restream(camera) or not self.configure_camera(camera):
            return None
        try:
            raw = self._request(
                f"/api/streams?{urlencode({'src': self.stream_name(camera)})}"
            )
            return json.loads(raw.decode("utf-8"))
        except (
            OSError,
            ValueError,
            urllib_error.URLError,
            urllib_error.HTTPError,
        ):
            return None

    def status(self):
        return {
            "available": bool(self.binary_path()),
            "running": self.running(),
            "pid": self.process.pid if self.running() else None,
            "started_at": self.started_at,
            "restart_count": self.restart_count,
            "last_exit": self.last_exit,
            "error": self.last_error,
            "api_proxy": "/go2rtc/api/ws",
            "rtsp_port": self.rtsp_port,
            "webrtc_port": self.webrtc_port,
        }

    def log_tail(self, line_count=20):
        with self.lock:
            lines = list(self.log_lines)
        return "\n".join(lines[-line_count:]).strip()

    def shutdown(self):
        with self.lock:
            process = self.process
            log_thread = self.log_thread
            if process and process.poll() is None:
                self._planned_stop_pids.add(process.pid)
                self._record_incident("stop-requested", pid=process.pid)
            runtime_dir = self.runtime_dir
            self.runtime_dir = None
            self.process = None
            self.log_thread = None

        if process and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=1)

        if log_thread and log_thread.is_alive():
            log_thread.join(timeout=1)
        if runtime_dir is not None:
            runtime_dir.cleanup()


class Go2RTCSourceManager:
    def __init__(self, manager):
        self.manager = manager

    def source_camera(self, camera):
        if self.manager.can_restream(camera):
            try:
                return self.manager.source_camera(camera)
            except RuntimeError as exc:
                self.manager.last_error = str(exc)
        raise RuntimeError("go2rtc restream is unavailable for this camera.")

    def status(self, cameras=None):
        states = {}
        for camera in cameras or []:
            if self.manager.can_restream(camera):
                states[camera["id"]] = self.manager.camera_status(camera)
            else:
                states[camera["id"]] = {
                    "running": self.manager.running(),
                    "healthy": False,
                    "pid": (
                        self.manager.process.pid
                        if self.manager.running()
                        else None
                    ),
                    "started_at": self.manager.started_at,
                    "last_error": (
                        self.manager.last_error
                        or "go2rtc cannot restream this camera."
                    ),
                    "source": None,
                    "generation": self.manager.generations.get(
                        camera["id"], 0
                    ),
                    "restart_count": self.manager.restart_count + self.manager.camera_restarts.get(camera["id"], 0),
                    "backend": "go2rtc",
                    "stream": self.manager.stream_name(camera),
                }
        return states

    def stop(self, camera_id):
        self.manager.delete_camera(camera_id)

    def reconcile(self, cameras):
        self.manager.reconcile(cameras)

    def shutdown(self):
        return None
