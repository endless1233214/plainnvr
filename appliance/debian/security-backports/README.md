# PlainNVR OS 0.2.4 security packages

## Python HTTP response framing

`build-python-http.sh /absolute/new-output` rebuilds Debian Trixie's
`python3.13` source package at `3.13.5-2+deb13u5` with the composed
CVE-2026-147483 and CVE-2026-103995 standard-library corrections. `python3.13-source.lock` pins all
authenticated source files, and the recipe checks the original source file,
upstream 3.13 backport, adapted patch and resulting file hashes. The upstream
backport targets a newer 3.13 branch and cannot apply verbatim to Debian's
3.13.5 file; `debian-trixie-3.13.5.patch` carries the same conflicting-length
rejection while preserving Debian's surrounding parser behavior. The resulting
`+plainnvr2` packages retain Debian names and exact-version dependencies;
stage the matching minimal, stdlib and interpreter packages together. A later
fixed Debian `+deb13u6` supersedes these packages under normal APT version
ordering. The package build uses `nocheck` after the focused parser and ONVIF
tests; exact-artifact VM qualification remains required.

The second patch transfers upstream Python 3.13 commit
`950b3787b3a63e9d1175c456c22a63f0b0e5df0d` response-framing validation
while retaining the first patch's conflicting-length rejection. The recipe
pins both patch files and the composed `http/client.py` postimage. Focused
tests import only the reviewed file; they do not replace the builder's own
standard library. `PLAINNVR_BUILD_JOBS` bounds compilation concurrency. Preserve
the four matching packages, buildinfo, changes and SHA256SUMS together; an
unfinished build or source test is not installed-package qualification.

## RAUC local-update restriction

`build-rauc.sh /absolute/new-output` rebuilds only `rauc` and `rauc-service`
from Debian Trixie's signed `1.13-3+deb13u1` source and Trixie build dependencies.
`rauc-source.lock` pins every source file. Supply the verified source files in
`PLAINNVR_RAUC_SOURCE_DIR` to build without refetching them. The local version
`1.13-3+deb13u1+plainnvr1` keeps Debian package names, ABI and dependencies;
a later Debian `+deb13u2` version supersedes it through normal APT ordering.

The small source patch rejects SFTP and SCP bundle URIs at RAUC's shared
bundle check, which serves both CLI and D-Bus calls. It also confines the
streaming curl handle to HTTP, HTTPS, TFTP, FTP and FTPS, and changes the
installed RAUC system-bus policy to deny ordinary users while allowing the
root update worker. PlainNVR's worker passes a verified local signed bundle
to RAUC; SSH/SFTP administration and CIFS recording remain independent.
The restriction removes this RAUC transfer path; it does not claim Debian's
libcurl package is patched for CVE-2026-111482. Keep the advisory monitored
until a supported Debian correction can replace the local RAUC package.

The Debian build normally runs its upstream tests. In the WSL container used
for this package, 18 suites passed, three hardware/network suites skipped,
and the `update_handler` block-hash fixture failed its filesystem zero-block
threshold (2523 versus 2531). The package build therefore used
`DEB_BUILD_OPTIONS='nocheck parallel=4'` after preserving the failed test
log; this is a builder test limitation, not a passing upstream suite. The
separate installed-package protocol and D-Bus checks and the disposable VM
qualification are required before accepting the candidate.

Build the source recipes with `rebuild.sh expat /absolute/new-output` or `rebuild.sh xwayland /absolute/new-output` inside a clean amd64 Debian Trixie builder with authenticated binary and source indexes enabled. The recipe verifies the Debian packaging archive and upstream signature and SHA-256, then emits package hashes and Debian build information. The Expat patch inventory binds each advisory to its upstream commit and exact patch bytes. Both Expat package builds use general entities enabled.

The revision 17 lock identifies the exact previously tested package files. A repeat build records its own package hashes and build information. Any changed package bytes require review, a lock update, and renewed qualification. Expat carries the corrections for CVE-2026-139881, CVE-2026-137992, CVE-2026-141595 and CVE-2026-141596 on top of signed 2.11.0. The libexpat1 runtime preserves the Debian package name and SONAME; libexpat1-udeb is used by the text and graphical installer environments. Xwayland 24.1.15 preserves the Debian package and dependency metadata. It is installed in the live root, inherited by the installed target, and carried in the RAUC root filesystem. Use the retained component buildinfo for the exact resolved build dependencies.

