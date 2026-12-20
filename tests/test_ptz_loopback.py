"""Synthetic ONVIF actuator bound only to loopback. Never uses camera inventory."""
import threading
import time
import unittest
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from app import server
from app.ptz_safety import PtzSafety


class PtzLoopbackTests(unittest.TestCase):
    def setUp(self):
        self.requests = []
        self.stop = threading.Event()
        self.move_received = threading.Event()
        self.release_move_reply = threading.Event()
        self.delay_move_reply = None
        fixture = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def do_POST(self):
                body = self.rfile.read(int(self.headers["Content-Length"])).decode()
                fixture.requests.append((time.monotonic(), body))
                if "<tptz:Stop>" in body:
                    fixture.stop.set()
                moving = "<tptz:ContinuousMove>" in body
                if moving:
                    fixture.move_received.set()
                if moving and fixture.delay_move_reply == "headers":
                    fixture.release_move_reply.wait(2)
                reply = b'<s:Envelope xmlns:s="http://www.w3.org/2003/05/soap-envelope"><s:Body/></s:Envelope>'
                self.send_response(200)
                self.send_header("Content-Type", "application/soap+xml")
                self.send_header("Content-Length", str(len(reply)))
                self.send_header("Connection", "close")
                self.end_headers()
                try:
                    if moving and fixture.delay_move_reply == "body":
                        # Progress every 40 ms defeats a merely per-read timeout.
                        for index, byte in enumerate(reply):
                            self.wfile.write(bytes([byte]))
                            self.wfile.flush()
                            if fixture.release_move_reply.wait(0.04):
                                self.wfile.write(reply[index + 1:])
                                break
                    else:
                        self.wfile.write(reply)
                except ConnectionError:
                    pass  # Expected when the bounded movement response is closed.

        self.http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.http.serve_forever, daemon=True)
        self.thread.start()
        endpoint = f"http://127.0.0.1:{self.http.server_port}/onvif/ptz"
        def fixture_url(url, allowed_hosts=None):
            # Fixture-only loopback admission. Refuse every other destination.
            self.assertTrue(url.startswith(f"http://127.0.0.1:{self.http.server_port}/"))
            return url
        self.url_patch = mock.patch("app.onvif_client.validated_onvif_url", side_effect=fixture_url)
        self.url_patch.start()
        self.proxy_patch = mock.patch.dict(os.environ, {"NO_PROXY": "127.0.0.1,localhost"})
        self.proxy_patch.start()
        self.camera = {
            "id": "synthetic-loopback-only", "ptz_enabled": True, "ptz_type": "onvif",
            "ptz_url": endpoint, "rtsp_url": "rtsp://127.0.0.1/synthetic",
            "ptz_profile_token": "profile-one",
            "onvif": {"success": True, "ptz_supported": True, "features": ["pt"],
                      "selected_profile": {"token": "profile-one"}, "services": {"ptz": endpoint}},
        }
        self.safety = PtzSafety()
        self.patch = mock.patch.object(server, "ptz_safety", self.safety)
        self.patch.start()

    def tearDown(self):
        self.release_move_reply.set()
        with self.safety._lock:
            for state in self.safety._cameras.values():
                self.safety._invalidate(state)
        self.patch.stop()
        self.http.shutdown()
        self.http.server_close()
        self.thread.join(2)
        self.url_patch.stop()
        self.proxy_patch.stop()

    def test_client_disappears_and_server_sends_timed_stop_over_http(self):
        lease = server.run_ptz_command(self.camera, {"action": "lease"})["lease"]
        server.run_ptz_command(self.camera, {
            "action": "left", "lease": lease, "sequence": 0,
            "duration_ms": 300, "continuous": True,
        })
        self.assertTrue(self.stop.wait(1), "Expiry must independently send Stop")
        self.assertIn("<tptz:Timeout>PT0.30S</tptz:Timeout>", self.requests[0][1])
        self.assertIn('<tt:PanTilt x="-0.55"', self.requests[0][1])
        self.assertLess(self.requests[-1][0] - self.requests[0][0], 0.8)
        with self.assertRaises(ValueError):
            server.run_ptz_command(self.camera, {"action": "right", "lease": lease, "sequence": 1})

    def test_legacy_android_style_tap_emits_timeout_and_stop(self):
        server.run_ptz_command(self.camera, {"action": "right", "speed": 0.5, "duration_ms": 300})
        self.assertTrue(self.stop.wait(1))
        self.assertIn("PT0.30S", self.requests[0][1])
        self.assertEqual(len(self.requests), 2)

    def test_legacy_iphone_continuous_remains_a_single_short_movement(self):
        server.run_ptz_command(self.camera, {
            "action": "left", "speed": 0.15, "duration_ms": 300, "continuous": True,
        })
        self.assertTrue(self.stop.wait(1))
        self.assertIn("PT0.30S", self.requests[0][1])
        self.assertEqual(len(self.requests), 2)
        server.run_ptz_command(self.camera, {"action": "stop"})
        self.assertIn("<tptz:Stop>", self.requests[-1][1])

    def test_configuration_disable_does_not_prevent_captured_stop(self):
        server.run_ptz_command(self.camera, {"action": "left", "continuous": True})
        changed = {**self.camera, "ptz_enabled": False,
                   "onvif": {"success": True, "ptz_supported": False}}
        server.run_ptz_command(changed, {"action": "stop"})
        self.assertTrue(self.stop.is_set())
        self.assertIn("<tptz:Stop>", self.requests[-1][1])

    def test_driver_change_does_not_retarget_active_stop(self):
        server.run_ptz_command(self.camera, {"action": "left", "continuous": True})
        changed = {**self.camera, "ptz_type": "victure_direct"}
        with mock.patch.object(server, "run_victure_direct_ptz_command") as other_driver:
            server.run_ptz_command(changed, {"action": "stop"})
            other_driver.assert_not_called()
        self.assertTrue(self.stop.is_set())
        self.assertIn("<tptz:Stop>", self.requests[-1][1])

    def test_changed_driver_cannot_move_until_captured_stop_completes(self):
        server.run_ptz_command(self.camera, {"action": "lease"})
        changed = {**self.camera, "ptz_type": "victure_direct"}
        with mock.patch.object(server, "run_victure_direct_ptz_command") as other_driver:
            for action in ("left", "home", "preset"):
                with self.subTest(action=action), self.assertRaisesRegex(ValueError, "Previous PTZ driver"):
                    server.run_ptz_command(changed, {"action": action})
            other_driver.assert_not_called()
            server.run_ptz_command(changed, {"action": "stop"})
            self.assertTrue(self.stop.is_set())
            server.run_ptz_command(changed, {"action": "left"})
            other_driver.assert_called_once()

    def test_changed_driver_cannot_bypass_failed_stop_hold(self):
        server.run_ptz_command(self.camera, {"action": "lease"})
        changed = {**self.camera, "ptz_type": "victure_direct"}
        with mock.patch.object(server, "onvif_soap_post", side_effect=server.OnvifError("fixture offline")):
            with self.assertRaises(RuntimeError):
                server.run_ptz_command(changed, {"action": "stop"})
        with mock.patch.object(server, "run_victure_direct_ptz_command") as other_driver:
            with self.assertRaisesRegex(ValueError, "Previous PTZ driver"):
                server.run_ptz_command(changed, {"action": "left"})
            other_driver.assert_not_called()
            server.run_ptz_command(changed, {"action": "stop"})
            server.run_ptz_command(changed, {"action": "left"})
            other_driver.assert_called_once()

    def check_delayed_move_reply(self, phase, release=False):
        self.delay_move_reply = phase
        errors = []
        def move():
            try:
                server.run_ptz_command(self.camera, {"action": "left", "duration_ms": 300, "continuous": True})
            except (RuntimeError, ValueError) as exc:
                errors.append(type(exc).__name__)
        worker = threading.Thread(target=move)
        worker.start()
        stopper = None
        try:
            self.assertTrue(self.move_received.wait(1))
            released_at = time.monotonic()
            if release:
                stopper = threading.Thread(target=lambda: server.run_ptz_command(self.camera, {"action": "stop"}))
                stopper.start()
            self.assertTrue(self.stop.wait(0.7), "Stop must not wait for delayed movement response")
            stops = [entry for entry in self.requests if "<tptz:Stop>" in entry[1]]
            latency = stops[0][0] - self.requests[0][0]
            print(f"Delayed {phase} response: Stop after {latency * 1000:.1f} ms")
            if release:
                print(f"Release-to-Stop during delayed {phase}: {(stops[0][0] - released_at) * 1000:.1f} ms")
            self.assertLess(latency, 0.7)
            self.assertEqual(sum("<tptz:ContinuousMove>" in body for _, body in self.requests), 1)
        finally:
            self.release_move_reply.set()
            worker.join(2)
            if stopper is not None:
                stopper.join(2)
                self.assertFalse(stopper.is_alive())
        self.assertFalse(worker.is_alive())
        self.assertTrue(errors, "Uncertain/delayed movement response must fail rather than report success")

    def test_delayed_movement_headers_do_not_delay_expiry_stop(self):
        self.check_delayed_move_reply("headers")

    def test_slow_movement_body_does_not_extend_absolute_expiry(self):
        self.check_delayed_move_reply("body")

    def test_release_stop_during_delayed_reply_is_bounded_by_movement_deadline(self):
        self.check_delayed_move_reply("headers", release=True)


if __name__ == "__main__":
    unittest.main()
