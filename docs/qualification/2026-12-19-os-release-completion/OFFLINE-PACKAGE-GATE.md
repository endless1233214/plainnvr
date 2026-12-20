# Offline package identity and uniqueness gate

The successor ISO build now verifies both the shared security lock and the Chromium lock against the completed `binary/pool` and `binary/pool-udeb` trees. This replaces the Chromium-only uniqueness check; existing staged-package comparisons remain in place.

The gate reads actual dpkg metadata for every archive, requires each pinned package exactly once in its proper pool and format, checks its exact version, canonical filename and SHA-256, and permits only amd64 or architecture-all packages. The existing immutable four-column lock digest binds the exact Architecture metadata as well as the archive bytes. Renamed duplicates cannot evade the metadata scan. Missing, old, duplicated, misplaced, malformed or modified packages fail closed. No package is deleted and no finding is suppressed.

Validation used disposable tiny valid dpkg archives only. All 10 tests passed under WSL Python 3.12: valid amd64/all/udeb with an epoch; an old extra archive retained after rejection; duplicate archives in another directory; renamed duplicate; missing archive; changed payload with otherwise valid metadata; wrong architecture; wrong Package metadata; misplaced udeb; duplicate lock row. Both shell scripts passed `sh -n`; `git diff --check` passed.

Receipt: `offline-package-gate-tests.txt`, SHA-256 `2917ef3af7a07efe4043d1aebb3c2cbb98822f5630a63ba854e107dae62aeede`.

The parent independently reviewed the implementation and repeated the ten focused
ordinary package-identity fixtures: all passed in 1.808 seconds. The separate
receipt is `offline-package-gate-independent-tests.txt`. No functional OS tests
were repeated for this source review.

This is build-gate regression evidence, not a successor ISO qualification. No OS build, package lock change, signing, firmware operation or production access was performed for this test.