Run `appliance/installer/prepare-verified-boot.sh /absolute/new-installer-boot /absolute/verified-packages`, then `appliance/installer/build-iso.sh /absolute/native-runtime /absolute/new-build /absolute/verified-installer-boot /absolute/verified-packages`. The ISO build checks the package bytes in the offline pool, actual live squashfs and both initrd inventories. The installed target and RAUC root have separate package assertions. The ISO build, target late-install and RAUC build also verify Debian Python reports the reviewed Expat runtime version and links to the Debian-managed library. The build inventories record hashes of the Python binary providing pyexpat and the resolved library.

The built images retain Debian-managed packages and their normal apt sources. A corrected Debian package whose version compares higher supersedes the local build through normal APT selection. If Debian backports the fix at a lower version, verify the advisory and the complete package set before switching the image recipe or performing a controlled downgrade. Installer udebs are refreshed by building the installer again. Never substitute a package on version ordering alone.

## Graphical package rebuild

The revision 17 graphical lock selects the runtime packages and GTK installer udebs already present in the retained image inventory. It carries xorg-server 21.1.26, libXfont2 2.0.10, libfontenc 1.1.10, libX11 1.8.14, libXi 1.8.4, libXpm 3.5.20, libXrender 0.9.13 and libXtst 1.2.6 as Trixie backports. The libX11 data and XCB packages and the X.Org common package move with their paired runtime libraries. Xwayland and Expat remain separate locked inputs.

Run `bash build-graphics.sh /absolute/output xorg-server libfontenc libxfont libx11 libxi libxpm libxrender libxtst` in a fresh disposable Linux/amd64 Debian Trixie builder. The recipe configures signed APT sources in that builder. The initial builds used `debian@sha256:9cc080028c43b27d2074d63a5f9caf7166d2827a004585c`. Supply the retained source archive via `PLAINNVR_GRAPHICAL_SOURCE_DIR=/absolute/source-material` for repeat builds. Without it the recipe downloads the same exact versions from the signed Debian source repository. All source files, including the Debian packaging diff and the dsc, must match `graphical-sources.lock`. The output contains actual dependency versions in buildinfo and exact package hashes in SHA256SUMS. Only Trixie binary indexes participate in dependency resolution. Choose a new output directory and review any changed package bytes before updating the ISO lock.

Two packaging adjustments preserve the stable build. X.Org uses Trixie's `libselinux1-dev` development package. Trixie's Xtrans headers export five private XIM transport symbols that are recorded in `libx11-trixie.symbols` so the regular strict symbol check remains enabled. The security changes are carried by the authenticated upstream versions, with no parallel local security patch.

The text installer asserts the locked Expat udeb. The graphical installer also asserts all selected graphical udebs. The ISO stages the exact runtime and installer packages for offline use and checks the live and installer images. The installed target and RAUC payload retain their package checks. The GTK X.Org udeb remains on input ABI 24 and video ABI 25 with Xv, GLX and glamor disabled.

Keep Debian APT and security sources active. The backport versions sort below the corresponding unmodified Debian point release. If Debian ships a supported fix with a lower version, review its actual patches and the complete matched package set before replacing the temporary packages. Track the selected upstream versions until supported replacements are available.


## X.Org disposition

The signed Xwayland source is version 24.1.15. The xfree86 EDID parser affected by CVE-2026-109091 is absent from the reviewed Xwayland source archive. X.Org identifies version 24.1.15 as fixed for CVE-2026-109092, CVE-2026-109093, CVE-2026-109094, CVE-2026-109095, CVE-2026-109096, CVE-2026-109903 and CVE-2026-109904. Its earlier 24.1.10–24.1.14 release fixes remain included.

The preserved revision 16 runtime inventory reports the standalone X.Org server and the libraries below. The preserved GTK installer status lists the corresponding udebs, and revision 16's installer diff records no graphical package change from revision 15. Read the final revision 17 live, installed, RAUC, and installer inventories before assigning exact-artifact dispositions.

