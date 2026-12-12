# Pinned go2rtc 1.9.14 MJPEG correction

The authenticated v1.9.14 source archive remains pinned at SHA-256
`e3d59e553dfd0085889a2956281cfc0fd78bb7b4d6269d1c90c217d2ffcf2c7b`.
`mjpeg-fragment-bounds.patch` has SHA-256
`9cc2082135987d247ba57d0e1556564ef0221f519a8a8a7c104fed681a0bb4af`.
The patch addresses [upstream issue #2846](https://github.com/AlexxIT/go2rtc/issues/2846)
without changing go2rtc or Go dependency versions. It drops a consumer's
initial nonzero fragment offset, checks short JPEG and quantization headers,
requires contiguous fragments from one frame, caps incomplete frames at 16 MiB,
and resumes on the next frame start. The paired Go regressions exercise those
boundaries and valid single and fragmented frames.

The patch does not explain the separate H.264 relay interruption in PlainNVR
issue #68. Keep that incident open and monitor the upstream MJPEG issue for an
official correction that can replace the local patch after review.
