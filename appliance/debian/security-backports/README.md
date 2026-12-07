# PlainNVR OS 0.2.4 security packages

Build the source recipes with `rebuild.sh expat /absolute/new-output` or `rebuild.sh xwayland /absolute/new-output` inside a clean amd64 Debian Trixie builder with authenticated binary and source indexes enabled. The recipe verifies the Debian packaging archive and upstream signature and SHA-256, then emits package hashes and Debian build information. The Expat patch inventory binds each advisory to its upstream commit and exact patch bytes. Both Expat package builds use general entities enabled.

The revision 17 lock identifies the exact previously tested package files. A repeat build records its own package hashes and build information. Any changed package bytes require review, a lock update, and renewed qualification. Expat carries the corrections for CVE-2026-139881, CVE-2026-137992, CVE-2026-141595 and CVE-2026-141596 on top of signed 2.11.0. The libexpat1 runtime preserves the Debian package name and SONAME; libexpat1-udeb is used by the text and graphical installer environments. Xwayland 24.1.15 preserves the Debian package and dependency metadata. It is installed in the live root, inherited by the installed target, and carried in the RAUC root filesystem. Use the retained component buildinfo for the exact resolved build dependencies.

Run `appliance/installer/prepare-verified-boot.sh /absolute/new-installer-boot /absolute/verified-packages`, then `appliance/installer/build-iso.sh /absolute/native-runtime /absolute/new-build /absolute/verified-installer-boot /absolute/verified-packages`. The ISO build checks the package bytes in the offline pool, actual live squashfs and both initrd inventories. The installed target and RAUC root have separate package assertions.

The built images retain Debian-managed packages and their normal apt sources. A corrected Debian package whose version compares higher supersedes the local build through normal APT selection. If Debian backports the fix at a lower version, verify the advisory and the complete package set before switching the image recipe or performing a controlled downgrade. Installer udebs are refreshed by building the installer again. Never substitute a package on version ordering alone.

## X.Org disposition

The signed Xwayland source is version 24.1.15. X.Org identifies this release as fixed for CVE-2026-109091, CVE-2026-109092, CVE-2026-109093, CVE-2026-109094, CVE-2026-109095, CVE-2026-109096, CVE-2026-109903 and CVE-2026-109904. Its earlier 24.1.10–24.1.14 release fixes remain included.

The Debian GTK installer uses a standalone X.Org server and its X11 libraries. The live and installed roots also have separate X11 packages. The retained runtime and GTK initrd inventories identify these packages. Recheck the actual revision 17 inventory and every relevant advisory before clearing publication.

| Separate component | Identified package version or role | Disposition |
| --- | --- | --- |
| `xorg-server` | `2:21.1.16-1.3+deb13u4` for the runtime and `xserver-xorg-core-udeb` | Debian still lists the November server fixes as open in Trixie. The graphical installer carries this server. |
| `libxfont` | `1:2.0.6-1+deb13u1` for runtime and udeb | CVE-2026-109909 and CVE-2026-109920 remain open. Separately evaluate the font-server configuration for CVE-2026-59679 and CVE-2026-44950. |
| `libfontenc` | Runtime `1:1.1.8-1+b2`; the GTK initrd also has a udeb | CVE-2026-109908 remains open. |
| `libx11`, `libxi`, `libxrender` | Runtime and GTK initrd packages are present | October client-library fixes require separate review, including CVE-2026-88806, CVE-2026-88807 and the libXi parser advisories. Evaluate connection to a hostile X server against the deployed configuration. |
| `libxpm` and `libxtst` | Runtime packages present; absent from the retained GTK initrd status | Review October library findings against their Trixie backports and runtime call paths. |

Upstream and Debian references are [Expat 2.11.0](https://github.com/libexpat/libexpat/releases/tag/R_2_11_0), [X.Org upstream advisories](https://www.x.org/Development/Security/), [Debian xorg-server tracker](https://security-tracker.debian.org/tracker/source-package/xorg-server), [Debian libfontenc tracker](https://security-tracker.debian.org/tracker/source-package/libfontenc) and [Debian libxfont tracker](https://security-tracker.debian.org/tracker/source-package/libxfont).