| Source package | Preserved runtime and GTK installer | Minimum corrected source under review |
| --- | --- | --- |
| `xorg-server` | `xserver-xorg-core`, `xserver-common` and GTK `xserver-xorg-core-udeb` at `2:21.1.16-1.3+deb13u4` | Debian `2:21.1.26-1`. October and November server issues remain open in Trixie. |
| `libxfont` | `libxfont2` and GTK `libxfont2-udeb` at `1:2.0.6-1+deb13u1` | Debian `1:2.0.10-1`. CVE-2026-109909 and CVE-2026-109920 remain open. Check the font-server feature for CVE-2026-59679 and CVE-2026-44950. |
| `libfontenc` | `libfontenc1` and GTK `libfontenc1-udeb` at `1:1.1.8-1+b2` | Debian `1:1.1.10-1` for CVE-2026-109908. |
| `libx11` | `libx11-6` and GTK `libx11-6-udeb` at `2:1.8.12-1` | Debian `2:1.8.14-1` for CVE-2026-88806 and CVE-2026-94283 through CVE-2026-94285. Keep the runtime data and XCB packages in sync. |
| `libxi` | `libxi6` and GTK `libxi6-udeb` at `2:1.8.2-1` | Debian `2:1.8.4-1` for CVE-2026-93541 through CVE-2026-93545, CVE-2026-94281, CVE-2026-94282, CVE-2026-109089 and CVE-2026-109090. |
| `libxrender` | `libxrender1` and GTK `libxrender1-udeb` at `1:0.9.12-1` | Debian `1:0.9.13-1` for CVE-2026-88807. |
| `libxpm` | Runtime `libxpm4` at `1:3.5.17-1+deb13u1` | Debian `1:3.5.20-1` for CVE-2026-94287. The installed baseline already includes Debian's fix for CVE-2026-4367. |
| `libxtst` | Runtime `libxtst6` at `2:1.2.5-1` | Debian `2:1.2.6-1` for CVE-2026-94286 and CVE-2026-109088. |

The authenticated Trixie installer build disables Xv, GLX and glamor. The inspected GTK udeb omits the GLX and glamor modules present in the runtime X.Org package. The GTK udeb consequently excludes the Xv-only CVE-2026-109092, CVE-2026-109096 and CVE-2026-109903 paths and the glamor CVE-2026-109095 path. Review the full runtime Xorg and other installer extension findings separately. PlainNVR's live installer and storage Xorg sessions launch with `-nolisten tcp`. The client-library findings generally require replies from a hostile X server, and the font findings depend on the font source and enabled feature. Local socket access, display inputs and font handling still need review. These exposure limits leave the affected source packages in the image.

There was no corrected graphical binary set in the authenticated Trixie, security, updates or backports indexes examined. The corrected Debian Forky **source** records and their hashes were available. Dependency simulations for all seven library source versions passed with Trixie binary sources alone. The current X.Org source package needs a review of its `libselinux-dev` dependency name against Trixie's installable `libselinux1-dev`. Start with a supported Debian package when one becomes available. For any local backport, authenticate source via the Debian source index, pin its hashes, build only against Trixie and retain the signed-source references, actual build dependencies and provenance. Test matching runtime and udeb SONAMEs, exported symbols and dependency closure. Preserve input ABI 24 and video ABI 25 or rebuild the paired modules, including the GTK libinput and fbdev udebs. Check Cage/Xwayland, the Xorg storage and graphical installation paths and offline installation before adding package bytes to the lock. An owner must track upstream advisories and replace these local builds with supported Debian fixes once verified. Qualify the resulting package bytes with the installer and VM checks.

## Kernel and OpenSSH

The kernel preflight reports all missing pinned image, header and installer packages from the authenticated security suite before preparing installer boot images. Authenticate the complete matching set and confirm both boot images and the offline udebs have one ABI. Use the signed Debian binary indexes to establish package availability independently from the kernel team's source fix status.

For existing disposable test installations, keep the VM on a private test VLAN or host-only network. Avoid routing traffic from untrusted IPv6 peers and check equivalent IPv4 and IPv6 ingress rules, including link-local peers on the test segment. If a lab can operate without IPv6, a reviewed isolation change can remove that path while preserving required camera access and discovery. These exposure reductions leave the kernel defect present. Use the corrected supported kernel once available.

OpenSSH `1:10.6p2-1~bpo13+1` and both locked installer udebs remain in the signed Trixie backports indexes. The client and server fixes in OpenSSH 10.4 cover CVE-2026-60001 and CVE-2026-60002. Keep the backports watch and recheck the exact package set in the assembled images. Debian publishes backports on a best-effort basis.

[Debian kernel fix status](https://kernel-team.pages.debian.net/kernel-sec/CVE-2026-139281.html) · [OpenSSH release notes](https://www.openssh.org/releasenotes.html#10.4p1) · [Debian backports maintenance](https://backports.debian.org/FAQ/)

Upstream and Debian references are [Expat 2.11.0](https://github.com/libexpat/libexpat/releases/tag/R_2_11_0), [X.Org upstream advisories](https://www.x.org/Development/Security/), [Debian xorg-server tracker](https://security-tracker.debian.org/tracker/source-package/xorg-server), [Debian libfontenc tracker](https://security-tracker.debian.org/tracker/source-package/libfontenc) and [Debian libxfont tracker](https://security-tracker.debian.org/tracker/source-package/libxfont).
