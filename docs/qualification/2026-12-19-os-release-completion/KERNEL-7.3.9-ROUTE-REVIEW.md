# Debian-signed 7.3.9 qualification route

## Latest maintained-route check

The December 20 refresh verified fresh InRelease signatures and matching package
index hashes for stable, stable security, updates, proposed updates, backports,
testing and unstable. `kernel-supported-route-refresh.json` preserves the exact
stanzas. Stable security still offers **6.12.122-1** as its latest signed amd64
kernel; stable has 6.12.117-1. Neither trixie-updates nor trixie-proposed-updates
offers a newer matching signed image. Backports remains at 7.3.4; testing and
unstable still offer signed 7.3.9. No index/source-list, package or trust state was
changed. Cached indexes were reused only when the new signed hash matched.

The shortest ordinary stable route is therefore still a corrected Debian-signed
6.12 update that is not yet available. Locally prepared source corrections do not
modify the already-signed 6.12 image. Among the inspected available vendor-signed
routes, 7.3.9 carries the previously verified corrections; it is an alternative
qualification route, not equivalent stable-security support or release clearance.

Its remaining concrete compatibility work includes ZFS module trust under the
existing boot mode and the vendor-disabled NTFS3 feature. No managed application
storage path requiring NTFS3 was found by the parent review, but inherited mounts
and the pcmanfm/gparted graphical recovery path still require verification. SMC is
also disabled by this vendor config through its DIBS dependency. These changes
must be documented and qualified; no replacement package is silently added.

Neither route introduces mandatory Secure Boot enablement. An already enforcing
configuration cannot load the unsigned ZFS compilation result merely because the
kernel is Debian-signed; it needs an authorized compatible module-trust path.
An existing non-enforcing configuration must be preserved and tested as such.
No signing, key enrollment, production inspection or risk acceptance occurred.

Authenticated forky and sid indexes offer a Debian-signed **7.3.9-1** image,
matching modules, architecture/common headers and 48 matching installer udebs.
Sid additionally offers 7.3.10-1 source, headers and unsigned modules, but its
signed image/meta package still resolves to 7.3.9-1. These are distinct facts;
7.3.10 is not presently the inspected signed-image route.

The verified full Debian 7.3.9 orig archive and Debian packaging bind the selected
runtime source files. Corrections for CVE-2026-98972, 99215, 99380, 99381, 99664,
99873 and 99934 reverse-apply exactly. No Debian series patch changes those runtime
files. The CVE-2026-139085 correction also reverse-applies. For 139082, the corrected
`l2cap_sock_defer` function exactly matches the maintained stable patch's postimage
and its caller is present; the full reverse check encounters later `recvmsg`
context changes. This is recorded explicitly, not treated as either proof of
absence or a successful full reverse check. No concurrency fault reproduction was
performed.

The exact downloaded kernel image SHA-256 is
`e475c1a22c14836551d02aa1015501bda99953f1f8e210959ec14b26da7e7cb1`.
`sbverify --list` identifies Debian Secure Boot Signer 2022 - linux, issued by
Debian Secure Boot CA. This checks signature metadata, not actual firmware boot
trust, module trust or the owner's boot configuration.

The fresh preserved Debian tracker contains 404 Linux entries represented in the
frozen baseline. Its per-advisory forky metadata reports 324 fixed at or before
7.3.9-1; 80 remain vendor-open or undetermined. Nineteen of these now have separate
exact-source/compiled-feature exclusions and one has a later maintained source
correction, leaving 60 without a supported disposition.
Of the original 363 hold rows, 283 have
that vendor-fixed coverage and 80 remain. No additional open forky Linux ID falls
outside the baseline in this snapshot. `kernel-7.3.9-baseline-coverage.tsv`
preserves every individual ID and original screen. These counts do not mark
revision 26 fixed or qualify a new artifact. Existing cryptographic-related
records were mechanically retained without extending weakness analysis.

## Dependency and updater feasibility

