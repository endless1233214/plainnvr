# Pion and Expr exact-image review, Docker 0.1.9

The shipped go2rtc binary in runtime-binaries.txt is SHA-256 7e78c0139c91b451f7632704fc8121ac745018a7ecc2cca31057a065bdde6ce8. Its embedded Go build information in candidate-versions.txt reports Pion WebRTC 4.2.29, RTP 1.10.6 and Expr 1.18.1. The same file records binary-mode govulncheck with no vulnerabilities.

[Pion WebRTC GHSA-9pr8-85xc-qhv7](https://github.com/pion/webrtc/security/advisories/GHSA-9pr8-85xc-qhv7) lists 4.2.28 as first patched. The shipped 4.2.29 is outside the affected range and includes the fix. [Pion RTP 1.10.6](https://github.com/pion/rtp/releases/tag/v1.10.6) includes the reviewed AV1 reassembly, RTP padding and H.264 panic corrections; no separate advisory ID for these changes was established in this review. [Expr GHSA-cfpf-hrx2-8rv6](https://github.com/advisories/GHSA-cfpf-hrx2-8rv6) lists 1.17.7 as first patched; the shipped 1.18.1 is outside its affected range.
