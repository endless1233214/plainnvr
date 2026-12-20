# Official Chromium source binding and reproducibility status

Verified official trixie-security source version `156.0.8078.159-1~deb13u1` against
the same independently verified InRelease as the binary intake. The source index
was copied from the existing authenticated APT lists before temporary build
cleanup. Its uncompressed SHA256-section entry matches exactly:
`9fab4fcbfed51f5ca6e02bd73ee71e8e58f8a3af18d3a0dd65ebb2902dc85966`,
7,968,554 bytes. Adjacent JSON records every source-file hash and packaging delta.

Only the small official .dsc and Debian tarball were downloaded. Both existing
upstream archives were reused and rehashed; their identities match the newly
authenticated stable source record:

| File | SHA-256 |
| --- | --- |
| official .dsc | `ffd8708c97ceb8871899aa11dfe322b71400e999564f80e930b96bfffdd8e563` |
| official debian.tar.xz | `50680c651b327a716b9df135b41fa28bb101484a338ab5be26fc8bf67d5ea93b` |
| reused orig.tar.xz | `669e554c97fea3caa129f78bc327971594884e7d50f172d41cca39e6532ce4d6` |
| reused orig-pre-gen.tar.xz | `ded612f277703cb9433bcfa429119e9fb8e4def29d0797c7b586fb3ee135a90f` |

Authentication here is the Debian archive InRelease → Sources → file hash chain;
it is not a new claim of local uploader-key verification for the .dsc signature.
No source or runtime package lock changed.

Compared with the previously authenticated sid .159 source packaging, all active
patch names, order and contents are identical. Eight packaging files differ:
changelog, control, rules, series and four inactive Rust/libxml patch files. There
are no active patches targeting SQLite. This preserves the earlier .159 source
correction review while binding the official stable source envelope. Packaging
differences are not described as byte-identical build inputs.

The official stable rules use the bundled SQLite default rather than adding a
system SQLite override. Consequently the already inspected .159 SQLite source,
version and common/Chromium flags are now bound to the official upstream source
and active patch set. The reviewed flags do not enable FTS5 and omit loadable
extensions. This is source/configuration evidence; actual official build metadata
and alternate-target checks remain necessary before declaring compiled-feature
exclusion for the official binary. System SQLite stays independently open.

## Reproducibility is not established

The [Debian reproducible-builds trixie AMD64 result](https://tests.reproducible-builds.org/debian/rb-pkg/trixie/amd64/chromium.html)
observed during this review reports `156.0.8078.79-1~deb13u1`, tested
2026-11-21, rather than the exact `.159` security package. Its success cannot be
transferred to this artifact. Exact-version searches did not yield an authenticated
matching buildinfo record; buildinfo.debian.net and buildd.debian.org pages were
not accessible through the web tool. That is an access limitation, not proof that
no record exists.

The active local build was neither restarted nor duplicated. It uses a local
package version and packaging adaptations, so even successful completion is not
automatically a byte-for-byte reproduction of the official package. Preserve its
results separately. Source provenance and official package authentication pass;
exact reproducibility remains unverified. No independent GitHub approval or
release-security clearance is recorded.

Intake/reproducer: `D:/PlainNVR-024-release-completion-2026-12-19/browser-official/`
and `bind-official-browser-source.py` in its parent directory.
