"""Exercise the patched interpreter's actual http.client response parser."""

import http.client
import io
import importlib.util
import sys

# Optional source-only qualification; normal package validation uses the installed
# standard library. Never replace files in an existing runtime to run this mode.
if len(sys.argv) == 2:
    spec = importlib.util.spec_from_file_location("framing_candidate", sys.argv[1])
    candidate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(candidate)
    http.client = candidate
elif len(sys.argv) != 1:
    raise SystemExit("usage: test-client.py [candidate-client.py]")


class Socket:
    def __init__(self, raw):
        self.raw = raw

    def makefile(self, mode):
        assert mode == "rb"
        return io.BytesIO(self.raw)


def response(headers, body=b"abc"):
    raw = b"HTTP/1.1 200 OK\r\n" + headers + b"\r\n" + body
    result = http.client.HTTPResponse(Socket(raw))
    result.begin()
    return result


for header in (
    b"Content-Length: 3\r\nContent-Length: 4\r\n",
    b"Content-Length: 3, 4\r\n",
    b"Content-Length: 3\r\nContent-Length: 4, 4\r\n",
):
    try:
        response(header)
    except http.client.HTTPException:
        pass
    else:
        raise AssertionError("conflicting response lengths accepted")

for header in (
    b"Content-Length: 3\r\n",
    b"Content-Length: 3\r\nContent-Length: 3\r\n",
    b"Content-Length: 3, 3\r\n",
):
    result = response(header)
    assert result.read() == b"abc"

assert response(b"Transfer-Encoding: chunked\r\nContent-Length: 3\r\nContent-Length: 4\r\n", b"3\r\nabc\r\n0\r\n\r\n").read() == b"abc"

# Upstream gh-150751 grammar checks, composed with the existing conflicting-
# Content-Length correction. Invalid lengths use connection-close framing.
for value in (b"+3", b"-3", b"3_0", b"3 0", b"0x3", b"\xb3"):
    result = response(b"Content-Length: " + value + b"\r\n", b"abcXYZ")
    assert result.length is None, value
    assert result.will_close, value
    assert result.read() == b"abcXYZ", value
    assert result.isclosed(), value

for value in (b"3 ", b"3\t", b"3 \t ", b" 3 ", b"003", b"3, 3\t"):
    result = response(b"Content-Length: " + value + b"\r\n", b"abcXYZ")
    assert result.length == 3, value
    assert result.read() == b"abc", value
    assert result.isclosed(), value

for size in (b"-3", b"+3", b"0x3", b"1_f", b" 3", b"", b"g"):
    result = response(b"Transfer-Encoding: chunked\r\n", size + b"\r\nabc\r\n0\r\n\r\n")
    try:
        result.read()
    except http.client.IncompleteRead:
        assert result.isclosed(), size
    else:
        raise AssertionError(f"malformed chunk size accepted: {size!r}")

for size in (b"3", b"03", b"3;fixture=value"):
    result = response(b"Transfer-Encoding: chunked\r\n", size + b"\r\nabc\r\n0\r\n\r\n")
    assert result.read() == b"abc", size

result = response(b"Transfer-Encoding: chunked\r\n", b"A\r\n0123456789\r\n0\r\n\r\n")
buffer = bytearray(10)
assert result.readinto(buffer) == 10 and buffer == b"0123456789"
assert result.read() == b""
assert response(b"Content-Length: 0\r\n", b"extra").read() == b""
print("HTTP framing checks passed: conflicting lengths, OWS, malformed grammar, chunks, readinto and zero length")
