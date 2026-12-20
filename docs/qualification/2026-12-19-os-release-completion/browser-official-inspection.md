# Independent official Chromium package inspection

Result: package provenance, identities, documented advisory coverage and sandbox
archive mode checks passed for official Debian `156.0.8078.159-1~deb13u1` AMD64.
This does not constitute browser runtime qualification, a reproducible-build claim,
protected security approval or permission to update the OS package lock.

The adjacent JSON records the measured hashes and archive metadata. The inspection
script is preserved at
`D:/PlainNVR-024-release-completion-2026-12-19/inspect-official-browser.py`.

Independent checks used the previously preserved revision 26 Debian archive
keyring, not merely the new intake's keyring. gpgv verified both Debian security
signatures. InRelease is dated 2026-12-20 09:04:01 UTC and valid through
2026-12-27 09:04:01 UTC. Its SHA-256 is
`0f039dcc937855374fe78153b7987864cb57bb55d203da23b18504e328b10e83`.
The uncompressed Packages file matches its SHA256-section entry exactly:
`ec8cd1a37c92c98d6958da07efbcf487437a70a73aea19ca34f24af5d9485d18`,
2,371,707 bytes. Revalidate freshness at the release gate.

All three actual .deb hashes and sizes match their indexed records; dpkg-deb control
identifies the expected package names, equal versions and AMD64 architecture:

| Package | SHA-256 |
| --- | --- |
| chromium | `b212668f037ca9f5ae8474bfc30c330cd39d81392bcaa5398de36010800eea40` |
| chromium-common | `7264f9917907ecb3494f75d4a1b854afe53e5c2727c39dcab7aefa1c8ab6e780` |
| chromium-sandbox | `eef7f98e2bb23d8615b922309e4fd508bdc048562ed03c596e70f9e8bf757612` |

The main executable hashes to
`f1095b76c1ccb0e86021b751d456295a130683c273bc48819021c454fc79d55d`.
The sandbox helper hashes to
`df25de1a557f1d038387c6ac8d1937490074121b59c809af07a50a7ba382e336`
and is root:root mode 04755 in the archive. Archive permissions do not demonstrate
that namespaces/seccomp or the helper function correctly after installation.
The helper hash matches prior measured evidence; the changed browser requires
fresh sandbox interaction testing.

The authenticated package's first changelog entry names all 18 currently reviewed
Chromium advisory IDs, with none missing. The JSON lists them individually and
records the decompressed changelog hash. This is vendor correction coverage;
it is not independent reproduction of the vendor's build or all security tests.
No binaries were installed or started during this inspection.

## Bundled SQLite boundary remains open

No SQLite-named archive members were found. That fact does not establish absence
of statically bundled SQLite or FTS code. Read-only inspection of the separately
authenticated .159 source tree already being compiled identifies SQLite 3.53.4,
revision `ba8c54c83337618a9f15dd368a267e46b672fc84`, as shipped/security-critical.
The source's common/Chromium configuration lists omit extension loading and do
not enable FTS5. Source-file hashes:

| File under third_party/sqlite | SHA-256 |
| --- | --- |
| README.chromium | `467d3cbbc8a95ce33dee0346e4ffa2d8adb8ce8dc603e0156b5f332657d73a7b` |
| sqlite_chromium_configuration_flags.gni | `c059705cfc1418784472f502d89bb0dda82cbc8611c753e373d4360aed82b43a` |
| sqlite_common_configuration_flags.gni | `9899c84d1a6a969b58c0731bdc2c1733fba52638d56b09d421a889bc1ca589ce` |

Before deriving an official-binary SQLite exclusion, bind the official trixie
source/patch set and actual build flags, including any alternate SQLite target.
These source clues are not automatically transferred from the local build to the
official binary. System SQLite and other consumers remain separate findings.

Remaining browser gates: actual Cage/Wayland startup and recovery, authentication,
CSP/navigation restrictions, media playback/MSE/WebRTC, installed sandbox behavior,
source/build reproducibility evidence and exact successor-artifact verification.
The existing local Chromium build was read only and remains untouched.
