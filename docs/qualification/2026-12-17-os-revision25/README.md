# OS 0.2.4 revision 25 candidate, December 17 UTC

**Functional tests passed on disposable guests. Security and protected release gates remain open.** No production interaction, official signing, GRUB decision or OS publication. Revisions 23 and 24 remain frozen.

See [security reconciliation](SECURITY.md), [unsigned advisory proposals](grub-review.json) and [protected release prerequisites](RELEASE-GATES.md) for the current review.

## Candidate

Private evidence remains outside the repository. The 196-file evidence-sha256.json index hashes to `0b69b8708178bb428daf16fd531790e57d1e3b6b70348f1bfb61e369426d60ff`. The unmounted work.ext4 retains the disposable disks and build tree. Treat it as sensitive lab material. Use the artifacts subdirectory for the frozen import inputs.

| Item | Identity |
|---|---|
| Source commit | `5d219788ee555af9f5694eb816487beae3011892` |
| LF source.tar | `e1a9217282a6df4600aea73fb08cd74ed127fe2090642a58877530087979c439` |
| plainnvr-os-0.2.4-installer25-amd64.hybrid.iso | `476d273026edc2bb90cf8c5f460c88387c447739ac28164c09a7b5047cee0873` |
| plainnvr-os-0.2.4-amd64.CI-TEST.raucb | `ec3c18974d867e30b081fe267783c7c9a5e572dd050d530af9838e32a9c34223` |
| rootfs.tar.gz inside verity bundle | `c1e54c6e109e238cab707e6992d8e98f09c02e644ddcb33da5183f3b966c6546` |
| ci-test-public.pem | `e99d68aa1dc729d6ce5ac661b5b5f1a399284fdf6b9e8d6a0576adab2b0dd384` |
| ISO and RAUC package status | `dfdc6421a843a6cccbad75244405c7e7080262adb4b1ed6eb6cedab7361612c2` |

Native build and installer initrds used 522d3af. Only setup/storage.py, setup/server.py and a test changed before the final export. The ISO and bundle used the final setup files. Native inputs were unchanged. The local verifier change e647853 pins LF exports from revision 25 and preserves the earlier Windows conversion. All six import tests and local import of the four archived inputs passed. No protected CI or VM attestation is claimed. The disposable signer expires January 10, 2027 at 15:40:41 UTC.

## Qualification

* Debian container passed 64 appliance tests. Native build passed its dependency and media checks. The signed kernel image is 6.12.122-1. Both installer profiles and the live kernel agree. The five corrected installer packages are libc6-udeb, libdbus-1-3-udeb, dbus-udeb, libzstd1-udeb and wpasupplicant-udeb.
* Direct ISO extraction matched the live squashfs and both installer images. RAUC verified and extracted the CI envelope. The root archive matched byte for byte, including the factory certificate. Both roots passed 52 runtime file checks. App and static trees match the shared 0.1.11 source. The helper rejects redirects. SHA-256 pinning still depends on a trustworthy first fingerprint and independently verified replacement.
* A restricted-network UEFI VM installed from read-only USB onto an empty 100 GiB virtual disk. Graphical installer, standalone GParted display, boot without USB, pairing, new admin, default storage, health, Cage, Chromium and Xwayland xdpyinfo passed. Key-only SSH and SFTP worked. A diskless installer guest used the same text initrd and ISO with a serial console. Its installer SSH fingerprint matched before login to the network console.
* The installed ONVIF client used a synthetic SOAP camera for device, profile, stream URI, PTZ, preset enumeration and GotoPreset. WebRTC delivered 20 H.264 and 20 Opus RTP packets. The first seek test requested an excluded default encoder. Explicit rawvideo decoded 86,400 bytes after a one-second seek on the same H.264/AAC recording. HTTP range read matched 1,024 bytes at midpoint. Recording SHA-256 `828c667a7349eca389dd385a17d7df80f543b95554bfb0c58f79f4bcafca98d7`. See clean-media.log, clean-seek.log and clean-playback.log together. No physical Apple-client test.
* A separate overlay began at 0.2.3 A. Factory trust rejected the test signer. Only this guest's A slot used the test keyring. Initial login disconnected before dispatch. Confirmed idle and resumed normally. Restart after staging booted 0.2.4 B healthy with the factory certificate. Storage, runtime environment and A/B configuration hashes matched. A 12-second camera outage recovered HLS, increased finalized recording count from one to two and a forced relay kill recovered HLS under a new PID. The intermittent crash cause remains open.
* Manual rollback, deliberately failed health trial and reset during a D-Bus-confirmed inactive installation all returned to A. Camera configuration, SQLite integrity and recording SHA-256 `af5832ecc0c599a0044ccadb3b760aca0c3fc65310001b805c5b2621d9e7758c` passed throughout. The installed EFI executables were unchanged. The ESP menu updated B's root UUID. Rootfs update does write shared boot state. It does not repair a vulnerable loader.

