# PlainNVR OS 0.2.4 revision 26 GRUB review draft

**Held for independent review. No risk accepted.** This technical assessment covers the listed candidate only. It does not authorize official signing. Replace the test-envelope identity and repeat the exact binding check before any official release decision.

| Identity | Git commit or SHA-256 |
|---|---|
| Source | `bef1166b971c6efe884436effaed06125235b0eb` |
| Installer | `sha256:eb64f7226241eedf0bac6669f6a13c12b414922c5a7086f9040227ce05b83465` |
| Disposable CI verity bundle | `sha256:28065f47c1d14c3d332fc0bc33c3fbbc85509fba8791f12c9784bd3658d27d55` |
| Root filesystem archive | `81b858404c82fce1951cae3590ed62d170039eb02cbfd9544552338f4bd2472a` |
| Installer bootx64.efi | `e103c5d02657879f141b086ed703584d28bb9e2721b423333be085ee1b4d397b` |
| Installer grubx64.efi | `2e779e683969feb7bc2c37ac1f6b0dd3472bad0106798f291383b59ffd5a6f63` |
| 0.2.3 VM both EFI paths before upgrade and after recovery | `00ad5d3a9419b573f06ead75a110c46d42bb658ea6ce3c5bd5fd1a1c9b14ed75` |

The clean VM primary and fallback EFI files both hash to `08fc8325103c77a58999b5778105d669428a66163814d235927338a6aea86b05`. sbverify found no signature table. The VM does not qualify enforced Secure Boot. SPL loaded with a key verification warning. The root has no DKMS private key. The upgraded VM retained both EFI hashes in trial B and after recovery. All measured EFI and module files matched the baseline through trial and recovery. Slot payloads, grub.cfg and grubenv are mutable and outside this equality check. No production bytes were inspected.

The installer also carries 251 separate EFI modules, including luks.mod and luks2.mod. The theme file sets console colors only. The predecessor uses fat, fshelp and part_gpt. Treat every loadable reader as in scope regardless of embedding. Verify fresh images independently. Embedded module absence alone cannot establish exclusion.

