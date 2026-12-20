# ALSA backport package qualification

Unsigned Debian packages **1.2.14-1+deb13u1+plainnvr1** built successfully in a new
isolated trixie container limited to one CPU and 2GiB memory. Scratch-backed files,
authenticated exact source, locked reviewed patches/postimages and unchanged Debian
build rules were used. The builder is stopped and its outputs retained. Official
keys, physical audio devices and production were not accessed. No active OS package
lock was changed.

| Package | SHA-256 |
| --- | --- |
| libasound2t64 AMD64 | `164cac7cfdff2f1eedf3854fd8e37fede0a47473dea931afc2f2837dc5652484` |
| libasound2-data all | `9f2c702866bebf746c05d62e2d39229ee660a88d10eb8aecebd75adfb95edad4` |
| libasound2-udeb AMD64 | `947601e9ee167b7bda0b5ce03bdeaf4c3a3c0d49dbe58e49cbf3bdf8b46911c5` |
| buildinfo | `2ba7ea3918d09106a95fcd3ecc30b409f78ba9f9d908c853e2788eeb57e6ff40` |

The exact runtime library hashes to
`38b0a87fd926415020c79e01c73af1df0447bef0ea008945c18a598a7fc01b76`;
the extracted udeb library to
`b213f24b6cd4b83a24f622f6bc363fca7b7972e80041714db532d518b30cc108`.

Both actual package libraries passed ordinary valid configuration checks:
null PCM output, stereo route output, sparse multi-PCM opening/closing and three
ordinary control-name identifiers. Null and route fixtures accepted ordinary
silence frames. No physical device, malformed input, boundary stress or exploit
reproduction was used. The ordinary fixture is committed alongside the recipe.
Exported dynamic symbol names/versions match all **1,835** original exports, with
no additions/removals; Debian's symbol checks also completed. This is not proof
of all behavioral ABI compatibility or arbitrary hardware support.

The complete Debian binary build retained normal features and generated additional
development/documentation/topology packages. **The topology output is not approved
for OS integration and is not fixed for CVE-2026-96674.** Current shipped scopes
exclude that absent component; do not transfer that exclusion if adding its package.
Broader relative-path API patches remain outside this narrowly reviewed backport.
Documentation generation emitted link warnings; there was no failed compilation
or package build. A second byte-for-byte reproducibility build was not performed.

Outputs and buildinfo are in
`D:/PlainNVR-024-release-completion-2026-12-19/alsa-packages/` with SHA256SUMS.
The adjacent `alsa-package-SHA256SUMS`, ordinary-check log and ABI JSON preserve
sanitized evidence. Runtime integration still requires independent exact-package
inspection and affected browser/installer qualification, followed by successor
artifact binding. Current candidate advisory rows are not marked fixed by a
separate package build.

## Subsequent exact-package VM integration

The parent independently rechecked the three package hashes and package/version/
architecture fields. Runtime and data packages are now installed in the disposable
QEMU browser VM. `dpkg --audit` is empty; ordinary null, route, sparse-multi and
control-name checks passed there. Chromium process mappings explicitly resolve to
the new library with the hash above. No topology package was installed.

The first raw `dpkg -i` attempt hit the versioned data/runtime Breaks dependency;
the following apt transaction also refused the partially configured state. A
normal `dpkg --auto-deconfigure -i` transaction completed both matching packages
and configuration, without forcing dependencies. Preserve the failure log and
successful reconciliation; neither failed attempt is a qualification pass.

Against the changed library, actual Chromium passed six recorded checks: MSE
decode/clock progression, CSP inline-script rejection, WebRTC decoded frames
0→6, authenticated recording playback/seek, and HTTPS/file navigation denial.
The harness subsequently stalled at `page.bringToFront` after its checks. Restoring
the default kiosk ended that harness with a closed-target error; its JSON retains
`partial: true` and the failure. The six recorded checks passed, but the harness
as a whole did not exit successfully. Separate WebAudio offline rendering and
live audio-context creation passed (44.1 kHz, two output channels). This does not
test physical speakers or device-specific audio hardware.

The temporary debugging configuration was removed. The default kiosk/backend
are active; renderer seccomp=2 and NoNewPrivs=1 were verified again, with unchanged
Chromium, sandbox and policy hashes. Corresponding `alsa-*` logs/JSON are retained.

Successor source now pins the three qualified ALSA packages. Both text and GTK
installer gates require the corrected udeb; focused checks accepted the exact
version and rejected old/missing versions. This strengthens coverage for both
existing installer scopes. The successor installer and RAUC bytes still require
their own build and qualification; no revision 23–26 artifact was changed.