APT simulation against a copy of the exact frozen dpkg status succeeds without
removals or a glibc upgrade. Keeping the existing image/header metapackages selects
32 new or upgraded packages, including GCC 16, its runtime libraries, kernel base,
image/binary/modules and headers. A direct dependency walk's five image packages
understates this actual resolver result. The full selected versions and archive
hashes are preserved. This is a finite userspace change requiring regression
qualification, not an assertion that only the kernel changes.

Authenticated trixie-backports ZFS 2.4.5 source declares Linux 4.18–7.3 support.
The source and build-input package identities are verified. An ordinary single-CPU
direct compile, modpost, final link and BTF generation **passed** in a fresh
scratch-backed Trixie container with exact 7.3.9 headers and GCC 16. No DKMS package,
autoinstaller, key generation, signing, module installation or loading was used.
The generated modules have the expected ABI and empty signer fields:

* `spl.ko`: `926e0093969be84aee84686fd72d033752d7b308f322b8dea6216fddb230f16b`
* `zfs.ko`: `3d8351e3b312a26d68fed64ff61118174e4dae843cf5ac025e447792038423ac`

`kernel-7.3.9-zfs-compile.json` preserves inputs, logs and limitations. Objtool
noreturn-annotation warnings and pahole 1.30 versus kernel-builder 1.32 remain
visible. An initial 0.28-second generated-Makefile timestamp skew was checked by a
no-change incremental Kbuild: no compile/link ran, no clock warning recurred, and
both module hashes were unchanged. No full unchanged build was repeated. These
are unsigned compile outputs, not trusted or runtime-qualified release modules.
Existing ZFS/SPL module-signing limitations remain unresolved by a signed kernel
alone.

The current RAUC post-install hook runs `update-initramfs` in the inactive root;
it does not invoke dpkg or DKMS. The shipped ZFS initramfs hook copies existing
modules. Conversely, kernel package installation invokes kernel hooks that can
run DKMS when installed. The current distribution intentionally includes headers
and zfs-dkms; neither is silently removed. A separate precompiled-module packaging
route would require its own implementation and review.

linux-base 4.17's `00-legacy-boot` hook copies the packaged kernel/config from
`/usr/lib/modules/<ABI>/` to `/boot`, supporting the current RAUC file layout in
principle. Actual initramfs generation, boot, ZFS import without pool feature
upgrades, recordings, rollback and hardware compatibility still require disposable
qualification. Installer preparation must use authenticated matching udebs and
test both text and graphical images; the existing legacy package-name and
6.x-only udeb checks must be updated explicitly before selecting this route.

Debian's [security FAQ](https://www.debian.org/security/faq#testing) documents
testing migration delays and maintainer-led unstable security support, and
recommends stable for secure stable servers. This route therefore needs an
explicit update/monitoring policy and final review of its maintenance limitations.
Availability is not owner acceptance of that policy. No active kernel lock,
candidate, bootloader or release approval changed in this inspection.

## Exact trust and maintenance decision points

The signed kernel does not make the locally compiled ZFS/SPL modules trusted by
Secure Boot. With an already non-enforcing appliance configuration, unsigned
modules may remain usable under the existing policy; this must be verified in a
matching disposable VM and does not authorize disabling enforcement on another
appliance. With enforcing Secure Boot/module verification, these unsigned outputs
are not a usable trusted-module solution. An already trusted, owner-controlled
module-signing route would require separate owner authorization and qualification;
no such key's availability or trust was assumed, inspected or established here.
No disposable key enrollment or boot-mode change is proposed. RAUC bundle trust
and kernel-module trust remain separate checks.

Before adopting this route, review must settle the testing-suite maintenance
policy and resolve the remaining per-advisory source/execution-path findings.
Before deployment, the actual existing appliance boot/module policy and matching
upgrade/rollback behavior must be established without weakening it. These are
explicit unresolved conditions, not an automatic requirement to enable Secure Boot
or an acceptance of an uncorrected vulnerability. The compile result alone does
not authorize selecting this kernel, building the successor, signing or publishing.

Exact index, source, package, patch, dependency-simulation and updater-input hashes
are recorded in `kernel-7.3.9-route-evidence.json`; the raw evidence remains under
`D:/PlainNVR-024-release-completion-2026-12-19/kernel-source-check/forky/`.