## Security hold

[139 required technical rows](required-review.tsv) and the [GRUB draft](GRUB-OWNER-DECISION-DRAFT.md) are analysis only. No Docker decision carries over. The final [Debian tracker](https://security-tracker.debian.org/tracker/data/json) snapshot SHA-256 is `902febd8ed3fc88eacb8e27ed2b74e7c297a3f77dd7636956a1c0892370698d7`. GPG-verified security indexes dated 03:23:32 UTC showed unchanged versions. See security/final for the authoritative inventory, scan and review. Earlier files are intermediate.

| Scope | Records | Open | Undetermined | Below known trixie fix |
|---|---:|---:|---:|---:|
| Live and bundle root | 626 | 1218 | 7 | 0 |
| Clean installation | 627 | 1218 | 7 | 0 |
| Offline pool | 447 | 445 | 2 | 0 |
| GTK installer | 175 | 158 | 0 | 0 |
| Text installer | 99 | 99 | 0 | 0 |

Counts are overlapping source matches. Each installer has a generated debian-installer build identifier outside the package index. Package matches alone cannot prove exploitability or clearance. Finish independent triage against final/matches.tsv, including locally backported code. Zero below-fix rows does not clear open advisories.

* [Chromium](https://security-tracker.debian.org/tracker/source-package/chromium) 156.0.8078.149-1~deb13u1 remains exposed to CVE-2026-147895 in Loader and CVE-2026-147986, 148009 and 148081 in Paint if hostile HTML reaches the kiosk. Local entry points and sandboxing reduce exposure but do not enforce navigation isolation. Hold for a supported correction or substantiated path exclusion. CVE-2026-147884 is Windows-specific.
* [SQLite CVE-2026-152923](https://security-tracker.debian.org/tracker/CVE-2026-152923) remains unpatched with FTS5 enabled. Of 50 Python SQL call sites, 49 use literals and one iterates fixed migrations. No attacker SQL or ranked FTS5 callback was identified. Other dynamic consumers include NSS softokn, lastlog2 and wtmpdb. No matching SQL pattern surfaced in those binaries. Confirm supported scope independently, including database trust and any embedded copies. Reopen for untrusted database import, plugins or arbitrary SQL.
* The optional offline libxtst6-udeb 2:1.2.5-1 remains affected in code by [94286](https://security-tracker.debian.org/tracker/CVE-2026-94286) and [109088](https://security-tracker.debian.org/tracker/CVE-2026-109088). Both require RECORD client replies. Neither initrd includes it. All 284 udebs were checked. Direct clients at-spi2-registryd and libfakekey import XTEST only. Other XRecord strings were X11 diagnostic data or incidental. Confirm this exclusion again for new consumers. Runtime uses 1.2.6. The graphics comparison uses upstream versions against fixed source baselines and the tracked backport recipes, not a claim that stock trixie is fixed.
* CVE-2026-143060 remains a path exclusion with ksmbd blacklisted. Confirmed on the VM command lines and installer menus. CVE-2025-25468 attribution remains uncertain. Ticket 11415 differs from IAMF ticket 11416. Preserve the shared ledger's monitoring, restricted input profile and reopening conditions. Any OS decision requires its own artifact binding.
* Main CodeQL alerts 12–21 and 23 remain open. PR 83 analysis reports five new high path findings, CODEQL-24 through CODEQL-28. See SECURITY.md for the reviewed operations and remaining hold. No open Dependabot or secret alerts returned. The FFmpeg build uses the same measured component header as Docker and distinct native binaries. The Tapo and go2rtc hashes match the protected Docker evidence. See [shared ledger](../2026-12-16-shared-media-ledger.md).

## Release sequence

Keep signing on hold. Resolve non-GRUB findings first. Review the local branch and verifier, preserve candidate ancestry and import exact inputs on protected history. Require the trusted VM evidence signer and protected security review. Require a distinct GitHub review of the exact GRUB draft and separate owner decisions for each applicable unpatched advisory. Rebind any decision to actual official bytes as required. Do not assume test signatures qualify production. Official signing, publication and deployment are separate approvals.

The shortest eventual appliance path is a compatible official rootfs-only A/B update after the [backup and recovery preflight](../2026-12-15-os-maintenance/PRODUCTION-UPGRADE-PLAN.md), installed loader inventory and verified restore. No new installer is needed for that path. It does not require enabling Secure Boot. Do not expose the appliance to the CI signer.

Docker 0.1.11-amd64 was separately published by [run 49968511333](https://github.com/endless1233214/plainnvr/actions/runs/49968511333). Registry readback matched `sha256:a8b66e984138f29d6aabb945f6e890d0cef6c5d2b2720bd22a9993f526a67dad`. Latest remained `sha256:a459ac14e49d5e9c97108611bda6b34af29f62bc646ddbc6e46f4ea37d2f72ac`. Unsuffixed 0.1.11 stayed absent. No catalog submission.
