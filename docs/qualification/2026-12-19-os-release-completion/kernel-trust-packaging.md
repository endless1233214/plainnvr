# Corrected kernel packaging and existing boot trust

**Availability update:** the stable-security observation below does not establish
that Debian-signed alternatives are unavailable. Authenticated trixie-backports
metadata dated December 20 08:14:04 UTC offers signed-source kernels 7.2.12 and
7.3.4, matching headers/modules and installer udebs. See
`kernel-backports-availability.json` and
`kernel-backports-installer-availability.json`. Their actual correction coverage,
boot trust and appliance compatibility require separate verification. No active
package lock or repository configuration has changed.

The frozen ZFS 2.3.9 source META declares Linux 4.18 through 7.2 support. Therefore
7.2.12 is the first alternative to investigate without expanding ZFS changes.
The newer 7.3.4 would require separate compatibility work; backports also offers
ZFS 2.4.5, whose [upstream release](https://github.com/openzfs/zfs/releases/tag/zfs-2.4.5)
declares Linux support through 7.3. Neither version range alone proves successful
DKMS compilation, module trust or recording-pool preservation and rollback.

Debian's [backports FAQ](https://backports.debian.org/FAQ/) explicitly describes
security updates as best effort by package maintainers, not security-team
support. Repository availability is not a security clearance. Any selected
backports route must retain that maintenance limitation and establish individual
advisory coverage. The current RAUC hook rebuilds the incoming root's initramfs
and refreshes that slot's kernel; this supports separate kernel bytes in principle,
but does not qualify a changed ABI or its storage modules. Installer code also
enforces matching live, text-installer and graphical-installer kernel ABIs, so
published udebs do not alone qualify replacement installation media.

The preferred release input is a corrected Debian-signed amd64 kernel package,
matching headers and modules, authenticated through Debian APT metadata. The
December 20 09:04:01 UTC authenticated trixie-security snapshot still selects
6.12.122-1. Exact index and package identities are recorded in
`kernel-backports/REVIEW.md`. It does not yet provide the corrections confirmed
missing in that kernel.

The current project lock requires version 6.12.122-1 and ABI
6.12.122+deb13-amd64. `appliance/installer/check-kernel-packages.sh` checks the
image, headers and metapackages at that exact version. A replacement needs an
intentional reviewed lock update, all matching modules and initramfs, and exact
installer/RAUC/upgrade qualification. No lock or check was changed here.

[Debian's kernel handbook](https://kernel-team.pages.debian.net/kernel-handbook/ch-common-tasks.html)
states that amd64 image signing is separate from ordinary package compilation.
The frozen kernel's source is linux, while its signed binary is supplied by
linux-signed-amd64. Building patched linux source does not confer the Debian
signature on new bytes. Debian also documents that
[Secure Boot requires trusted kernel/module signatures](https://wiki.debian.org/SecureBoot).
The successful unsigned component builds therefore provide compilation evidence
only. They are not installable replacements with established Debian boot trust.

RAUC bundle authentication is a separate boundary. A trusted RAUC signature on
an archive cannot make a changed kernel image or unsigned module inherit Debian's
boot verification trust. No project evidence inspected here establishes an already
enrolled owner kernel-signing authority suitable for the replacement. No signing
key, enrollment operation or signature-enforcement setting was accessed or changed.

Under the existing trust-preservation constraints, the external dependency is
**a corrected kernel image and matching modules signed by an authority already
accepted by the established boot chain**, with the needed source corrections and
authenticated package metadata. The direct supported path is Debian's corrected
signed package. Local backports can continue through review and disposable build
qualification while that dependency remains outstanding. A separate owner-approved
official signing arrangement could only be considered after its existing trust
relationship and module policy are demonstrated; none is assumed or authorized.

Do not solve this dependency by disabling enforcement, enrolling disposable keys,
reusing an old signature on changed bytes, or treating an unsigned package name as
proof of trust. The current owner's firmware configuration remains unchanged.
Secure Boot enablement is not added as an upgrade prerequisite. Existing evidence
already distinguishes that appliance baseline from an enforced Secure Boot
qualification claim; the root-filesystem upgrade does not itself establish one.

No full kernel build, signing, installation, production change or risk acceptance
was performed for this assessment.
