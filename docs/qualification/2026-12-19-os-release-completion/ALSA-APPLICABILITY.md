# ALSA exact-component applicability supplement

This is technical evidence for revision 26 and unchanged successor components,
not risk acceptance, scanner dismissal, protected approval or a package fix.

## Provenance and packaging

The authenticated trixie source record is **alsa-lib 1.2.14-1+deb13u1**.
The InRelease copied from the existing authenticated builder lists verified with
the preserved Debian archive keyring. The uncompressed Sources hash and length
match its SHA256 section; each downloaded source file matches that Sources record.
The archive/source chain, rather than independent uploader-signature verification,
is the authentication asserted here. Raw intake, source, inspection and hashes are
under `D:/PlainNVR-024-release-completion-2026-12-19/alsa-review/`.

* Source tar: `be9c88a0b3604367dd74167a2b754a35e142f670292ae47a2fdef27a2ee97a32`
* Debian tar: `8c04f2d76c4566f21d044ea52eed39d97bdbf5a5a9cb21582662dd76f2dad38e`
* Offline libasound2-udeb: `3117b23cffeba0bdc2eb4fef7960271594f3d5ff073a59fe1b6eded43b665190`
* Extracted udeb libasound: `0e2227bec588ef7f9e14553b9e6ff7d375bf792c1cdc1ba344510dbc569e80cc`
* Preserved build chroot libasound: `0faa79c7a37189b9efcd9bff5874cd1af1c05b0cc66831733087d84cbe87e811`

The last two libraries differ and are not treated as one binary. The build-chroot
hash is identified as such; this inspection did not newly hash the installed VM
library. Frozen five-scope package identities and root file inventory are reused.

`src/topology/Makefile.am` compiles topology `ctl.c` into **libatopology.la**,
which links to libasound, not vice versa. `src/Makefile.am` lists libasound's source
and component libraries without topology. Debian builds with `--disable-static`.
`debian/libatopology2t64.install` places libatopology in a separate binary package;
`debian/libasound2-udeb.install` includes only libasound and its configuration.
The two active Debian patches do not change this division.

The exact five-scope `sources.tsv` has no libatopology package. The root archive
inventory has no libatopology file; the offline udeb content listing likewise has
none. Export inspection of both measured libasound binaries finds no `snd_tplg_`
API, while the config loader, ASCII control parser and multi-PCM APIs are present.
The exclusion below rests on source/build/package separation and actual contents,
not merely an unsuccessful string search. `alsa-topology-conf` is data, not the
absent topology decoding library.

## Individual dispositions

