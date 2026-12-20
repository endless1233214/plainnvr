# PTZ response waiting and serialized Stop

Two synthetic loopback regressions confirmed an additional prompt-Stop gap:
after receiving a movement, the fixture withheld response headers or delivered
its body one byte every 40 ms. The coordinator held the camera wire lock while
waiting for that response, so expiry/explicit Stop could not use the wire.
Both cases failed to observe Stop within 700 ms for a 300 ms movement before
the correction. [The expected-failure receipt](ptz-delayed-response-before.txt)
is preserved; its messages concern only this synthetic fixture.

The movement guard now returns its remaining original monotonic budget.
The ONVIF transport applies it to connection/socket timeouts and starts one
absolute-deadline timer per owned connection. That timer shuts down only the
captured socket, including when `HTTPConnection.getresponse()` has cleared
`connection.sock` while the `Connection: close` response body still owns it.
This prevents a slowly arriving body from extending the movement deadline by
repeatedly resetting a per-read timeout. Response closure and opening failures
cancel the timer; the post-read guard prevents reporting success after movement
expiry or cancellation.

Digest challenge responses close before the ordinary standard-library handler
resends the request. Each resend rechecks the remaining original budget and
keeps the existing authentication/TLS handling. Redirects remain prohibited.
The underlying request is not retried on uncertain movement delivery, and Stop
continues to use the captured camera and serialized wire. Stop requests are not
limited by the expired movement-response budget.

## Observed regression results

- The affected 40 PTZ/HTTP/framing cases passed, followed by 11 ONVIF client cases.
- Added focused Digest/timer/connection-close/release cases passed 4/4.
- Slow `Connection: close` body: Stop observed after **357.0 ms** from movement
  receipt in the final focused run.
- Explicit release while headers were delayed: Stop observed after **311.6 ms**
  from release, for a 300 ms command.
- Every recorded timer was cancelled after Digest success or redirect rejection.
  Manually firing a cancelled old callback while a subsequent Stop connection
  was waiting did not affect that new connection; Stop returned HTTP 200.
- The movement count remained one in the delayed-response cases.

Receipts: [affected suite](ptz-response-deadline-regressions.txt),
[ONVIF client](onvif-client-after-deadline.txt), and
[focused cleanup/release cases](ptz-deadline-cleanup-release-tests.txt).
The latter SHA-256 is
`9e8c22cd8625ded437a8fd8d00456ce81d1e3d3315a3a092aee4ecb0f0b1f714`.

Release-to-Stop is bounded by the original command's remaining response budget
plus scheduling and network overhead; this does not promise immediate network
cancellation or a real-time wall-clock limit. System DNS resolution can remain
uninterruptible; the post-connect guard still prevents expired movement bytes
from being sent. Physical timeout compliance, actual overtravel correction and
physical Stop behavior remain unqualified pending separately authorized hardware
testing. The approved unleased ONVIF 80–300 ms compatibility policy is unchanged.
Devices whose movement responses exceed that budget can now report a failed
command followed by Stop, even if movement was delivered. Hardware acceptance
must assess usability for such devices; no automatic timeout relaxation or
owner acceptance of an unmeasured device-specific regression is implied.
No Apple source bytes changed and its passed CI was not repeated.

The parent independently reviewed the transport changes and reran 41 focused
cases, all passing. That run observed 300.3/304.7 ms delayed-header/body Stop and
302.9 ms release-to-Stop. The subsequent complete application suite passed all
**132 tests as the unprivileged WSL user**, with no permission-test skip. Its
delayed-header/body observations were 301.9/301.6 ms. These are fixture results,
not hardware timing guarantees. `ptz-deadline-independent-tests.txt` and
`ptz-deadline-full-python-tests.txt` preserve the receipts.