[Debian trixie GRUB](https://security-tracker.debian.org/tracker/source-package/grub2) remains at 2.12-9+deb13u4. No supported signed replacement was found in the authenticated security indexes. Do not interchange a locally patched EFI executable with the Debian-signed one. Neither the signature nor the RAUC envelope corrects these loader defects.

## Scope and controls for each row

* **Installer** — Verify the ISO against an independently authenticated digest before writing it. Read back the media, maintain physical custody, remove other untrusted media, avoid network boot and retire the USB after use. A valid signed loader alone does not authenticate every support file, filesystem or firmware input. If integrity or custody fails, stop.
* **Installed boot** — The fresh installation runs grub-install for PC and EFI, including removable fallback. A rootfs update refreshes slot kernels, initrds and control files and retains the installed EFI executables and module set. Compare the actual ESP before any deployment. A/B rollback cannot repair shared ESP compromise. The disposable guest is not evidence of the physical appliance's bytes.
* **Secure Boot** — Keep the existing firmware configuration. No new enablement requirement. The installer signature check does not qualify installed Secure Boot. With enforcement off, a physical or ESP writer can already replace early boot code. Even under enforcement, mutable support data can reach signed code. Preserve existing RAUC trust and recovery media.
* **Monitoring** — Recheck Debian grub2, grub-efi-amd64-signed, shim, upstream GRUB and firmware revocations before signing and publication and weekly while affected. Reopen immediately on a new fix, reachable path, exploitation report, boot changes or lost media custody. Stop distribution on a failed control. Requalify corrected signed media, installed boot and rollback separately.

## Review routing

Ten individual decisions would be needed if proceeding with these conditional exposures. They cover CVE-2026-136524, CVE-2026-138643, CVE-2026-138623, CVE-2026-138620, CVE-2026-136678, CVE-2026-128422, CVE-2026-128421, CVE-2026-128419, CVE-2026-128418 and CVE-2026-112817. Media controls reduce exposure without fixing the parser or enforcing integrity of mutable inputs. This conservative recommendation includes optional themes and volume discovery. No demonstrated exploitation is claimed. The other eight rows propose seven configuration exclusions and one architecture exclusion. Reclassify any failed exclusion before requesting an owner decision. The machine-readable records in candidate-workbook.json are unsigned proposals outside the protected decisions tree.

For [CVE-2024-56738](https://security-tracker.debian.org/tracker/CVE-2024-56738), authenticated trixie Sources.xz identified grub2 2.12-9+deb13u4. Verified SHA-256 of the dsc, upstream tar and Debian patch tar against the signed index chain, then applied the series without fuzz. The dsc hash is `157c784912981f24499c917b2a25b6aecb9487065156efbcae97f58798e97f36`. The comparison in grub-core/lib/crypto.c counts differing bytes. Calls are in commands/password_pbkdf2.c, password.c, legacycfg.c, hashsum.c and fs/zfs/zfscrypt.c. Neither inspected installed ESP menu nor the seven installer GRUB configs select these secret-bearing operations. The Debian Installer theme=dark kernel option does not activate a GRUB viewport theme. There is no claim that compiled comparisons are constant time.

## Individual technical recommendations

The installer column uses parsed EFI embedded modules. Optional installed modules can be loaded from disk even if not embedded. The installed column assumes the generated local FAT/GPT, console, two-slot Linux boot path. Alternate paths need a new assessment. Each conditional row needs an individual decision if confirmed applicable. Exclusions require independent validation. No group waiver.

| Advisory | Installer input and residual impact | Installed exposure and proposed disposition |
|---|---|---|
| CVE-2026-136524 | Mutable command lists can corrupt dynamic command removal and compromise early boot. | Support files on the ESP remain mutable. Treat as affected and unpatched on both paths. Conditional review required. |
| CVE-2026-138643 | Embedded btrfs can traverse hostile trees, exhausting resources or corrupting heap memory. | No configured Btrfs boot. Alternate media discovery remains possible. Conditional review for exposed readers. |
| CVE-2026-138623 | Embedded zfs can misread ZAP lengths and overwrite heap memory. | ZFS data storage is distinct from boot. Conditional review for foreign pool discovery. |
| CVE-2026-138620 | Embedded gfxmenu can process negative dimensions in an altered theme and corrupt memory. | Console menu has no viewport theme. Conditional review if mutable themes or alternate graphics paths remain loadable. |
| CVE-2026-136678 | Embedded xfs can trust invalid directory offsets on hostile media. | Local boot does not require XFS. Conditional review for probing other disks. |
| CVE-2026-128422 | Embedded xzio can process malformed XZ streams with stale decoder state and corrupt heap memory. | Local file selection reduces exposure but does not authenticate compressed support data. Conditional review. |
| CVE-2026-128421 | Embedded zfs can overflow a gang block destination through excessive child sizes. | No ZFS boot. Conditional review for alternate pool access. |
| CVE-2026-128419 | Embedded zfs can copy a physical block larger than the logical allocation. | No ZFS boot. Conditional review for alternate pool access. |
| CVE-2026-128418 | Embedded btrfs can read beyond malformed inline extents. | No Btrfs boot. Conditional review for removable media or additional disks. |
| CVE-2026-115872 | Crafted LUKS1 key material can corrupt memory during unlock. No embedded luks module. | No GRUB unlock. Propose path exclusion only while cryptomount remains unused. |
| CVE-2026-113747 | Embedded net can mishandle IPv4 fragment lifetimes. | No network boot. Exclude configured local path only. Reopen if firmware or menu initializes networking. |
| CVE-2026-112817 | Embedded hfsplus can overrun a buffer reading compressed resources. | No HFS+ boot. Conditional review for alternate volume access. |
| CVE-2026-112713 | ARM64 Xen image arithmetic. AMD64 EFI and PC targets cannot execute that loader. | Architecture exclusion on both paths. |
| CVE-2026-103945 | Embedded net can queue out-of-window TCP data, exhausting memory. | No boot TCP session. Propose path exclusion while boot remains offline. |
| CVE-2026-92728 | Embedded net can overrun the address array parsing DNS replies. | No boot DNS lookup. Propose exclusion while no names are resolved by GRUB. |
| CVE-2026-13017 | Crafted LUKS2 key sizes can corrupt memory during unlock. No embedded luks2 module. | No encrypted boot unlock. Propose path exclusion. Reopen for cryptomount. |
| CVE-2025-4382 | TPM-assisted LUKS unlock can expose key material. Presence of tpm alone does not set up automatic decryption. | No TPM-bound boot volume unlock. Propose configuration exclusion. |
| CVE-2024-56738 | Nonconstant cryptographic comparison can expose timing information. Embedded crypto code warrants checking secret-dependent comparisons. | No GRUB password or disk unlock in the menu. Propose exclusion for the reviewed menus only. Reopen for passwords, legacy authentication, secret digests or encrypted ZFS boot. |

Advisory references are the [Debian tracker](https://security-tracker.debian.org/tracker/source-package/grub2) and the archived CVE records or corresponding Red Hat Bugzilla summaries in the evidence directory. This is a reachability assessment without exploit testing. A separate GitHub reviewer must approve the exact draft on the reviewed PR head before conditional owner decisions. Preserve a separate decision and evidence digest for each applicable advisory under the existing verifier.