| Advisory | Root / installed | GTK / text / offline | Disposition and reopening |
| --- | --- | --- | --- |
| [CVE-2026-96674](https://security-tracker.debian.org/tracker/CVE-2026-96674) | Affected topology component absent | Affected topology component absent from represented ALSA packages | Scoped component exclusion for these Debian package matches. Reopen if libatopology, a topology tool or a new statically embedded implementation is added. Source package remains vulnerable. |
| [CVE-2026-56109](https://security-tracker.debian.org/tracker/CVE-2026-56109) | Config parser present; input-boundary review remains open | Config parser present; input-boundary review remains open | Debian calls the issue unimportant because configuration parsing does not cross a meaningful boundary. That is not automatically an appliance exclusion. |
| [CVE-2026-90781](https://security-tracker.debian.org/tracker/CVE-2026-90781) | ASCII element parser present; review remains open | Parser present; installer callers need review | Absence of amixer/alsactl in root is insufficient: library control-remap and UCM code invoke the parser internally. |
| [CVE-2026-96675](https://security-tracker.debian.org/tracker/CVE-2026-96675) | Multi-PCM implementation present; input-boundary review remains open | Multi-PCM implementation present; input-boundary review remains open | Do not exclude merely because the normal audio device is not configured as multi PCM. |

All four remain unfixed in the supported trixie source listed by the current
Debian tracker. No unstable binary package was substituted or installed.

## Concrete remaining boundary review

The stock ALSA configuration imports `/var/lib/alsa/conf.d`, system configuration,
`~/.asoundrc` and XDG configuration. The packaged main config is root:root 0644.
The kiosk is an unprivileged `plainnvr-kiosk` user with a 0700 home, but that home
is writable by the kiosk user; the current service has no ProtectHome setting.
This does not itself establish a privilege crossing or an external-input path.
Supported upgrades may retain local configuration and must be assessed separately
from clean installation. Audio parsing, camera media and ALSA config text must not
be conflated. Parent process sandboxing does not prove that native library parsing
is fixed or unreachable.

For 90781, source callers include `control/control_remap.c`, `ucm/main.c` and
`ucm/ucm_cond.c`, in addition to CLI consumers. Review UCM/card-profile origin and
installer state/config handling before deciding a supported-input exclusion.
For 56109 and 96675, establish who can modify every loaded config and whether
privileged consumers accept user-controlled selections. No malformed inputs,
exploit reproduction, new build or configuration changes were used here.

## Follow-up caller, configuration and upgrade inspection

A read-only direct ELF dependency scan of the preserved build root found Chromium
as the only direct `libasound.so.2` consumer. No ALSA startup/service unit was found.
This does not claim absence of all dynamically loaded consumers. Packaged ALSA
configuration files have no group/other write permissions; `/usr/share/alsa` is
root:root 0755. `/etc/asound.conf`, `/etc/alsa`, `/var/lib/alsa` and UCM2 profiles are
absent in that root. The kiosk home is UID985/GID987 0700; root's home is 0700.
The measured source wrapper opens PCM devices and enumerates device hints; media
payloads are not supplied as ALSA configuration text. This narrows the remote media
path but is not a global input exclusion or proof about all physical audio hardware.

The stock RAUC `copy_machine()` does not copy ALSA system files or user homes.
It **does** preserve kiosk systemd drop-ins. Such a drop-in can change environment
or execution configuration; an upgrade-wide exclusion requires examining that
preserved input. Ordinary NVR data and recordings are separate persistent paths.
No existing appliance was inspected or changed in this review.

GTK/offline `alsa-utils-udeb` contains amixer and alsactl plus the installer root
startup script `S37alsa-utils-udeb`. That script calls packaged `utils.sh` functions
with `all`; the helpers derive numeric card indices and issue fixed short mixer
control names. This is a bounded startup argument route, not arbitrary camera
metadata or a user-supplied saved state. Nevertheless, library configuration and
other installer consumers remain relevant, including accessibility audio. Text
installer inventory does not include alsa-utils-udeb; do not transfer GTK caller
presence to text. These observations narrow all three open rows without silently
changing them to cleared.

## Small upstream corrections prepared, not integrated

Two Debian-referenced upstream commit patches were fetched over HTTPS with their
exact commit identities and applied at fuzz=0 to a separate copy of the exact
authenticated 1.2.14 source after its existing Debian patches:

| Advisory | Commit | Patch SHA-256 |
| --- | --- | --- |
| 56109 | `536dd6f8affdf5197c12a63a71c92a70b2833cc0` | `5f10936d71a89401716b378b650f2cc752c998c5f2df8601c4c3fcaf4b3df0c7` |
| 90781 | `f84cd4ced7b36fddb8e4ee24404cf7c091d27020` | `fc88545f165594e9e7119b3c934562fcc71a7c8b2f4c78999e85662e669d02af` |

The first propagates a negative parser read result to existing cleanup. The second
reserves terminator space in both actual name-parser loops. Resulting source hashes:
`src/conf.c` **d783aa787a481cba8226a4e354e757493d909db2d8777fe4e13456729faf9b27**;
`src/control/ctlparse.c` **bc58568f06037f82ffc4c743fdad596be83f419b56e15b40ff5eafbe2bab5609**.
Offsets were -8 and -12 lines respectively; no local hunk adaptation occurred.

The second commit mentions `1e27d63ef6d1dcf7d1f1a1e1eca3ea779e7de377`.
Inspection explains why that modern predecessor does not apply: its numid buffer
loop is absent from 1.2.14, which uses atoi and a digit-advance loop there. Its
forward application was attempted only on the disposable copy and failed; the
reject is preserved, and no approximation was introduced. The two name loops
actually shipped are covered by f84cd4c. This is a compatibility review observation,
not completed independent approval or binary qualification.

PR527, referenced for 96675, returned HTTP404 through both GitHub API and direct
patch access. Its correction was not invented or replaced by an unrelated patch.
The two available patches still require independent review, package construction
and ordinary functional qualification before release integration. No local
signature verification of these upstream patch messages is asserted. No package
version, lock, installed library or advisory status changed.

## Authenticated Debian correction recovered after the PR access failure

The earlier PR527 404 is only an access failure, **not correction unavailability**.
The preserved sid index contains multiple alsa-lib versions. Explicit selection of
**1.2.16.1-3**, after re-verifying sid InRelease and its compressed Sources hash,
recovered Debian's reviewed patch series and changelog. Every source envelope
file was verified against that index. The initial first-match selection of the
older version was corrected, with its intake record preserved separately.

Debian includes 96674's topology size checks and five patches under 96675. The
PCM corrections are route channel-dimension bounds (part1), multi binding checks
(part2), and a subsequent compatibility/error-cleanup correction (part5).
**Part5 is essential**: part2 alone rejects valid sparse mappings and leaks error
allocations. Parts3/4 introduce a broader relative-path API and change configuration,
UCM and topology path handling; they require separate compatibility review and
were not silently added to the older ABI.

A source-only older-version PCM backport was prepared in `alsa-review`:
`debian-trixie-pcm-correction.patch`, SHA-256
**b112a65bf091a79733c0aaaea06c2235b4a3ef3247ac3de9ddbaaf9c769715a3**.
It includes parts1/2/5's selected PCM corrections and preserves sparse mappings.
The part5 cosmetic brace-removal hunk failed due to an older whitespace context;
the combined local diff deliberately retains those braces. No functional hunk
from the selected PCM patches was dropped. Fresh-copy fuzz=0 application and
postimage equality passed; this is source preparation, not compilation or runtime
qualification. The route limit and sparse mapping behavior still require ordinary
valid-configuration regression coverage before integration.

Postimages: pcm_route.c
`cb01e8f37501c781e255488156c4ed1a252af8740d7395303661b5cf96c2346f`;
pcm_multi.c
`5acaee5ccd7b34430377f1906fb878a87ee708a6536908ba55f7d31608d83655`.
The topology correction is now authenticated and preserved for review; its affected
library is absent in current shipped scopes, so no speculative topology rebuild
was performed. `sid-intake.json`, `pcm-backport-review.json`, original Debian
patches and the failed-hunk log remain in raw evidence. All unresolved advisory
dispositions remain unchanged pending independent review and package qualification.
