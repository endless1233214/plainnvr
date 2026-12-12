"""Exercise the patched interpreter's actual http.client response parser."""

import http.client
import io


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
