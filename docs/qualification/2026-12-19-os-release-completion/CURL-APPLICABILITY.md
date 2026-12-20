# Curl exact-component and consumer review

Reviewed 2026-12-20. `curl-disposition-supplement.tsv` retains one individual disposition for each of the **39 curl evidence-hold rows** in the expanded R26 ledger: nine component exclusions, 24 exclusions limited to reviewed consumer APIs/protocol paths, and six supported-worker exclusions with custom remote scope still held. These counts are not 39 fixes or whole-artifact clearances. The other 13 baseline curl rows and every historical ledger remain unchanged.

## Frozen identity and distribution scopes

The preserved read-only R26 build root contains `libcurl3t64-gnutls=8.14.1-2+deb13u7`. Its actual `libcurl-gnutls.so.4.8.0` hashes to `66e11cde15c921f44da4b27c7b815e29bc165696fa103c632121c8277841a713`. The existing five-scope join binds the same package version to root/installed; curl is absent from the offline pool and GTK/text installer package scopes. Those media exclusions do not cover arbitrary embedded copies or later added packages. Curl CLI is absent, but its library is present and explicitly reviewed.

A read-only `curl_version_info` query of the frozen library reported GnuTLS/3.8.9, feature mask `0x57bf479d`, **HTTP/2 and HTTP/3 enabled**, and 32 protocols including SSH, LDAP, RTMP and WebSockets. It is wrong to exclude these source findings merely because one protocol is not used by the web UI. OpenSSL-provider, wolfSSL and Schannel-specific curl implementations are absent from this exact backend; unrelated OpenSSL libraries elsewhere do not change curl's chosen backend.

## Concrete callers and inputs

Read-only ELF inspection found these direct consumers:

| Component | SHA-256 | Boundary |
| --- | --- | --- |
| `/usr/bin/rauc` | `a2a10e0a0c06f65a47f60f20d84e547598462651d49c0c3086ea3828433a4b3e` | Version `1.13-3+deb13u1+plainnvr1`; normal worker passes local verified bundle; remote APIs remain compiled. |
| `libcfitsio.so.10.0.0` | `ddadb7c4de64a5e21dcc2f34b9cce16371cfc506f9b55db9f4e3c8a9399bd99a` | Version 4.6.2-2; curl driver handles HTTPS/FTPS, separate from its other network implementations. |
| `libindidriver.so.1.9.9` (indirect) | `17a90bbfb5d7e5d1ba9b351400a40b70f795a802c0aa96e7e4ef8d16c612df8d` | Links CFITSIO; not proof of a supported NVR FITS network path. |
| `/usr/bin/indi_dsi_ccd` (indirect) | `790c5d126467f63b8196200b5cff324701c2b35bc83789ebd1c2c68c58723cab` | Shipped indi-dsi 0.4+20221223123028-2; links libindidriver. No packaged systemd/udev startup reference found. |

This inventory does not enumerate all potential dlopen clients. INDI/CFITSIO custom execution is not declared absent merely because no startup reference was found. No physical astronomy/camera device was accessed.

Exact Debian curl, CFITSIO and RAUC source inputs were checked against the previously authenticated trixie Sources index and its retained InRelease SHA-256/length binding. The local RAUC source patch and actual patched binary/policy marker were inspected. Source and receipt hashes are in `curl-applicability-evidence.json`. RAUC/CFITSIO option inspection covers their production source files and Debian patches; no crafted network responses or vulnerability tests were run.

The supported updater uses Python urllib with approved HTTPS hosts/redirect checks, downloads a bounded file, verifies its identity and calls RAUC with `/persist/system/update/download.raucb`. Frozen manager/worker/slot source identities were measured, not inferred from current main. The generated installed RAUC configuration has no remote URL, client certificate or proxy fields. The unconfigured build root itself has no `/etc/rauc`: installation generates that file. Existing upgraded/custom configurations are not assumed identical.

