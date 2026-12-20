"""Ordinary protocol interoperability using the installed OS interpreter."""
import hashlib
import http.client
import io
import json
import sys
from pathlib import Path

assert sys.version_info[:3] == (3, 13, 5)
client = Path(http.client.__file__).resolve()
assert client == Path('/usr/lib/python3.13/http/client.py')
expected = 'a6ff99419192585edd6456089fe1719d53600d24350f50981bdb15fd389b503f'
assert hashlib.sha256(client.read_bytes()).hexdigest() == expected

class Socket:
    def __init__(self, raw): self.raw = raw
    def makefile(self, mode):
        assert mode == 'rb'
        return io.BytesIO(self.raw)

cases = [
    (b'Content-Length: 3\r\n', b'abc', b'abc'),
    (b'Content-Length: 0\r\n', b'', b''),
    (b'Content-Length: \t3 \t\r\n', b'abc', b'abc'),
    (b'Content-Length: 3\r\nContent-Length: 3\r\n', b'abc', b'abc'),
    (b'Transfer-Encoding: chunked\r\n', b'3\r\nabc\r\n0\r\n\r\n', b'abc'),
    (b'Transfer-Encoding: chunked\r\n', b'3;fixture=yes\r\nabc\r\n0\r\n\r\n', b'abc'),
    (b'Connection: close\r\n', b'ordinary body', b'ordinary body'),
]
for headers, body, expected_body in cases:
    response = http.client.HTTPResponse(Socket(b'HTTP/1.1 200 OK\r\n'+headers+b'\r\n'+body))
    response.begin()
    assert response.read() == expected_body
    response.close()
response = http.client.HTTPResponse(Socket(b'HTTP/1.1 200 OK\r\nContent-Length: 3\r\n\r\nabc'))
response.begin()
buffer = bytearray(3)
assert response.readinto(buffer) == 3 and buffer == b'abc'
response.close()
print(json.dumps({'python':sys.version.split()[0], 'installed_http_client_sha256':expected,
                  'ordinary_protocol_checks':len(cases)+1, 'pass':True}, indent=2))
