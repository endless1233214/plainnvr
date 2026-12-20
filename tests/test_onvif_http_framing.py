"""Disposable HTTP fixtures for the ONVIF response-framing correction."""

import hashlib
import http.client
import os
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from app.onvif_client import OnvifError, soap_post


CORRECTED_CLIENT_HASHES = {
    "3b84db73b3554288c19dde9d73df2fb92803e68af6b4357e99c70ed4097aa44a",  # Docker 3.14.11
    "79217d4f16fef33de42d4dfa8131ab0f8c171e83acebbd08b80da7a6e7061b19",  # Debian 3.13.5
    "a6ff99419192585edd6456089fe1719d53600d24350f50981bdb15fd389b503f",  # Debian composed framing fix
}


class Camera(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_args):
        pass

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        self.server.requests.append((self.path, self.headers.get("Authorization"), body))
        if self.path == "/private" and not (self.headers.get("Authorization") or "").startswith("Digest "):
            self.send_response(401)
            self.send_header("WWW-Authenticate", 'Digest realm="camera", nonce="fixture", qop="auth"')
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        reply = b"<Envelope><Body><OK/></Body></Envelope>"
        self.send_response(200)
        self.send_header("Content-Length", str(len(reply)))
        self.send_header("Content-Length", str(len(reply) + (1 if self.path == "/conflict" else 0)))
        self.end_headers()
        self.wfile.write(reply)


class OnvifHTTPFramingTests(unittest.TestCase):
    def test_discovery_digest_fallback_ptz_and_conflict(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Camera)
        server.requests = []
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            # The loopback override exists only in this disposable fixture.
            with mock.patch("app.onvif_client.validated_onvif_url", side_effect=lambda url, allowed_hosts=None: url), \
                 mock.patch.dict(os.environ, {"NO_PROXY": "127.0.0.1,localhost"}):
                self.assertIn(b"<OK/>", soap_post(base + "/public", "<GetServices/>"))
                self.assertIn(b"<OK/>", soap_post(base + "/private", "<ContinuousMove/>", credentials=("camera", "secret")))
                # Host CI uses its own unpatched Python. The image/runtime test
                # must reject this response once the corrected stdlib is present.
                client_hash = hashlib.sha256(Path(http.client.__file__).read_bytes()).hexdigest()
                if client_hash in CORRECTED_CLIENT_HASHES:
                    with self.assertRaises(OnvifError):
                        soap_post(base + "/conflict", "<GetServices/>")
            self.assertTrue(any(b"GetServices" in body for _, _, body in server.requests))
            self.assertTrue(any(b"ContinuousMove" in body and auth.startswith("Digest ")
                                for _, auth, body in server.requests if auth))
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)


if __name__ == "__main__":
    unittest.main()
