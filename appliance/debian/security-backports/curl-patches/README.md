# Eight curl corrections on Debian 8.14.1 u7

This production-only backport preserves the Debian source/package version base, public headers, configure options, features and ABI. It addresses eight individually tracked findings; it does not clear all curl advisories or remove the native/custom-input limitations in CURL-APPLICABILITY.md.

The combined patch SHA-256 is `4dcccd1d0a889d90951d53a5099882762932810cb600a5f1c623e3e3d8ea10eb`. It changes 19 private C/header files. Two separately locked FTP/TFTP production patches extend this to 21 files; the original six-fix patch and preliminary build are preserved. `preimages.sha256` binds the exact Debian u7 post-patch source; `postimages.sha256` binds all changed files after this composition. A fresh application to those preimages passes with fuzz zero and reproduces every postimage.

## Provenance and adaptation

Public upstream 8.24.0 was authenticated with a valid detached signature from `27EDEAF22F3ABCEB50DB9A125CC908FDB71E12C2`, using the upstream key supplied inside the already authenticated Debian curl source packaging. The earlier source archive and Debian patchset retain their original SHA-256 lock. The named corrective commits were also retained as production hunks, without security-test payloads.

The advertised 8.14.4 maintenance branch belongs to Rock-solid curl and is available exclusively to current commercial support customers. It was not downloaded or represented as a public source entitlement. The public current-development patches do not apply directly to u7 because internal APIs changed.

A closer vendor reference was authenticated independently: Ubuntu resolute-security `curl 8.18.0-1ubuntu2.9`. Its InRelease signature verifies with Ubuntu archive key `F6ECB3762474EDA9D21B7022871920D1991BC93C`; the signed Sources.xz record binds the exact Debian packaging archive. Only its reviewed production corrections were reused; no Ubuntu binary, build dependency or packaging transition was adopted. Archive/index hashes and original patch identities are recorded in the qualification JSONs.

| Finding | Production correction and older-source adaptation |
| --- | --- |
| CVE-2026-8926 | Ubuntu's minimal older-parser guard replaces the large upstream scanner rewrite. Retain original parser grammar/API and ordinary successful credential lookup; adapt `curlx_free` to existing `free`. |
| CVE-2026-8932 | Promote five existing client-configuration fields into the private primary configuration. Preserve clone/free/init, connection matching and session identity handling from the vendor backport; update field references for the Debian build; disabled Apple Secure Transport is unqualified (see below). Keep older string/allocation names and direct data->set assignments. No cryptographic algorithm changes. |
| CVE-2026-86414 | Keep proxy authentication processing specific to proxy responses. Apply vendor production changes to this version's separate HTTP/1 and HTTP/2 proxy files; newer unified/UDP implementation is absent. |
| CVE-2026-94266 | Add the upstream effective-URL result storage/accessor and complete init/reset/close cleanup. Adapt newer URL buffer-reference access to this version's existing char pointer and existing allocation helpers. |
| CVE-2026-111950 | Apply the vendor's scheme-qualified session identity after its client-configuration prerequisite. Retain the vendor cache-format marker; the cache namespace changes intentionally. |
| CVE-2026-111954 | Drop pending reader rewind state before starting a new transfer, using the existing Curl_client_reset API. |

The parent agent reviewed all 19 composed production-file hunks, older reader-reset semantics and field ownership/cleanup before authorizing isolated compilation. This is a technical agent review; it is not an independent human GitHub approval or protected release decision.

## Build and qualification scope

`../build-curl.sh` builds a fresh exact Debian u7 source extraction plus the three locked patches in an isolated scratch-backed Trixie AMD64 builder, one CPU. It retains Debian's two backend builds and packaging unchanged. Only the exact `libcurl3t64-gnutls` runtime package is proposed for this OS. Other build outputs, especially OpenSSL-flavour packages, are not release-cleared by the GnuTLS applicability assessment.

The full upstream suite contains vulnerability-reproduction/security tests outside this authorization, so the build uses the existing Debian nocheck profile. Qualification instead uses ordinary valid local HTTP/file/API/TLS operations, normal handle reuse and two valid disposable client identities. All TLS validation stays enabled; fixture CA/keys stay in fresh private scratch and never enter repository, evidence or production trust stores. No malformed input, deliberately broken peer or security-stress fixture is used.

The compiler must validate all moved-field references in both compiled backends. Exact package inspection must then compare versioned public exports, protocol/feature flags, shared dependencies and ordinary behavior before any package lock change. No previous frozen artifact is fixed by preparing this patch. Any runtime integration requires an exact successor and affected qualification.

The curl licence remains the permissive curl licence in the authenticated upstream COPYING and Debian copyright records. Existing copyright/licence texts are preserved. Maintenance ownership remains with this local backport until a supported Debian package supersedes it; a later +deb13u8 sorts after +deb13u7+plainnvr2.

The two additional corrections are CVE-2026-92387 (upstream `753735af87f5c30cb6f60a70342f8bc4bc5fd5db`, bounded pingpong processing per invocation) and CVE-2026-92389 (`63dd390fab905a239a97e2700532929343ebc4e9`, TFTP transfer-direction checks). They come from the same authenticated Ubuntu packaging. Only the former needs a context-only `size_t` to existing `ssize_t` adaptation; no changed production line was altered. Parent technical review confirmed ordinary scheduling and direction semantics. Fresh fuzz-zero composition reproduces all 21 recorded postimages. The consolidated package version is `8.14.1-2+deb13u7+plainnvr2`; preliminary six-fix `plainnvr1` is preserved and must not be selected for integration.

The complete baseline review covers 52 findings: 13 component exclusions, 31 reviewed-consumer exclusions and eight preserved custom-remote scopes requiring corrections. The nine additional IDs found in the current multi-release tracker table are already corrected by Debian trixie u4/u7 and are bound to exact authenticated Debian patch files in `curl-current-fixed-delta.json`. These are individual scoped dispositions, not blanket library clearance. Additional/native/dlopen consumers and administrator-preserved configuration remain explicitly outside reviewed consumer assumptions. CFITSIO's separate HTTPS-verification fallback remains documented, not silently accepted.
The retained source-reference audit found four older field references in Apple Secure Transport per copied backend tree. Both actual Debian configurations explicitly undefine USE_SECTRANSP, and all four occur inside that conditional section. They are not active compiled references for this Linux package. The Apple backend is not qualified by this backport; this source recipe must not be represented as a portable correction for it. The audit records this limitation instead of silently discarding the references.
