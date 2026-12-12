# OS security delta: Chromium and RAUC curl path

Revision 20 and its qualified artifacts remain frozen. Revision 21 incorporates the staged Chromium and Go corrections with the narrow RAUC change below; its own exact artifacts require separate qualification.

## Chromium

The Debian Trixie security `InRelease` dated 2026-12-11 10:52:37 UTC verified with the Debian security archive signing keys. Its `main/binary-amd64/Packages.xz` matches the signed SHA-256 `83d64f9d67fdae0c2a7c53a097d9538450a1c63929f27b5f6a28441538afd49b`. It provides `chromium`, `chromium-common` and `chromium-sandbox` at `156.0.8078.149-1~deb13u1`. The authenticated `chromium-common` changelog lists all 25 Chromium entries tracked for revision 20, including the 22 applicable to the Linux kiosk. The three `.deb` checksums are in `chromium-security.lock`; their package identity, version, architecture and hashes were checked against the signed index.

The revision 21 installer build downloads only those locked packages from authenticated `trixie-security` metadata, stages them for both the live root and offline pool, verifies that the installed root and squashfs use the locked versions, and rejects duplicate offline versions. The RAUC payload checks the same installed package lock.

The original signed index, package files, changelog and checksums are archived at `PlainNVR-qualification-owner-review/post-consolidation-2026-12-10/os/chromium-security-2026-12-11` on the private NAS.

## curl

The exact revision 20 installed root contains `libcurl3t64-gnutls:amd64 8.14.1-2+deb13u7`; the curl command-line package is absent. The only direct ELF imports in the preserved installed-root inventory are RAUC and libcfitsio. The signed Trixie security index still has no newer curl package, and [Debian's tracker](https://security-tracker.debian.org/tracker/source-package/curl) lists the relevant Trixie findings as vulnerable. No package is labelled patched merely because a calling feature is unavailable.

The authenticated Debian RAUC 1.13-3+deb13u1 source uses streaming mode. Its `src/nbd.c` permits only HTTP/HTTPS redirects. Its remote-bundle scheme list also accepts SFTP, while the shipped libcurl uses libssh2. The source also installs a D-Bus policy permitting ordinary local processes to call the update service. The signed Trixie source files are pinned by `rauc-source.lock`. The local `1.13-3+deb13u1+plainnvr1` package changes the shared bundle check used by CLI and D-Bus to reject SFTP and SCP, constrains the streaming curl handle's initial protocol, and limits D-Bus service calls to root. PlainNVR's supported update worker passes verified local bundles as root. The installed package bytes and D-Bus policy are pinned and checked in the ISO and RAUC payload.

The corrected RAUC package blocks the affected transfer path for PlainNVR. It does **not** fix [CVE-2026-111482](https://curl.se/docs/CVE-2026-111482.html) in the installed libcurl. Retain that distinction in scanner dispositions, watch for Debian's supported point-release correction, and replace the local RAUC package only after checking policy and update behavior. The prior Debian package, local correction, package build logs and disposable D-Bus/protocol tests remain in the qualification evidence.

The other five previously tracked findings have no demonstrated PlainNVR path in the exact calling code: [CVE-2026-111481](https://curl.se/docs/CVE-2026-111481.html) requires a persisted cookie jar; [CVE-2026-111950](https://curl.se/docs/CVE-2026-111950.html) requires cross-scheme TLS session reuse, while RAUC redirects only to HTTP/HTTPS and CFITSIO retries the same original HTTPS or FTPS scheme on each handle; [CVE-2026-111954](https://curl.se/docs/CVE-2026-111954.html) requires an upload followed by a failed redirect and handle reuse; [CVE-2026-124333](https://curl.se/docs/CVE-2026-124333.html) requires TLS early data with key pinning; and [CVE-2026-124334](https://curl.se/docs/CVE-2026-124334.html) requires an SCP upload. The RAUC and CFITSIO source used by Debian sets none of those options or upload paths. These are feature-exclusion dispositions for the supported appliance, not fixes to libcurl itself.

Preserve revision 20 evidence and the existing kernel, ksmbd, Wi-Fi, Expat, X.Org, OpenSSH and Pion corrections. The revision 21 exact-artifact matrix must verify installed and installer package inventories, local signed-bundle updates, unauthorized D-Bus rejection, boot, rollback and interrupted-update recovery.
