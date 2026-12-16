# Draft for independent review — GRUB CVE-2026-136524

**No decision has been made.** This is an owner-review template, not an acceptance, signing approval, publication approval or deployment approval. Revision 23's withdrawn decision remains withdrawn. Do not reuse its ISO or test-bundle identities for a new release.

## Candidate identity — fill from final immutable bytes

| Field | Required value |
| --- | --- |
| OS version and installer revision | Pending replacement build |
| Source commit | Pending reviewed commit |
| Installer ISO SHA-256 | Pending exact native build |
| Stage-specific RAUC SHA-256 | Pending exact signed or test-key bundle |
| Installer EFI loader/module hashes and signatures | Pending ISO extraction and signature-chain evidence |
| Installed appliance loader and Secure Boot state | Production Secure Boot disabled; direct `\EFI\PlainNVR\grubx64.efi` boot; installed loader bytes/hash/signature pending read-only ESP inspection. See [inventory](PRODUCTION-INVENTORY.md). |
| Independent reviewer and protected PR | Pending a real review of these exact bytes |

## Risk statement to review

Debian Trixie `grub2` 2.12-9+deb13u4 remains [vulnerable to CVE-2026-136524](https://security-tracker.debian.org/tracker/CVE-2026-136524). An attacker able to alter unsigned GRUB support files on controlled boot media or the ESP may use the signed GRUB path to execute native code during Secure Boot. Checksum-verified, physically controlled installation media and a root-owned, normally unmounted ESP reduce opportunities but do not correct the defect. Production currently has older GRUB packages, Secure Boot **disabled**, and a direct loader whose exact bytes have not been read. Revision 23 VM evidence showed its installed unsigned loader was rejected by Secure Boot-capable OVMF. A RAUC update leaves the EFI loader binary in place while updating its kernel, initramfs and menu files. It cannot repair an old GRUB loader, establish Secure Boot or qualify the installed boot chain by updating only the inactive root.

The preferred outcome remains a supported, appropriately signed Debian correction. The retained upstream source patch is narrowly scoped and passes source-level application to Debian 2.12, but an unsigned local rebuild is not a trusted Secure Boot replacement. If no trusted correction exists at final review, this draft may be considered only for a precisely identified installer and bundle, with the remaining installed-loader exposure recorded separately.

## Controls and stop conditions

1. Independently verify the final installer, root filesystem, RAUC contents, EFI signatures, package inventory and all current advisories. Distinguish the signed installer loader from the installed appliance loader. Do not use a test key or disable Secure Boot on production.
2. Keep ISO distribution checksum-verified and access-controlled. Record who can alter the media and how it is verified before boot. Do not claim that controlled media removes the vulnerability.
3. Confirm all non-GRUB applicable findings are fixed, and disposition each separate GRUB ID. The CVE-2026-136524 exception does not waive another finding.
4. Obtain an actual independent approval on the protected exact-artifact risk-draft PR. The current `main` ruleset requires zero approvals and must be strengthened and verified before relying on this route. Record independent review identity, PR, conclusion, date, draft path and SHA-256 in the later owner decision; release CI verifies the merged PR head, review and draft bytes.
5. Only after that review, ask the owner whether to make an exact-artifact conditional decision. The owner may decline. Official signing, public publication and production deployment each remain separate later approvals.

The release verifier accepts this single CVE conditionally only when a current owner decision JSON matches the exact source, ISO, bundle and evidence hash. Until such a decision exists, its status must remain outstanding and the release gate must fail.
