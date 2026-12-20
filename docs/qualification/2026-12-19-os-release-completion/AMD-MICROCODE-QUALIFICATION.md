# AMD firmware package and initramfs qualification

The successor source pins authenticated Debian `amd64-microcode=3.20261118.1`,
archive SHA-256 `c53bd005f5cd1aa510a894e703ba0264f6c5d0d45ca13576082d1db65e947fd5`.
Forky's December 20 signed InRelease, binary and source indexes, source archives
and package were checked against the existing Debian archive keyring. The package
has no new runtime dependency. It preserves every previous firmware path and the
consolidated copyright/license file; additional upstream license notices remain
included. This is a maintained Debian testing package, not a claim of trixie
security-team support or an accepted maintenance-policy decision.

`amd-microcode-kernel-compatibility.json` records the vendor's update-selection
prerequisites and TSA integration in both exact 6.12.122 and 7.3.9 sources/configs.
The initial reverse-patch mismatch on 6.12 was a backport-context difference;
subsequent source inspection found the required helper and its loader call.
These are ordinary update compatibility checks. They neither establish a physical
machine's BIOS suitability nor prove that firmware loaded or mitigations executed.

In the disposable QEMU appliance, only this package changed. Installation and
the normal initramfs trigger succeeded; the recorder PID stayed unchanged.
Configuration, database/schema and all 492 existing completed recordings retained
their contents; 497 completed recordings existed afterward, with new segments.
The default automatic hook correctly omitted AMD payloads on this non-AMD VM.

The actual installed hook was then exercised with `early` enabled only through a
temporary file bind mount inside a private VM mount namespace. It generated a
separate temporary initrd, without changing the guest's persistent configuration
or boot artifact. Its early microcode member exactly matched the ordered bytes
of all six supplied microcode files; all three AMD-TEE payloads matched package
bytes. The original configuration hash was rechecked after namespace exit.
The temporary initrd is
`2754ed1abf378d7d33ae6f1e7dc64fccfce2541356e1d7bbb3d542a84b1828ba`.
The fixture lacks zstd, so its existing tooling selected gzip; that warning is
retained. The successor's exact initrd still requires separate verification.

`amd-microcode-successor-dispositions.tsv` preserves 22 individual findings:
20 meet the newer vendor package's correction thresholds, pending exact successor
and hardware binding. CVE-2024-36348 and CVE-2024-36349 remain vendor-open hardware
findings. No hardware absence, effective mitigation, BIOS compatibility or risk
acceptance has been inferred from running QEMU. No physical firmware loading,
reboot, Secure Boot configuration change or production access occurred.

The exact package, content, namespace and preservation receipts are in
`amd-microcode-package-qualification.json`. Private full preservation snapshots
remain under the owner-review intake; no credentials or their fingerprints are
included in this public record. The source pin prepares the corrected package for
consolidation; it is not release clearance for any frozen or future artifact.
