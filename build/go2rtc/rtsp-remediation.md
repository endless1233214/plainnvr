# go2rtc 1.9.14 parser correction

`rtsp-message-bounds.patch` applies to the original 1.9.14 archive after its pinned SHA-256 verification. Both Docker and Debian native builds apply the same patch, test the shared parser and RTSP packages, and record the archive, patch, and executable hashes. Existing Go dependency locks stay in place.

The issue was documented in Frigate GHSA-4xp7-86rr-9758. Upstream commit `fef2b55cd188776fd9c36742db8097c68d2ac01d` added conversion error checks in the 1.10.0 development line. It does not enforce the body bounds. This local correction validates a single decimal Content-Length before allocation in both directions, limits the complete message head to 64 KiB, and limits the body to 4 MiB. These limits apply to text control messages, including for the existing shared parser callers. Interleaved media remains on the existing buffered path. LF, CRLF and the existing folded authentication header handling are preserved.

The test-only patch exercises both sides of the 64 KiB limit, LF and CRLF, fragmented reads, folded challenge headers, pipelined bytes, a fresh connection after an incomplete RTSP message, and normal Bubble and Multitrans handshakes. Both builds apply it after the production patch. The production patch checksum continues to identify the exact parser correction.

Test the pinned source with `go test -mod=readonly ./pkg/tcp ./pkg/rtsp ./pkg/bubble ./pkg/multitrans ./internal/rtsp ./internal/webrtc ./internal/hls ./pkg/webrtc`. Release qualification also covers ordinary camera negotiation and reconnect, multicast or unicast setup as supported by the fixtures, WebRTC, and recording/playback. Evaluate go2rtc 1.10.0 separately with broader integration coverage.

[Application advisory](https://github.com/blakeblackshear/frigate/security/advisories/GHSA-4xp7-86rr-9758) · [Upstream conversion checks](https://github.com/AlexxIT/go2rtc/commit/fef2b55cd188776fd9c36742db8097c68d2ac01d)