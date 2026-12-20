import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from app import server


class RunningProcess:
    pid = 123

    def poll(self):
        return None


class ServerFeatureTests(unittest.TestCase):
    def test_configured_victure_driver_replaces_both_in_process_modes(self):
        camera = {"ptz_type": "victure_dvrip", "ptz_url": "dvrip://192.168.1.9"}
        with mock.patch.object(server.victure_sidecar, "configured", return_value=True), \
             mock.patch.object(server.victure_sidecar, "call", return_value={"ok": True}) as call, \
             mock.patch.object(server, "run_victure_dvrip_ptz_command_impl") as legacy:
            self.assertEqual(server.run_victure_dvrip_ptz_command(camera, "left", 0.5, 300), {"ok": True})
            call.assert_called_once_with("ptz", camera, action="left", speed=0.5, duration_ms=300)
            legacy.assert_not_called()

        camera["ptz_type"] = "victure_direct"
        with mock.patch.object(server.victure_sidecar, "configured", return_value=True), \
             mock.patch.object(server.victure_sidecar, "call", return_value={"ok": True}) as call, \
             mock.patch.object(server, "run_victure_direct_ptz_command_impl") as legacy:
            self.assertEqual(server.run_victure_direct_ptz_command(camera, "up", 0.5), {"ok": True})
            call.assert_called_once_with("ptz", camera, action="up", speed=0.5)
            legacy.assert_not_called()

    def test_configured_victure_driver_failure_does_not_fall_back(self):
        camera = {"ptz_type": "victure_dvrip"}
        with mock.patch.object(server.victure_sidecar, "configured", return_value=True), \
             mock.patch.object(server.victure_sidecar, "call", side_effect=RuntimeError("Driver unavailable")), \
             mock.patch.object(server, "run_victure_dvrip_ptz_command_impl") as legacy:
            with self.assertRaisesRegex(RuntimeError, "Driver unavailable"):
                server.run_victure_dvrip_ptz_command(camera, "left", 0.5, 300)
            legacy.assert_not_called()

    def test_server_facade_keeps_existing_helper_names_and_keywords(self):
        source = {"rtsp_url": "http://example.invalid/stream"}
        self.assertEqual(
            server.ffmpeg_input_args(camera_or_payload=source),
            ["-i", source["rtsp_url"]],
        )
        camera = {
            "rtsp_url": "rtsp://user:password@127.0.0.1:554/stream1",
            "ptz_type": "none",
            "ptz_url": "dvrip://different.example.invalid:34567",
        }
        target_camera = dict(camera, ptz_url="")
        self.assertEqual(
            server.dvrip_time_target(camera),
            server.dvrip_target(target_camera),
        )

    def test_direct_script_import_keeps_dvrip_helpers(self):
        app_dir = Path(server.__file__).resolve().parent
        script = """
import sys
sys.path.insert(0, sys.argv[1])
import server
for name in ('dvrip_send_packet_impl', 'dvrip_recv_packet_impl',
             'dvrip_login_impl', 'dvrip_query_time_impl'):
    assert hasattr(server, name), name
class Socket:
    def __init__(self):
        self.sent = b''
    def sendall(self, data):
        self.sent += data
sock = Socket()
server.dvrip_send_packet(sock, 1, 2, 1000, '{}')
assert sock.sent.endswith(b'{}')
"""
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(
                [sys.executable, "-c", script, str(app_dir)],
                cwd=directory,
                env={**os.environ, "PYTHONPATH": ""},
                capture_output=True,
                text=True,
                timeout=10,
            )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_fixed_onvif_camera_rejects_ptz_before_network_request(self):
        camera = {
            "id": "fixed",
            "ptz_enabled": True,
            "ptz_type": "onvif",
            "ptz_speed": 0.5,
            "onvif": {"success": True, "ptz_supported": False, "features": []},
        }
        with mock.patch.object(server, "onvif_soap_post") as post:
            with self.assertRaisesRegex(ValueError, "does not advertise PTZ"):
                server.run_ptz_command(camera, {"action": "left"})
        post.assert_not_called()

    def test_stream_probe_checks_audio_multiplexed_in_camera_url(self):
        payload = {
            "rtsp_url": "rtsp://camera/stream1",
            "audio_url": "",
            "record_audio": True,
            "rtsp_transport": "tcp",
        }

        def probe(url, _payload, selection, _entries):
            return {
                "ok": True,
                "message": "Stream is reachable.",
                "seconds": 0.1,
                "details": {"streams": [{"codec_name": "h264" if selection == "v:0" else "pcm_alaw"}]},
            }

        with mock.patch.object(server, "probe_stream_url", side_effect=probe) as run:
            result = server.test_stream(payload)

        self.assertTrue(result["ok"])
        self.assertEqual(result["message"], "Video and camera audio are reachable.")
        self.assertEqual([call.args[0] for call in run.call_args_list], [payload["rtsp_url"], payload["rtsp_url"]])
        self.assertEqual([call.args[2] for call in run.call_args_list], ["v:0", "a:0"])

    def test_onvif_device_url_round_trips_without_enabling_ptz(self):
        original_data = server.DATA_DIR
        original_db = server.DB_PATH
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(
            server.go2rtc, "configure_camera"
        ):
            server.DATA_DIR = Path(tmp)
            server.DB_PATH = Path(tmp) / "plainnvr.sqlite3"
            try:
                server.init_db()
                camera = server.create_camera(
                    {
                        "name": "Fixed Profile S",
                        "rtsp_url": "rtsp://camera/stream1",
                        "onvif_url": "http://camera:2020/onvif/device_service",
                        "ptz_type": "none",
                        "ptz_enabled": False,
                    }
                )
                self.assertEqual(
                    camera["onvif_url"], "http://camera:2020/onvif/device_service"
                )
                self.assertFalse(camera["ptz_enabled"])
                self.assertEqual(camera["ptz_type"], "none")
            finally:
                server.DATA_DIR = original_data
                server.DB_PATH = original_db

    def test_tapo_control_password_is_write_only(self):
        original_data = server.DATA_DIR
        original_db = server.DB_PATH
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(
            server.go2rtc, "configure_camera"
        ):
            server.DATA_DIR = Path(tmp)
            server.DB_PATH = Path(tmp) / "plainnvr.sqlite3"
            try:
                server.init_db()
                camera = server.create_camera(
                    {
                        "name": "Tapo",
                        "rtsp_url": (
                            "rtsp://stream:secret@"
                            "192.168.1.199:554/stream1"
                        ),
                        "tapo_enabled": True,
                        "tapo_host": "192.168.1.199",
                        "tapo_username": "owner@example.test",
                        "tapo_password": "owner-secret",
                        "tapo_certificate_sha256": "ABCDEF01" * 8,
                    }
                )
                self.assertTrue(camera["tapo_password_set"])
                self.assertNotIn("tapo_password", camera)
                self.assertEqual(camera["tapo_certificate_sha256"], "abcdef01" * 8)
                with server.db_conn() as conn:
                    row = conn.execute(
                        "SELECT tapo_password FROM cameras "
                        "WHERE id = ?",
                        (camera["id"],),
                    ).fetchone()
                self.assertEqual(
                    row["tapo_password"],
                    "owner-secret",
                )

                updated = server.update_camera(
                    camera["id"],
                    {"name": "Tapo Front"},
                )
                self.assertTrue(updated["tapo_password_set"])
                self.assertEqual(updated["tapo_certificate_sha256"], "abcdef01" * 8)
                with server.db_conn() as conn:
                    row = conn.execute(
                        "SELECT tapo_password FROM cameras "
                        "WHERE id = ?",
                        (camera["id"],),
                    ).fetchone()
                self.assertEqual(
                    row["tapo_password"],
                    "owner-secret",
                )
            finally:
                server.DATA_DIR = original_data
                server.DB_PATH = original_db

    def test_continuous_onvif_move_has_bounded_timeout(self):
        continuous = server.onvif_move_body(
            "left", 0.5, 300, "profile-1", continuous=True
        )
        pulse = server.onvif_move_body(
            "left", 0.5, 300, "profile-1", continuous=False
        )
        self.assertIn("PT0.30S", continuous)
        self.assertIn("PT0.30S", pulse)

    def test_go2rtc_restream_skips_separate_audio_source(self):
        manager = server.Go2RTCManager()
        manager.process = RunningProcess()
        camera = {
            "id": "abc",
            "rtsp_url": "rtsp://camera/main",
            "audio_url": "",
            "record_audio": True,
        }
        self.assertTrue(manager.can_restream(camera))
        camera["audio_url"] = "rtsp://camera/audio"
        self.assertFalse(manager.can_restream(camera))

    def test_codec_recommendations_flag_h265(self):
        result = {
            "details": {
                "streams": [
                    {"codec_name": "hevc"},
                    {"codec_name": "pcm_alaw"},
                ]
            }
        }
        recommendations = server.compatibility_recommendations(
            result, {"success": True, "ptz_supported": False}
        )
        text = " ".join(recommendations)
        self.assertIn("H.264", text)
        self.assertIn("H.265", text)
        self.assertIn("AAC", text)

    def test_report_redaction_catches_normalized_go2rtc_urls(self):
        camera = {"rtsp_url": "", "audio_url": "", "ptz_url": ""}
        value = '{"url":"rtsp://probe-user:probe-secret@127.0.0.1:9/test"}'
        redacted = server.redact_camera_text(value, camera)
        self.assertNotIn("probe-user", redacted)
        self.assertNotIn("probe-secret", redacted)
        self.assertIn("rtsp://<credentials>@127.0.0.1:9/test", redacted)

    def test_view_rotation_allows_quarter_turns_only(self):
        self.assertEqual(server.normalize_view_rotation("180"), 180)
        self.assertEqual(server.normalize_view_rotation(270), 270)
        with self.assertRaises(ValueError):
            server.normalize_view_rotation(45)

    def test_recording_directory_probe_reports_permission_errors(self):
        original_recordings_dir = server.RECORDINGS_DIR
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            camera_dir = root / "cam"
            camera_dir.mkdir()
            camera_dir.chmod(0o555)
            server.RECORDINGS_DIR = root
            try:
                if os.access(camera_dir, os.W_OK):
                    self.skipTest("current user can write to read-only directories")
                with self.assertRaisesRegex(RuntimeError, "Recording directory is not writable"):
                    server.ensure_recording_directory({"slug": "cam"})
            finally:
                camera_dir.chmod(0o755)
                server.RECORDINGS_DIR = original_recordings_dir

    def test_recording_directory_probe_creates_missing_directory(self):
        original_recordings_dir = server.RECORDINGS_DIR
        with tempfile.TemporaryDirectory() as tmp:
            server.RECORDINGS_DIR = Path(tmp)
            try:
                target = server.ensure_recording_directory({"slug": "cam"})
                self.assertTrue(target.is_dir())
            finally:
                server.RECORDINGS_DIR = original_recordings_dir


if __name__ == "__main__":
    unittest.main()
