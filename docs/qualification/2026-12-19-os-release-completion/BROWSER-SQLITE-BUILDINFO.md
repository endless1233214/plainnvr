# Chromium .159 SQLite and exact build metadata follow-up

This extends, rather than replaces, the earlier official-source binding. No
runtime package lock, candidate, build or browser process was changed by this
review. No source compilation was started. `ninja -t commands chrome` was used
only to inspect the existing local command graph.

**Integration recommendation:** this inspection finds no concrete defect that
would prevent integrating the exact authenticated, functionally qualified
official `.159` package tuple into successor source. The remaining evidence
limits below are not a newly imposed approval gate or proof of a vulnerable
browser. Preserve them during the existing security reconciliation. Source
integration is distinct from candidate or release clearance. Do not interrupt
the original isolated source build or claim bit-identical reproduction.

## FTS5 feature evidence

The authenticated upstream `.159` source contains bundled SQLite **3.53.4**.
The normal `chromium_sqlite3` target compiles `sqlite3_shim.c`, which includes
the symbol-renaming header, shim fixups and the SQLite amalgamation. Neither
shim enables FTS5. The amalgamation defines `SQLITE_CORE` at line 26 and guards
the FTS5 implementation at lines 240788–268747 with
`!defined(SQLITE_CORE) || defined(SQLITE_ENABLE_FTS5)`.

The source common/Chromium configuration does not enable `SQLITE_ENABLE_FTS5`
and defines `SQLITE_OMIT_LOAD_EXTENSION`. Official stable Debian rules and the
active patch set were already inspected in the source-binding record: no system
SQLite override or SQLite-targeting active patch was present.

The existing local generated Chrome command graph contains **one** SQLite
compilation, for the normal `chromium_sqlite3` shim. The separate generated
`dev_sqlite3` target is not in that Chrome command graph. The actual local command
defines `SQLITE_OMIT_LOAD_EXTENSION` and does not define `SQLITE_ENABLE_FTS5`.
It also defines `SQLITE_OMIT_COMPILEOPTION_DIAGS`, so an assumed SQL
`compile_options` runtime query would not substitute for this inspection.
[The graph record](browser-sqlite-graph.json) preserves nine file hashes, the
command hash and all SQLite defines. This is positive conditional-compilation
evidence, not an inference from absent binary strings.

| Advisory | Bundled Chromium source/configuration assessment |
| --- | --- |
| [CVE-2026-152923](https://security-tracker.debian.org/tracker/CVE-2026-152923) | FTS5 path excluded by the reviewed configuration. |
| [CVE-2026-154739](https://security-tracker.debian.org/tracker/CVE-2026-154739) | FTS5 path excluded by the reviewed configuration. |
| [CVE-2026-154740](https://security-tracker.debian.org/tracker/CVE-2026-154740) | FTS5 path excluded by the reviewed configuration. |
| [CVE-2026-154741](https://security-tracker.debian.org/tracker/CVE-2026-154741) | FTS5 path excluded by the reviewed configuration. |
| [CVE-2026-154742](https://security-tracker.debian.org/tracker/CVE-2026-154742) | FTS5 path excluded by the reviewed configuration; general `SQLITE_SECURE_DELETE` alone does not enable FTS5. |

These are scoped source/configuration assessments. The generated graph belongs
to the local adapted build, not the official Debian builder. Final official-byte
compiled-feature disposition still needs the matching official build-command
evidence or equivalent authenticated maintainer/build attestation. No OS-wide
SQLite finding is cleared: system SQLite, NSS and other consumers remain separate.

## Exact-version buildinfo recovered

The [public exact AMD64 buildinfo](https://buildinfos.debian.net/buildinfo-pool/c/chromium/chromium_156.0.8078.159-1~deb13u1_amd64.buildinfo)
is available through ordinary HTTPS, despite the earlier web-tool access
limitation. A copy is [preserved here](browser-official-amd64.buildinfo).
Its SHA-256 is
`f564f3ab733be1691bb0ed883957ed849035ff128ebde9233a33139027f8580f`.
All three Chromium/common/sandbox SHA-256 values and lengths match the packages
already authenticated through Debian's signed archive indexes. Exact results
are in [the metadata record](browser-buildinfo-review.json).

The record provides exact dependency versions and environment, including
`DEB_BUILD_OPTIONS="parallel=6"`; it does not include the per-target GN/Ninja
compile commands. Matching artifact checksums are useful corroboration, but do
not authenticate every additional metadata claim.

The buildinfo signature names fingerprint
`9ADAF829431AB28D8443A36B4F0B7FEB938DEB37`. It is absent from the available archive
keyring and from all public developer, maintainer, nonupload and role keyrings
in `debian-keyring 2025.07.26`. That package was downloaded and extracted into
the evidence directory only; its hash was independently checked against a
signed trixie InRelease → Packages chain. It was not installed into any system.
The [verification record](browser-buildinfo-keyring-verification.json) preserves
the successful archive checks and the buildinfo `No public key` result.
The direct Debian keyserver lookup did not return this public key.

**The buildinfo signature remains unverified.** Neither a matching checksum nor
HTTPS retrieval is described as successful signer verification. No unverified
key was added to a trust store. Normal buildd page retrieval worked, but did not
produce a matching exact-version build log during this inspection.

Exact byte-for-byte reproducibility remains unestablished. The older `.79`
reproducible-build result cannot cover `.159`; obtaining a matching buildinfo
alone also does not demonstrate a successful independent rebuild. Remaining
evidence work is the legitimate buildd signer identity/verification and exact
official build commands. An actual matching rebuild would establish the
separate reproducibility property, but this review does not introduce such a
requirement for all vendor packages. This report records no risk acceptance,
independent GitHub approval or release-security clearance.
