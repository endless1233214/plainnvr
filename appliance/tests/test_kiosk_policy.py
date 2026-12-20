"""Keep the packaged kiosk destinations and dashboard CSP in sync."""
import base64
import hashlib
import io
import json
from http.client import parse_headers
from html.parser import HTMLParser
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from app.http_handler import NvrHandler

ROOT = Path(__file__).resolve().parents[2]
OS = ROOT / 'appliance'


def headers(peer, host, enabled='1'):
    handler = object.__new__(NvrHandler)
    handler.client_address = (peer, 43210)
    handler.headers = {'Host': host}
    handler.request_version = "HTTP/1.1"
    handler.wfile = io.BytesIO()
    with patch.dict(os.environ, NVR_KIOSK_CSP=enabled):
        handler.end_headers()
    handler.wfile.seek(0)
    return parse_headers(handler.wfile)


class InlineScripts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.body = None
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        if tag == 'script' and 'src' not in dict(attrs):
            self.body = []

    def handle_data(self, data):
        if self.body is not None:
            self.body.append(data)

    def handle_endtag(self, tag):
        if tag == 'script' and self.body is not None:
            self.scripts.append(''.join(self.body))
            self.body = None


class KioskPolicy(unittest.TestCase):
    def test_navigation(self):
        policy = OS / 'installer/config/includes.chroot/etc/chromium/policies/managed/plainnvr.json'
        values = json.loads(policy.read_text())
        self.assertEqual(values['URLBlocklist'], ['*'])
        self.assertCountEqual(values['URLAllowlist'], [
            'http://127.0.0.1:8787/', 'http://127.0.0.1:8790/',
            'file:///opt/plainnvr/current/kiosk/recovery.html',
            'file:///run/plainnvr-support/index.html',
        ])
        self.assertIn('Environment=NVR_KIOSK_CSP=1', (OS / 'systemd/plainnvr.service').read_text())

    def test_dashboard_script_hashes_and_destinations(self):
        result = headers('127.0.0.1', '127.0.0.1:8787')
        self.assertEqual(result['X-Content-Type-Options'], 'nosniff')
        policy = result['Content-Security-Policy']
        directives = dict(part.strip().split(' ', 1) for part in policy.split(';'))
        self.assertEqual(directives['default-src'], "'none'")
        self.assertEqual(directives['connect-src'], "'self' ws://127.0.0.1:8787")
        self.assertEqual(directives['media-src'], "'self' blob:")
        self.assertEqual(directives['img-src'], "'self' data: blob:")
        allowed = {"'self'"}
        for page in (ROOT / 'static').glob('*.html'):
            parser = InlineScripts()
            parser.feed(page.read_text(encoding='utf8'))
            parser.close()
            self.assertIsNone(parser.body, page)
            for script in parser.scripts:
                digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
                allowed.add("'sha256-" + digest + "'")
        self.assertSetEqual(set(directives['script-src'].split()), allowed)

    def test_remote_and_container_policy_preserved(self):
        for args in [('127.0.0.1', '127.0.0.1:8787', '0'),
                     ('192.0.2.2', '127.0.0.1:8787'),
                     ('127.0.0.1', 'example.invalid:8787')]:
            self.assertEqual(headers(*args)['Content-Security-Policy'],
                             "frame-ancestors 'none'; base-uri 'self'")
