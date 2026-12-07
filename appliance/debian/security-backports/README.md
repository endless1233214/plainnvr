# PlainNVR OS 0.2.4 security packages

Build the source recipes with `rebuild.sh expat /absolute/new-output` or `rebuild.sh xwayland /absolute/new-output` inside a clean amd64 Debian Trixie builder with authenticated binary and source indexes enabled. The recipe verifies the Debian packaging archive and upstream signature and SHA-256, then emits package hashes and Debian build information. The Expat patch inventory binds each advisory to its upstream commit and exact patch bytes. Both Expat package builds use general entities enabled.

The revision 17 lock identifies the exact previously tested package files. A repeat build records its own package hashes and build information. Any changed package bytes require review, a lock update, and renewed qualification. Expat carries the corrections for CVE-2026-139881, CVE-2026-137992, CVE-2026-141595 and CVE-2026-141596 on top of signed 2.11.0. The libexpat1 runtime preserves the Debian package name and SONAME; libexpat1-udeb is used by the text and graphical installer environments. Xwayland 24.1.15 preserves the Debian package and dependency metadata. It is installed in the live root, inherited by the installed target, and carried in the RAUC root filesystem. Use the retained component buildinfo for the exact resolved build dependencies.

Run `appliance/installer/prepare-verified-boot.sh /absolute/new-installer-boot /absolute/verified-packages`, then `appliance/installer/build-iso.sh /absolute/native-runtime /absolute/new-build /absolute/verified-installer-boot /absolute/verified-packages`. The ISO build checks the package bytes in the offline pool, actual live squashfs and both initrd inventories. The installed target and RAUC root have separate package assertions. The ISO build, target late-install and RAUC build also verify Debian Python reports the reviewed Expat runtime version and links to the Debian-managed library. The build inventories record hashes of the Python binary providing pyexpat and the resolved library.

The built images retain Debian-managed packages and their normal apt sources. A corrected Debian package whose version compares higher supersedes the local build through normal APT selection. If Debian backports the fix at a lower version, verify the advisory and the complete package set before switching the image recipe or performing a controlled downgrade. Installer udebs are refreshed by building the installer again. Never substitute a package on version ordering alone.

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

The inspected GTK udeb omits the GLX and glamor modules present in the runtime X.Org package. Evaluate GLX and glamor findings against that split. PlainNVR's live installer and storage Xorg sessions launch with `-nolisten tcp`. The client-library findings generally require replies from a hostile X server, and the font findings depend on the font source and enabled feature. Local socket access, display inputs and font handling still need review. These exposure limits leave the affected source packages in the image.

There was no corrected graphical binary set in the authenticated Trixie, security, updates or backports indexes examined. The corrected Debian Forky **source** records and their hashes were available. Dependency simulations for all seven library source versions passed with Trixie binary sources alone. The current X.Org source package needs a review of its `libselinux-dev` dependency name against Trixie's installable `libselinux1-dev`. Start with a supported Debian package when one becomes available. For any local backport, authenticate source via the Debian source index, pin its hashes, build only against Trixie and retain the signed-source references, actual build dependencies and provenance. Test matching runtime and udeb SONAMEs, exported symbols and dependency closure. Preserve input ABI 24 and video ABI 25 or rebuild the paired modules, including the GTK libinput and fbdev udebs. Check Cage/Xwayland, the Xorg storage and graphical installation paths and offline installation before adding package bytes to the lock. An owner must track upstream advisories and replace these local builds with supported Debian fixes once verified. A source dependency simulation does not qualify a package.

## Kernel and OpenSSH

The kernel preflight reports all missing pinned image, header and installer packages from the authenticated security suite before preparing installer boot images. Authenticate the complete matching set and confirm both boot images and the offline udebs have one ABI. Debian's published kernel-team fix status alone does not establish availability of the required binary packages.

For existing disposable test installations, keep the VM on a private test VLAN or host-only network. Avoid routing traffic from untrusted IPv6 peers and check equivalent IPv4 and IPv6 ingress rules, including link-local peers on the test segment. If a lab can operate without IPv6, a reviewed isolation change can remove that path while preserving required camera access and discovery. These exposure reductions leave the kernel defect present. Use the corrected supported kernel once available.

OpenSSH `1:10.6p2-1~bpo13+1` and both locked installer udebs remain in the signed Trixie backports indexes. The client and server fixes in OpenSSH 10.4 cover CVE-2026-60001 and CVE-2026-60002. Keep the backports watch and recheck the exact package set in the assembled images. Debian publishes backports on a best-effort basis.

[Debian kernel fix status](https://kernel-team.pages.debian.net/kernel-sec/CVE-2026-139281.html) · [OpenSSH release notes](https://www.openssh.org/releasenotes.html#10.4p1) · [Debian backports maintenance](https://backports.debian.org/FAQ/)

Upstream and Debian references are [Expat 2.11.0](https://github.com/libexpat/libexpat/releases/tag/R_2_11_0), [X.Org upstream advisories](https://www.x.org/Development/Security/), [Debian xorg-server tracker](https://security-tracker.debian.org/tracker/source-package/xorg-server), [Debian libfontenc tracker](https://security-tracker.debian.org/tracker/source-package/libfontenc) and [Debian libxfont tracker](https://security-tracker.debian.org/tracker/source-package/libxfont).
