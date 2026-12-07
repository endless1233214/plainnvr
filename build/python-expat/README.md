# Docker 0.1.8 CPython and Expat gate

Keep the existing Python base and exact runtime review pins absent until the official CPython 3.14.11 release and Docker Official Image are available. Confirm the final Alpine variant in the official library manifest and its Linux/amd64 manifest digest, verify the Python source release against Python.org authentication, and record the official image build recipe and Python, Alpine and Expat dependencies. Pin the applicable digest and source evidence. Verify CVE-2026-115557 and CVE-2026-114583 and review newer PSRT and Alpine advisories for the exact runtime.

The checked-in standalone Expat inventory carries four independent corrections:

| Advisory | Evidence to verify in final source |
| --- | --- |
| CVE-2026-139881 | Verify the secure-entropy read correction and whether CPython compiles the affected standalone code path. |
| CVE-2026-137992 | Verify the upstream correction using the commit and patch digest in `patches.lock`. |
| CVE-2026-141595 | Verify the upstream correction using the commit and patch digest in `patches.lock`. |
| CVE-2026-141596 | Verify the upstream correction using the commit and patch digest in `patches.lock`. |

Prefer the official runtime if its final vendored or system source demonstrates each fix. CPython's vendor tree can have different source layout. If the image is missing fixes, use `prepare.sh` with the signed Expat 2.11.0 release, detached signature and reviewed upstream key, build the resulting patched system library, and configure the verified final CPython source with `--with-system-expat`. Verify libexpat ABI dependencies and inspect the resulting dynamic linkage. Complete that image-specific wiring only after verifying the exact final upstream recipe. The helper authenticates and prepares the source without a Docker build.

Record `expat_provider` as `official` or `patched-system`. The latter permits baseline inventory of the official image while requiring the final application runtime to load the reviewed patched library. The preflight must record exact executable, shared libpython, pyexpat extension and linked Expat library hashes where applicable, and `pyexpat.version_info` must report at least 2.11.0. Record all four fix dispositions in the exact runtime review. Recheck newer Expat, OpenSSL, Alpine, Go, go2rtc and FFmpeg evidence before starting a full image qualification. Preserve the bounded application XML checks and shared go2rtc correction.
