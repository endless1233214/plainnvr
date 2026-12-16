# Draft for independent review — outstanding GRUB advisories

**No decision has been made.** This template is not risk acceptance or approval to sign, publish or deploy. The withdrawn revision 23 decision remains withdrawn; its ISO, bundle and evidence remain frozen.

## Exact candidate identity

Fill these fields only from final immutable revision 24 bytes. Any changed byte invalidates the review.

| Field | Required value |
| --- | --- |
| OS version and installer revision | 0.2.4, installer revision 24 |
| Reviewed source commit | Pending final commit |
| Installer ISO SHA-256 | Pending exact build |
| Qualification RAUC SHA-256 and signing identity | Pending exact test bundle; production must never trust its test key |
| Official RAUC SHA-256 and signing identity | Pending separate signing approval |
| Installer EFI loader, modules, menu and signature hashes | Pending ISO extraction and signature inspection |
| Installed appliance loader | Direct `\\EFI\\PlainNVR\\grubx64.efi`; bytes and signature uninspected; Secure Boot disabled at read-only inventory |
| Independent reviewer, PR and draft SHA-256 | Pending real review of exact bytes |

## Advisory-by-advisory scope

[Debian's GRUB tracker](https://security-tracker.debian.org/tracker/source-package/grub2) currently marks Trixie `2.12-9+deb13u4` vulnerable to the IDs below. Package status alone does not prove an active exploit path in the installer or installed boot chain. Record a separate disposition and evidence for **each** ID. Only a confirmed applicable, unpatched finding may be proposed for conditional acceptance. A supported signed correction takes precedence.

| Advisory | Exact-artifact path to review | Disposition |
| --- | --- | --- |
| CVE-2026-136524 | Signed GRUB with alterable unsigned support files; installer and installed loader separately | Pending |
| CVE-2026-138643 | Filesystem prerequisite, FAT/ext4 configuration, modules and alternative media | Pending |
| CVE-2026-138623 | Filesystem prerequisite, FAT/ext4 configuration, modules and alternative media | Pending |
| CVE-2026-138620 | Graphics/theme viewport parser, shipped theme, console menu and embedded `gfxmenu` | Pending |
| CVE-2026-136678 | XFS parser, embedded/separate modules and supported media | Pending |
| CVE-2026-128422 | XZ decompression, embedded `xzio` and untrusted compressed files | Pending |
| CVE-2026-128421 | Upstream affected subsystem and loader/module reachability | Pending |
| CVE-2026-128419 | Upstream affected subsystem and loader/module reachability | Pending |
| CVE-2026-128418 | Upstream affected subsystem and loader/module reachability | Pending |
| CVE-2026-115872 | LUKS1 key recovery and configured boot path | Pending |
| CVE-2026-113747 | IPv4 fragment reassembly and any network boot path | Pending |
| CVE-2026-112817 | Upstream affected subsystem and loader/module reachability | Pending |
| CVE-2026-112713 | Upstream affected subsystem and loader/module reachability | Pending |
| CVE-2026-103945 | TCP receive queue and any network boot path | Pending |
| CVE-2026-92728 | DNS parser and any network boot path | Pending |
| CVE-2026-13017 | LUKS2 keyslot parser and configured boot path | Pending |
| CVE-2025-4382 | Upstream affected subsystem and loader/module reachability | Pending |
| CVE-2024-56738 | Upstream affected subsystem and loader/module reachability | Pending |

The frozen revision 23 [read-only inspection](GRUB-REV23-INSPECTION.md) found `xzio`, `gfxmenu` and `btrfs` names in its signed loader, though its active menu was console based. This guides the new inspection but cannot clear revision 24. Disabled Secure Boot does not make a GRUB parser defect harmless: boot compromise remains possible. A rootfs-payload RAUC update does not replace the ESP loader.

## Conditional risk and release controls

For each applicable unpatched ID, describe attacker prerequisites, boot stage, effects, mitigations and remaining exposure on the **exact ISO and bundle**. Controlled, checksum-verified installer media, physical access control and a normally unmounted, root-owned ESP reduce alteration opportunities; they do not correct a defect. Distinguish newly installed exposure from that of the existing 0.2.3 appliance, whose loader bytes are uninspected and whose firmware Secure Boot is disabled. Do not claim that the upgrade establishes a trusted firmware boot chain.

Preserve the appliance's current boot configuration during A/B upgrade. **Secure Boot enablement is not an upgrade prerequisite.** Do not install an unsigned GRUB replacement, enroll a disposable test key on production, bypass RAUC signatures, or replace the loader through an ostensibly rootfs-only update. The payload's ESP kernel/initramfs/menu writes need separate qualification and rollback evidence.

1. Inspect final installer, factory root, RAUC payload, loader/modules and signatures; verify package inventory and every advisory above. Resolve other applicable security findings independently.
2. Produce an evidence-indexed draft with final source commit, ISO and bundle digests, per-ID dispositions, installed-loader uncertainty, controls and stop conditions. Obtain a real independent review in a distinct PR on its final head and verify branch protection before relying on it.
3. Request a separate exact-artifact owner decision for **each** confirmed applicable unpatched GRUB ID. The owner may decline. The release verifier requires per-ID decisions and live independent-review proof; no decision files exist now.
4. Obtain separate later owner approvals for official signing, public publication and production deployment. Changed artifacts or a new applicable advisory require renewed assessment.

Until these steps finish, the GRUB findings remain outstanding and the release gate must fail. This draft records no residual-risk acceptance.
