"""Loopback-only ONVIF redirect and ordinary Digest interoperability checks."""
import http.client
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock
from urllib import request

from app.onvif_client import _http_open, _GuardHTTPS, _RejectRedirects, OnvifError


class RedirectTests(unittest.TestCase):
    def setUp(self):
        self.paths = []
        self.stop_waiting = threading.Event()
        self.release_stop = threading.Event()
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def do_POST(self):
                self.rfile.read(int(self.headers.get("Content-Length", 0)))
                outer.paths.append(self.path)
                if self.path == "/stop-slow":
                    outer.stop_waiting.set()
                    outer.release_stop.wait(2)
                    self.send_response(200)
                elif self.path.startswith("/digest") and not self.headers.get("Authorization", "").startswith("Digest "):
                    self.send_response(401)
                    self.send_header("WWW-Authenticate", 'Digest realm="fixture", nonce="fixture-nonce", qop="auth"')
                elif self.path == "/digest-ok":
                    self.send_response(200)
                else:
                    self.send_response(int(self.path.rsplit("/", 1)[-1]))
                    self.send_header("Location", "/must-not-follow")
                self.send_header("Content-Length", "0")
                self.end_headers()

            do_GET = do_POST

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.proxy = mock.patch.dict("os.environ", {"NO_PROXY": "127.0.0.1"})
        self.proxy.start()

    def tearDown(self):
        self.release_stop.set()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(2)
        self.proxy.stop()

    def send(self, path, before_send=None):
        url = f"http://127.0.0.1:{self.server.server_port}{path}"
        req = request.Request(url, data=b"synthetic-soap", method="POST")
        req.add_header("Authorization", "Basic Zml4dHVyZTpmaXh0dXJl")
        return _http_open(req, url, ("fixture", "fixture"), 2, before_send=before_send)

    def test_initial_and_digest_authenticated_redirects_never_follow(self):
        for prefix in ("", "/digest"):
            for code in (301, 302, 303, 307, 308):
                with self.subTest(prefix=prefix, code=code):
                    with self.assertRaises(OnvifError):
                        self.send(f"{prefix}/{code}")
        self.assertNotIn("/must-not-follow", self.paths)

    def test_ordinary_digest_authentication_still_works(self):
        with self.send("/digest-ok") as response:
            self.assertEqual(response.status, 200)
        self.assertGreaterEqual(len(self.paths), 2)

    def test_cancelled_authentication_retry_never_reaches_camera(self):
        def guard():
            if len(self.paths) >= 1:
                raise ValueError("movement cancelled")
        with self.assertRaisesRegex(ValueError, "movement cancelled"):
            self.send("/digest-ok", before_send=guard)
        self.assertEqual(self.paths, ["/digest-ok"])

    def test_guard_runs_on_digest_handler_internal_resend(self):
        def guard():
            if len(self.paths) >= 2:
                raise ValueError("movement expired")
        with self.assertRaisesRegex(ValueError, "movement expired"):
            self.send("/digest-ok", before_send=guard)
        self.assertEqual(len(self.paths), 2)

    def test_movement_deadline_timers_close_on_digest_success_and_redirect(self):
        real_timer = threading.Timer
        timers = []
        def timer(*args, **kwargs):
            item = real_timer(*args, **kwargs)
            timers.append(item)
            return item
        with mock.patch("app.onvif_client.threading.Timer", side_effect=timer):
            with self.send("/digest-ok", before_send=lambda: 0.8) as response:
                self.assertEqual(response.status, 200)
                response.read()
            self.assertGreaterEqual(len(timers), 2)
            self.assertTrue(all(item.finished.is_set() for item in timers))
            with self.assertRaises(OnvifError):
                self.send("/digest/302", before_send=lambda: 0.8)
            self.assertTrue(all(item.finished.is_set() for item in timers))

    def test_late_cancelled_response_timer_cannot_close_subsequent_stop(self):
        real_timer = threading.Timer
        timers = []
        def timer(*args, **kwargs):
            item = real_timer(*args, **kwargs)
            timers.append(item)
            return item
        with mock.patch("app.onvif_client.threading.Timer", side_effect=timer):
            with self.send("/digest-ok", before_send=lambda: 0.8) as response:
                response.read()
        self.assertTrue(timers)
        self.assertTrue(all(item.finished.is_set() for item in timers))
        result = []
        def stop():
            try:
                with self.send("/stop-slow") as response:
                    result.append(response.status)
            except Exception as exc:
                result.append(type(exc).__name__)
        worker = threading.Thread(target=stop)
        worker.start()
        try:
            self.assertTrue(self.stop_waiting.wait(1))
            # Model a timer callback already scheduled when cancel() won the
            # response-close race. It must only reference its old owned socket.
            for item in timers:
                item.function(*item.args, **item.kwargs)
            self.release_stop.set()
        finally:
            self.release_stop.set()
            worker.join(2)
        self.assertFalse(worker.is_alive())
        self.assertEqual(result, [200])

    def test_cancelled_during_tcp_connect_sends_no_request_bytes(self):
        connected = threading.Event()
        original_connect = http.client.HTTPConnection.connect
        def connect(connection):
            original_connect(connection)
            connected.set()
        def guard():
            if connected.is_set():
                raise ValueError('cancelled during connection')
        with mock.patch.object(http.client.HTTPConnection, 'connect', connect):
            with self.assertRaisesRegex(ValueError, 'cancelled during connection'):
                self.send('/digest-ok', before_send=guard)
        self.assertTrue(connected.is_set())
        self.assertEqual(self.paths, [])

    def test_https_guard_rechecks_after_connection_setup(self):
        connected = False
        writes = []
        class FakeTLSConnection(http.client.HTTPSConnection):
            def connect(self):
                nonlocal connected
                connected = True
                self.sock = mock.Mock()
                self.sock.sendall.side_effect = lambda data: writes.append(data)
        def guard():
            if connected:
                raise ValueError('expired during TLS setup')
        req = request.Request('https://camera.invalid/ptz', data=b'fixture')
        req.timeout = 1
        with self.assertRaisesRegex(ValueError, 'expired during TLS setup'):
            _GuardHTTPS(guard).do_open(FakeTLSConnection, req)
        self.assertTrue(connected)
        self.assertEqual(writes, [])

    def test_https_downgrade_is_rejected_without_a_network_request(self):
        with self.assertRaises(OnvifError):
            _RejectRedirects().redirect_request(
                request.Request("https://camera.invalid/ptz"), None, 302, "Found", {},
                "http://camera.invalid/ptz",
            )
