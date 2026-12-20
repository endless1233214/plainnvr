# BusyBox correction review — 20 December 2026

All 34 previously unresolved baseline findings have individual dispositions in [busybox-individual-review.tsv](busybox-individual-review.tsv). The earlier six installer-only exclusions are reused. No frozen revision has been cleared or changed.

Twenty-seven baseline findings have production backports built and qualified for ordinary compatibility; five retain correction/integration holds, and two have narrowly scoped proposed exclusions. These are component assessments, not release approval. Independent technical source review preceded one isolated one-CPU/2GiB unsigned build. Exact runtime and installer package pins are now prepared for the successor; frozen artifacts remain unchanged.

## Authenticated source and composition

[Signed Debian source indexes](busybox-component/authenticated-sources.json) bind exact baseline `1:1.37.0-6` (binary revision `+b9`) and maintained `1:1.38.0-3` source. Debian stable does not yet supply a complete corrected package. The backport preserves the existing applet set and Debian packaging.

Eight Debian patch routes cover awk, ash, netstat, archive listing and wget. Both archive listing files match the complete authenticated newer source, including the part preceding Debian's additional verbose-list patch. Ash adaptations change patch context only.

The current [maintainer repository](https://github.com/vda-linux/busybox_mirror) supplies later DHCP, dpkg, passwd/group, volume-probe and archive-link corrections. The historical `mirror/busybox` default branch is stale; current history was read from the maintainer repository. Individual production patches are bound to immutable commits and download hashes, distinct from signed Debian archive authentication.

Maintained Alpine 3.23 source at `f6af83adcb64af9bf1f0cdb7f6955f17775e38d1` supplies FTP-resume and tar TOCTOU corrections. Exact download hashes match that APKBUILD. The tar TOCTOU finding, CVE-2026-140044, is an additional delta; it is not silently counted among the 34 baseline rows.

The consolidated production patch SHA-256 is `a391e72abebba7fc2a3ff50dd622b911e6a858d427a4d60e386e3c7061de4bb8`. It changes 27 files. The only intended configuration addition enables archive path protection in all Debian flavors; no applet is removed. The recipe and source/patch/postimage locks are under `appliance/debian/security-backports/`.

Independent review found and corrected two composition problems before building: an imported intermediate dpkg parser read a cursor before initialization (resolved with the maintained immediate follow-up plus explicit initialization), and relocated DHCP checks omitted physical-header availability checks (retained before accessing declared lengths, with complete-message checks afterward). All ten archive-helper calls/declarations were audited after its API rename.

DHCPv6 bounds checks are adapted to the older always-RENEW function without adding unrelated Rebind or `-m` behavior. The final upstream requested-address correction copies into the existing local address buffer. HFS changes retain upstream logic with context-only declaration adjustments. No defect reproductions were executed.

## Exact scope

[Feature bindings](busybox-component/feature-bindings.json) and [caller inventory](busybox-component/config-callers.json) retain exact evidence:

- Root binary SHA-256 `b8744863758c9e192ecc6aa758699b3ee865bf1df3727f7f6eff12021ea51ca3`.
- Both installer binaries SHA-256 `72d6b65258228562913742cf6b37c20995549d92b39dafc3dcedecacadd52e00`.
- Installer VOLUMEID, CPIO/RPM/RPM2CPIO, DPKG/DPKG_DEB and TLS are disabled. The shared ar subarchive link-flush path for CVE-2026-90954 is specifically guarded by DPKG/DPKG_DEB, so an enabled ar applet does not make that branch available.
- Root internal passwd/group parsing is disabled; actual ELF imports use glibc. Installer internal parsing remains in scope.
- Both binaries are mode 0755; the root binary has no file capability. The non-root setuid mount-policy scenario lacks its shipped privilege transition. Reopen if privileges change.
- The TLS-server entry point described by CVE-2026-88830 is absent from source 1.37. Server support was introduced in 1.38. This is not an assessment of cryptographic algorithms or a blanket client-TLS exclusion.

The root initramfs hook explicitly copies BusyBox. Installer scripts use mount, awk and ash, and both flavors compile DHCP clients. Missing normal application calls are not treated as blanket exclusions for available tools.

## Remaining correction holds

| Finding | Concrete remaining work |
|---|---|
| CVE-2018-1000500 | OpenSSL helper verifies certificates, but internal TLS fallback/FTPS remain. Maintained Alpine verified-TLS helper exists; Debian packaging and boot-initramfs integration remain unqualified. |
| CVE-2026-124737 | TFTP custom-block fallback has no qualified maintained correction in the inspected history. |
| CVE-2026-124744 | Root CPIO hardlink-target correction remains unproven; installer CPIO/RPM paths are absent. |
| CVE-2026-124746 | Root volume-buffer arithmetic remains unresolved. Later small-device compatibility changes did not establish a correction and were excluded from the proposed patch. |
| CVE-2026-90954 | Root dpkg-deb per-member deferred-link handling remains unresolved; the installer branch is compiled out. |

CVE-2026-88830 and CVE-2026-88838 retain the narrow applicability conditions above and vendor-open status. No risk acceptance is recorded. No official signing, publication or production testing occurred.

## Exact component qualification

Version `1:1.37.0-6+plainnvr1` produced these unsigned packages:

| Package | SHA-256 |
|---|---|
| busybox amd64 deb | `d6df31e0248442202a1a2362c3f07c67f640038dd58888fbc4c17a01815d44b7` |
| busybox-udeb amd64 | `b84f14b42a08944716708ec25f82471c65380f55fe94590abb8030b7bddfd463` |
| busybox-static amd64 deb, qualified but not added to OS | `48a824c57a6f617331649a2570fad6e65020ef7dcf760b6d94e28adc3ab299ae` |

[Generated feature comparison](busybox-component/built-feature-delta.json) confirms the archive path-protection option is the only configuration change in all three flavors. Runtime applet inventory remains unchanged; runtime, installer and static builds expose 271, 115 and 272 applets respectively. The udeb retains its Debian 2.41 libc floor.

[Ordinary package tests](busybox-component/ordinary-results.json) passed 42 checks across the three variants: shell and awk behavior, archive listing/extraction and links, enabled CPIO, HTTP/FTP and resume, FAT/ROMFS identification, dpkg installation/removal/status preservation, and exact identities. Six additional [DHCP cases](busybox-component/dhcp-results.json) passed normal IPv4/IPv6 lease acquisition and explicit renewal across all three variants in a networkless container with separate private server/client network namespaces. A first fixture with both veth endpoints in the same namespace failed renewal; that receipt is preserved. Correcting the topology required no runtime change or rebuild.

Archive compatibility is explicit: ordinary regular-file extraction through an internal symlink directory and hardlinks to symlinks pass. A hardlink destination traversing a symlink directory is now refused. HFS was source-reviewed and compiled, but no HFS filesystem fixture was executed. No malformed-input, vulnerability reproduction, stress or cryptographic tests were performed.

The [disposable QEMU installation receipt](busybox-component/vm-runtime-result.json) binds installed runtime binary `aeba7c838f4f7e0f555c8a0c24253accf5fbdc690b499bf6def668ea122f8852` and installer binary `27b37848be9bed6a116cbffe976872f1deba55ebb8ce059e57a4e0b3e184e20a`. The real initramfs hook copied that exact corrected runtime binary into a newly generated temporary initramfs. The package's normal trigger also regenerated the disposable VM boot initramfs; no boot configuration changed and no reboot was performed.

Only the BusyBox runtime package changed. Python, SQLite, ALSA, Chromium, libxml and XZ bytes remained unchanged. Managed coredump policy files still match the preceding qualification identities. Backend PID remained unchanged, both services stayed active, and [preservation checks](busybox-component/vm-preservation.json) retained all 739 earlier completed recordings, database/schema/settings/users and configuration; 746 completed recordings were present afterward with new segments produced. Private configuration and credential-derived fingerprints are omitted from public evidence.

The offline gate passed actual exact deb/udeb staging, uniqueness, metadata and hash checks. BusyBox is mandatory in both text and GTK initrd profiles; exact-version acceptance and missing/old-version rejection passed. The initial focused gate suite passed 16 tests; the three BusyBox cases were subsequently saved with the exact-package [gate receipt](busybox-component/gate-receipt.json). All disposable qualification containers were stopped.

The consolidated successor still requires exact root, boot-initramfs, GTK/text installer and offline package binding, boot/installation/upgrade qualification and reconciliation of the five remaining holds. Component source review is not the protected independent GitHub approval. Evidence file hashes are in [the component manifest](busybox-component/evidence-SHA256SUMS).
