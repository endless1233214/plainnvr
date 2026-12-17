# Draft for independent review — outstanding GRUB advisories

**No decision has been made.** This template is not risk acceptance or approval to sign, publish or deploy. The withdrawn revision 23 decision remains withdrawn; its ISO, bundle and evidence remain frozen.

## Exact candidate identity

These fields identify the built revision 24 candidate. Any changed byte invalidates the review. The test bundle is for disposable qualification only.

| Field | Required value |
| --- | --- |
| OS version and installer revision | 0.2.4, installer revision 24 |
| Reviewed artifact source commit | `3c21c3ddde1fb6644ffd56288a7644b0a07f4821` |
| Installer ISO SHA-256 | `c0d3be6c3c9b43e8febf701dbde6ad31feaf753623ebd8e0f9792934025dd69d` |
| Qualification RAUC SHA-256 and signing identity | `2b5a8aaa4fba10f881bbcfc2473527c4dd346de13aaec524c784c6ee2a4bfa5c`; disposable signer `/CN=PlainNVR revision 24 disposable VM signer/`, DER certificate SHA-256 `70ac404e3c1e462890a1ba0732f73433c0f286a03150fb651d3e8aecacb01d68`. Production must never trust its test key. |
| Official RAUC SHA-256 and signing identity | Pending separate signing approval |
| Installer EFI loader, modules, menu and signature hashes | ISO `/EFI/boot/grubx64.efi` SHA-256 `2e779e683969feb7bc2c37ac1f6b0dd3472bad0106798f291383b59ffd5a6f63`, identical to frozen revision 23; `sbverify --list` identifies Debian Secure Boot Signer 2022. `/EFI/boot/bootx64.efi` SHA-256 `e103c5d02657879f141b086ed703584d28bb9e2721b423333be085ee1b4d397b`; `sbverify --list` identifies Microsoft UEFI CA signatures. The signed GRUB's embedded `mods` section contains `xzio`, `gfxmenu`, `btrfs`, `normal`; the ISO also ships separate `xfs.mod` and `xzio.mod`. The active `config.cfg` selects `terminal_output console`; its sourced `theme.cfg` has color variables only. Full firmware trust-chain verification and advisory reachability remain pending. |
| Installed appliance loader | Direct `\\EFI\\PlainNVR\\grubx64.efi`; bytes and signature uninspected; Secure Boot disabled at read-only inventory |
| Independent reviewer, PR and draft SHA-256 | Pending real review of exact bytes |

## Advisory-by-advisory scope

