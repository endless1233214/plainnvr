# Docker 0.1.8 CPython and Expat gate

Keep the existing Python base and exact runtime review pins absent until the official CPython 3.14.11 release and Docker Official Image are available. Confirm the final Alpine variant in the official library manifest and its Linux/amd64 manifest digest, verify the Python source release against Python.org authentication, and record the official image build recipe and Python, Alpine and Expat dependencies. Pin the applicable digest and source evidence. Verify CVE-2026-115557 and CVE-2026-114583 and review newer PSRT and Alpine advisories for the exact runtime.

The checked-in standalone Expat inventory carries four independent corrections:

| Advisory | Evidence to verify in final source |
| --- | --- |
| CVE-2026-139881 | Verify the secure-entropy read correction and whether CPython compiles the affected standalone code path. |
| CVE-2026-137992 | Verify the upstream correction using the commit and patch digest in `patches.lock`. |
| CVE-2026-141595 | Verify the upstream correction using the commit and patch digest in `patches.lock`. |
| CVE-2026-141596 | Verify the upstream correction using the commit and patch digest in `patches.lock`. |

Prefer the official runtime if its final vendored or system source demonstrates each fix. CPython's vendor tree can have different source layout. If the image is missing fixes, use `prepare.sh` with the signed Expat 2.11.0 release, detached signature and reviewed upstream key, build the resulting patched system library, and configure the verified final CPython source with `--with-system-expat`. Use the normal narrow-character build with general entities enabled. Check the generated Expat configuration and capture the resulting settings from the candidate Python process. Verify libexpat ABI dependencies and inspect the resulting dynamic linkage. Complete that image-specific wiring only after verifying the exact final upstream recipe. The helper authenticates and prepares the source without a Docker build.

Record `expat_provider` as `official` or `patched-system`. The latter permits baseline inventory of the official image while requiring the final application runtime to load the reviewed patched library. The preflight must record exact executable, shared libpython, pyexpat extension and linked Expat library hashes where applicable, and `pyexpat.version_info` must report at least 2.11.0. Record all four fix dispositions in the exact runtime review. Under both `base` and `candidate`, include `expat_build` with `xml_ge`, `xml_unicode` and `xml_char_bytes` from the loaded parser's feature list. The list contains a flag only when enabled, even when its associated value is zero. The candidate gate rejects the Expat version and build combination affected by CVE-2026-137951. Recheck newer Expat, OpenSSL, Alpine, Go, go2rtc and FFmpeg evidence before starting a full image qualification. Preserve the bounded application XML checks and shared go2rtc correction.

The qualification workflow inspects the exact saved Linux/amd64 image and runs binary-mode govulncheck against the same Go executables used by the container. Retain the image digest, binary hashes, application and media checks, exact-image Trivy report and independent component advisory review. Run ONVIF discovery and camera reconnect against disposable fixtures. Upgrade from the published image using copies of disposable database, configuration and recording volumes, then verify each survives using the candidate image.