The existing RAUC patch rejects SFTP/SCP bundle access and makes its D-Bus service root-only. It **does not disable all remote updates**. Remote streaming supports HTTP/HTTPS/TFTP/FTP/FTPS, follows HTTP/HTTPS redirects, sets `NETRC_OPTIONAL` and `HTTPPROXYTUNNEL`, accepts configured client-certificate paths and consumes/logs `CURLINFO_EFFECTIVE_URL`. A root/admin invocation is still a real path receiving remote input; privileges alone are not an exclusion.

CFITSIO's curl path creates a fresh easy handle, performs ordinary download/retry operations and then cleans it up. It does not configure the cookie engine, HSTS, early-data/pinning, stream dependencies, HTTP authentication selection, MIME trees or pause callbacks covered by the individual API exclusions. Its code also contains a peer/host-verification relaxation fallback unless `CFITSIO_VERIFY_HTTPS` is set to T/t. That separate limitation is retained for native/custom FITS input review; it is not accepted, tested against an untrusted server or carried over as a guarantee of secure transport. No supported PlainNVR web/API FITS input has been identified.

## Individual disposition boundaries

Nine entries concern implementations not shipped in this libcurl or CLI-only output handling: CVE-2026-111878, -111952, -80229 (OpenSSL provider); -115528, -82208, -87866 (wolfSSL); -124335 (Schannel); -111951 and -92390 (curl CLI). This is component matching and secure integration review, not cryptographic weakness research.

The 24 reviewed-consumer exclusions each name the missing API or constrained protocol in the TSV. They preserve enabled library features and require reopening for changed callers, options, preserved custom configurations or independently loaded libraries. They do not claim the Debian source package is fixed. In particular CVE-2026-9545 is excluded on absent early-data option use in these consumers, **not** absent HTTP/3.

Six rows remain explicitly held for custom remote scope:

- **CVE-2026-111950:** cross-protocol session reuse. Upstream lists 8.14.1 in the affected range; a contradictory fixed-commit tag annotation in the Debian page is not used as clearance.
- **CVE-2026-111954:** redirect/request lifecycle; remote and retry paths are not broadly cleared.
- **CVE-2026-86414:** proxy CONNECT with credentials; RAUC explicitly enables tunneling.
- **CVE-2026-8926:** netrc identity; preserved root home/configuration requires review.
- **CVE-2026-8932:** changed client-certificate settings and connection reuse in custom configurations.
- **CVE-2026-94266:** effective-URL information consumption/logging is concretely present in RAUC remote streaming.

The staged-local-worker path is excluded for these six because it does not initiate libcurl network transfer. No approval of broader remote scope follows.

## Correction availability and remaining action

The current [Debian curl source tracker](https://security-tracker.debian.org/tracker/source-package/curl) and [trixie package page](https://packages.debian.org/trixie/libcurl3t64-gnutls) still report 8.14.1-2+deb13u7; a supported stable correction was not found in this check. [Trixie backports](https://packages.debian.org/trixie-backports/libcurl3t64-gnutls) advertises 8.23.0-2~bpo13+1 for AMD64 and a transition to libcurl4-gnutls. That package is not qualified here and does not by version alone resolve December findings fixed in 8.24.0. Do not substitute sid binaries into this candidate.

Upstream documents maintained 8.14.4/8.16.3/8.20.3 branch corrections for several December advisories, including [CVE-2026-111950](https://curl.se/docs/CVE-2026-111950.html) and [CVE-2026-124333](https://curl.se/docs/CVE-2026-124333.html). These provide a possible source-correction route, not an authenticated/qualified replacement Debian binary. If broad remote RAUC/FITS support must be retained, review appropriate production corrections and ABI/features before preparing one consolidated replacement. Alternatively, a reviewed explicit supported-input boundary must be evidenced across upgraded configurations; this assessment does not silently narrow that policy or accept risk.

No packages, frozen artifact bytes, VM state, active package locks, existing ledgers or release controls were changed. Current source review must be bound again to final successor package bytes and configurations. No owner or independent approval is represented.
