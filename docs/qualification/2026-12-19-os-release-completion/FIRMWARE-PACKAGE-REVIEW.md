# Intel firmware maintenance package review

Prepared the maintained Debian trixie-backports package
`firmware-intel-misc 20261019-1~bpo13+1`, architecture `all`, without installation
or active lock changes. Package SHA-256:
`c735c0092eec018efda6d97313715cc24abc4f6c108d2691987356dd8a10ccf5`.
Its index matches the already verified December 20 backports InRelease.
`firmware-package-review.json` records exact package and interface evidence;
`firmware-security.lock.proposed` supplies the existing security lock format.
The existing package staging verifier passed against the proposed entry in a new
scratch directory. No repository configuration or package requirement was weakened.

The frozen root, installed and offline inventories supply the older
20250410-2 package, including Intel VPU 37xx/40xx firmware. The exact kernel enables
`CONFIG_DRM_ACCEL_IVPU=m`. Neither absent VM hardware nor unrelated firmware
packages justifies excluding the public artifact. There is no firmware-nonfree
package join in the GTK/text initrd inventories; the ISO's offline pool and live
root still require the corrected package.

| Debian firmware finding | Debian corrected source threshold |
| --- | --- |
| [CVE-2025-32735](https://security-tracker.debian.org/tracker/CVE-2025-32735) | 20251011-1 |
| [CVE-2026-20731](https://security-tracker.debian.org/tracker/CVE-2026-20731) | 20260410-1 |
| [CVE-2026-20769](https://security-tracker.debian.org/tracker/CVE-2026-20769) | 20260410-1 |
| [CVE-2026-20783](https://security-tracker.debian.org/tracker/CVE-2026-20783) | 20260410-1 |
| [CVE-2026-20786](https://security-tracker.debian.org/tracker/CVE-2026-20786) | 20260410-1 |
| [CVE-2026-40426](https://security-tracker.debian.org/tracker/CVE-2026-40426) | 20260622-1 |

The newer Debian package exceeds each threshold. This covers Debian's firmware
package mapping; it does not clear arbitrary independently installed Intel NPU
user-space drivers. Intel's [current Linux NPU advisory](https://www.intel.com/content/www/us/en/security-center/advisory/intel-sa-01521.html)
also distinguishes Linux and Windows driver versions. The frozen candidate is
unchanged and these findings are not marked fixed in its ledger.

## Ordinary compatibility evidence

The package retains both existing VPU loader filenames and their v0.0 aliases,
and adds the 50xx filename already recognized by the candidate driver. All three
ordinary vendor images pass the shipped driver's documented header, load-range,
entry-point, size and minimum API-major checks. BOOT API 3.37 and JSM API 3.41 keep
major version 3; minor revisions follow the documented compatible-version model.
This is header interoperability evidence, not firmware execution or comprehensive
hardware qualification. Repeat against a changed successor kernel.

All 27 package symlinks resolve within its firmware tree. Existing QAT loader
names remain valid aliases. ICE's default `intel/ice/ddp/ice.pkg` remains present
and points to the maintained package. Four old explicit-version ICE DDP filenames
are replaced by newer versions; their old/default mapping is recorded in JSON.
The exact driver's default alias survives, but administrator-created references
to historical explicit filenames are outside this check. Do not silently claim
such custom references have been migrated or inspect production to establish that.

The Intel binary-redistribution license text for VPU files matches the existing
package. Preserve unmodified firmware and the complete packaged copyright/license
notices and restrictions. No disassembly or binary modification was performed.
The package has no maintainer scripts, only control and md5sums metadata.

## Integration boundary

After independent review, add the proposed single line to the existing security
package lock and supply the exact downloaded package to its staging input. Reuse
the existing version/digest verifier for root and offline pool. No new general
backports repository is needed in the appliance. Preserve existing firmware,
kernel and RAUC trust configuration. Integrate into the single consolidated
successor only; revisions 23–26 and their qualification remain frozen.

Before release, verify installed package identity, default loader paths, generated
initramfs contents where relevant, and any affected supported hardware scope.
No physical device was operated, package installed, signing key accessed or risk
accepted. Backports security maintenance remains best effort as documented by
[Debian](https://backports.debian.org/FAQ/); this is not a claim of security-team
support or final artifact clearance.

## Subsequent independent integration check

The parent independently reviewed the package mapping, preserved loader aliases,
license and interface evidence, rehashed the downloaded package and checked its
Debian control identity. The exact package then upgraded the disposable QEMU
browser VM from 20250410-2. `dpkg --audit` is empty, all 27 package symlinks resolve
inside the firmware tree, both existing VPU firmware hashes match the reviewed
package, and the default ICE loader remains present. Backend and kiosk services
remain active. `firmware-vm-install.log` preserves this ordinary installation
check; it is not physical firmware execution or a claim about custom overrides.

Successor source now pins this exact package in `security-packages.lock`, using
the existing root/offline staging and verification controls. No general backports
repository was added. Revisions 23–26 remain unchanged; the six old-artifact
findings remain open there until a replacement's exact contents are verified.