[Debian's GRUB tracker](https://security-tracker.debian.org/tracker/source-package/grub2) currently marks Trixie `2.12-9+deb13u4` vulnerable to the IDs below. [The upstream GRUB 2.18 release notes](https://lore-kernel.gnuweeb.org/grub-devel/CA%2BtGYp7gf6t7hi9Mt=j5q-vQ20Bv%2B=6nE5uDp=PUrPtgyW9FXg@mail.gmail.com/T/) identify the affected subsystems for the 2026 set; this development release is **not** a supported, Debian signed correction for the candidate. Package status alone does not prove an active exploit path in the installer or installed boot chain. Record a separate disposition and evidence for **each** ID. Only a confirmed applicable, unpatched finding may be proposed for conditional acceptance. A supported signed correction takes precedence.

| Advisory | Exact-artifact path to review | Disposition |
| --- | --- | --- |
| CVE-2026-136524 | Signed GRUB with alterable unsigned support files; installer and installed loader separately | **Installer affected and unpatched** on the exact signed GRUB hash above; no acceptance. Installed loader applicability remains unverified until its bytes are inspected. Independent review pending. |
| CVE-2026-138643 | Crafted Btrfs tree traversal; `btrfs` is embedded in the signed installer GRUB even though FAT/ext4 is the configured boot path. Review alternate media. | Pending |
| CVE-2026-138623 | Crafted ZFS fat-ZAP metadata; the installer has no separate `zfs.mod` and does not boot ZFS. Confirm no ZFS reader is embedded or reached through installed media. | Pending |
| CVE-2026-138620 | Graphics/theme viewport parser, shipped theme, console menu and embedded `gfxmenu` | Pending |
| CVE-2026-136678 | XFS parser, embedded/separate modules and supported media | Pending |
| CVE-2026-128422 | XZ decompression, embedded `xzio` and untrusted compressed files | Pending |
| CVE-2026-128421 | Crafted ZFS gang child block pointers; verify absence of a reachable ZFS reader in the exact installer and installed loader. | Pending |
| CVE-2026-128419 | Crafted ZFS block pointer with physical size above logical size; verify the same ZFS reachability separately. | Pending |
| CVE-2026-128418 | Crafted Btrfs inline extent; `btrfs` is embedded in signed installer GRUB despite the FAT/ext4 configured path. | Pending |
| CVE-2026-115872 | LUKS1 key recovery and configured boot path | Pending |
| CVE-2026-113747 | IPv4 fragment reassembly and any network boot path | Pending |
| CVE-2026-112817 | Crafted HFS+ compressed resource chunk; inspect HFS+ module and any supported alternate-media path. | Pending |
| CVE-2026-112713 | ARM64 Xen loader size arithmetic; exact installer and appliance are AMD64. | Preliminary architecture exclusion for the AMD64 installer and appliance; independent compiled-image review pending. |
| CVE-2026-103945 | TCP receive queue and any network boot path | Pending |
| CVE-2026-92728 | DNS parser and any network boot path | Pending |
| CVE-2026-13017 | LUKS2 keyslot parser and configured boot path | Pending |
| CVE-2025-4382 | Upstream affected subsystem and loader/module reachability | Pending |
| CVE-2024-56738 | Upstream affected subsystem and loader/module reachability | Pending |

The revision 24 ISO carries the **same signed GRUB EFI binary hash** as frozen revision 23. Its active menu is console based, with no reference to the shipped external graphical theme; its signed loader still embeds `xzio`, `gfxmenu` and `btrfs`. The ISO has a separate `xfs.mod` but no separate `zfs.mod`. These exact observations narrow configured paths, but do not clear crafted-media or unsigned-config routes; the production appliance's installed loader bytes remain unknown. Disabled Secure Boot does not make a GRUB parser defect harmless: boot compromise remains possible. A rootfs-payload RAUC update does not replace the ESP loader.

## Conditional risk and release controls

For each applicable unpatched ID, describe attacker prerequisites, boot stage, effects, mitigations and remaining exposure on the **exact ISO and bundle**. Controlled, checksum-verified installer media, physical access control and a normally unmounted, root-owned ESP reduce alteration opportunities; they do not correct a defect. Distinguish newly installed exposure from that of the existing 0.2.3 appliance, whose loader bytes are uninspected and whose firmware Secure Boot is disabled. Do not claim that the upgrade establishes a trusted firmware boot chain.

Preserve the appliance's current boot configuration during A/B upgrade. **Secure Boot enablement is not an upgrade prerequisite.** Do not install an unsigned GRUB replacement, enroll a disposable test key on production, bypass RAUC signatures, or replace the loader through an ostensibly rootfs-only update. The payload's ESP kernel/initramfs/menu writes need separate qualification and rollback evidence.

1. Inspect final installer, factory root, RAUC payload, loader/modules and signatures; verify package inventory and every advisory above. Resolve other applicable security findings independently.
2. Produce an evidence-indexed draft with final source commit, ISO and bundle digests, per-ID dispositions, installed-loader uncertainty, controls and stop conditions. Obtain a real independent review in a distinct PR on its final head and verify branch protection before relying on it.
3. Request a separate exact-artifact owner decision for **each** confirmed applicable unpatched GRUB ID. The owner may decline. The release verifier requires per-ID decisions and live independent-review proof; no decision files exist now.
4. Obtain separate later owner approvals for official signing, public publication and production deployment. Changed artifacts or a new applicable advisory require renewed assessment.

Until these steps finish, the GRUB findings remain outstanding and the release gate must fail. This draft records no residual-risk acceptance.
