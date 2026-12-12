# CPython HTTP response framing

The runtime remains the official pinned Python 3.14.11 Alpine image. The
3.14-specific upstream [backport PR #163469](https://github.com/python/cpython/pull/163469)
is locked as `client-3.14.11.patch`. `apply.sh` verifies the original, patch
and corrected `http.client` hashes before copying only that standard-library
file into the final image. `test-client.py` proves that conflicting duplicate
and comma-separated Content-Length values fail, while equal redundant,
ordinary and chunked responses continue to work. The final image identity
check reruns the test and verifies the shipped file hash.

PlainNVR's ONVIF client uses `urllib.request`; it connects directly to trusted
cameras in the normal deployment without proxy environment variables. Explicit
`HTTP_PROXY`, `HTTPS_PROXY` and `NO_PROXY` settings retain their standard
behavior so existing configured routes are not silently changed. The patched
parser rejects conflicting response lengths even if such a proxy is used, and
the ONVIF caller turns the framing exception into a camera error. Disposable
fixtures cover ordinary discovery requests, HTTP Digest fallback and PTZ
commands. The upstream backport remains under review for an official fixed
Python release that can replace this local file patch.
