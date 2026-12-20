# L2CAP isolated component compilation prerequisites

Read-only inspection found the required matching headers and toolchain in the
frozen build chroot at
`/mnt/plainnvr-r26-browser-runtime/build/iso26/chroot`:

* `usr/src/linux-headers-6.12.122+deb13-amd64` (9.2 MiB), including generated
  autoconf, auto.conf, utsrelease and Module.symvers.
* `usr/src/linux-headers-6.12.122+deb13-common` (80 MiB), with common includes.
* `usr/lib/linux-kbuild-6.12.122+deb13`, including objtool and modpost.
* GCC 14, make, binutils and pahole. Config compiler identity is Debian
  `x86_64-linux-gnu-gcc-14 (Debian 14.2.0-19) 14.2.0`.
* Exact full `net/bluetooth` source is 1.9 MiB in the frozen authenticated
  `linux-check/linux-source-6.12` tree. It contains the existing Kbuild component
  rules; do not substitute a handwritten minimal link recipe.

`CONFIG_BT=m`, `CONFIG_BT_6LOWPAN=m`, `CONFIG_6LOWPAN=m`,
`CONFIG_BT_LE_L2CAP_ECRED=y`, `CONFIG_MODVERSIONS=y` and both BTF config options
are enabled. No Bluetooth feature needs disabling for component compilation.

Measured SHA-256:

| Input | SHA-256 |
| --- | --- |
| boot config | `16df549cbe0ee7192599493a86ca7606994888e5c10f71285ad2def4d744c6f8` |
| headers .config | `77df08ea2c464a0267824534cb1a0a8aef78747ce1b6df4b58a336b36841108e` |
| Module.symvers | `8180121fd81481365b775dc0bf6fb3ffa35be7d3a9962bb70615bb43f2c26d02` |
| generated autoconf.h | `beb86d711f29023070e05b6c1fac5988eda334183b6505b34f95b223fa94d543` |
| generated utsrelease.h | `c6ee8d6ddc5895ef0c118e92bca7c50c4a8a6e77b3a5513f13326fc9e8036e3d` |
| include/config/auto.conf | `147c91f6021016caa004172f3dfb92543e410b3034ed0f9d2f54ac2b255137a0` |

The headers .config differs from boot config only in four Debian build-only
entries: BUILD_SALT, MODULE_SIG_ALL, MODULE_SIG_KEY and SYSTEM_TRUSTED_KEYS.
Retain the packaged headers configuration. No signing key was opened. The
configured signing-key pathname is not an authorization to access it.

## Prepared procedure; not executed

1. Use an isolated writable overlay/copy of the matching chroot. Keep the frozen
   source and original headers read-only. Preserve symlinks and the common
   Makefile's absolute `/usr/src/...` reference within the isolated root.
2. Copy the entire `net/bluetooth` directory to a new scratch source directory.
   Use the already checked five-patch postimages for l2cap_core.c, l2cap_sock.c
   and 6lowpan.c. Replace only the **writable copy** of the common headers'
   `include/net/bluetooth/l2cap.h` with the checked postimage. Verify all four
   postimage hashes against `source-postimage.sha256` before compilation.
3. Keep original packaged header configuration and Module.symvers. Record tool
   versions and input hashes. With at most two jobs, compile through existing
   Kbuild in the isolated root, for example:

   ```sh
   make -C /usr/src/linux-headers-6.12.122+deb13-amd64 \
     M=/work/l2cap-source/net/bluetooth CC=x86_64-linux-gnu-gcc-14 \
     -j2 modules
   ```

   This may compile additional enabled Bluetooth submodules according to the
   unchanged Kbuild file. Do not run modules_install, depmod, insmod or modprobe.
   The modules target does not invoke the modules_install signing stage. Do not
   disable signature enforcement, change config or access signing keys.
4. Require clean compilation, composite object linking and modpost, including
   `bluetooth.ko` and `bluetooth_6lowpan.ko`. Do not suppress unresolved symbols,
   force modpost warnings or use old module binaries to fill a failed build.
   Inspect vermagic, expected exports and relocation/symbol results; preserve
   complete log and hashes of generated objects/modules.
5. If Kbuild skips BTF because the corresponding vmlinux is unavailable, record
   that limitation explicitly. Do not claim full Debian package/BTF verification.
   Component compilation is not kernel packaging, module loading, boot testing,
   source acceptance, official signing or runtime security clearance.

The inventory script and raw output are retained in
`D:/PlainNVR-024-release-completion-2026-12-19/kernel-l2cap-review/` as
`inventory-compile.sh` and `compile-inventory.txt`. No compile was started during
this preparation; current affected findings remain open.
