# Three local kernel backports for independent review

These patches correct three confirmed findings in copies of authenticated Debian
linux-source-6.12 6.12.122-1. They are **local adaptations of released upstream
corrections**, not patches represented as approved by upstream or Debian. No
candidate package lock, runtime source, installed kernel or frozen artifact has
been changed. Individual security rows remain affected until replacement bytes
are built and qualified.

The current Debian kernel-team records still mark 6.12/trixie corrections needed
for [cpuset 98972](https://kernel-team.pages.debian.net/kernel-sec/CVE-2026-98972.html),
[SCSI 99934](https://kernel-team.pages.debian.net/kernel-sec/CVE-2026-99934.html), and
[GUP 99664](https://kernel-team.pages.debian.net/kernel-sec/CVE-2026-99664.html).
This establishes the tracker state, not a replacement for a final authenticated
APT availability check before choosing a kernel package.

The already authenticated trixie-security Packages snapshot used for official
Chromium inspection was also checked: InRelease date December 20 09:04:01 UTC,
valid through December 27 09:04:01 UTC. Both linux-image-amd64 and
linux-headers-amd64 still select 6.12.122-1. The signed image entry is
linux-image-6.12.122+deb13-amd64, package SHA-256
`0a8bcdd2e6177a15a3226a1e0e51b9b2d1d7b8f7a4c803fbcf934534f94350f1`.
Packages SHA-256 is
`ec8cd1a37c92c98d6958da07efbcf487437a70a73aea19ca34f24af5d9485d18`;
InRelease SHA-256 is
`0f039dcc937855374fe78153b7987864cb57bb55d203da23b18504e328b10e83`.
The preserved `browser-official-inspection` evidence supplies the verified
signature/index binding. This snapshot contains no newer security metapackage
selection; it does not claim that every other Debian suite was freshly checked.

## Changes and compatibility

* **CVE-2026-98972:** upstream
  [e06b678e3b4e12fdaa0b51a7a5a54abc5dbd6469](https://github.com/torvalds/linux/commit/e06b678e3b4e12fdaa0b51a7a5a54abc5dbd6469)
  caches cpuset v2 mode during bind and reads it with READ_ONCE. This backport
  preserves all operative additions/removals and places the declaration beside
  6.12's existing isolated_cpus global. No cgroup semantics or features are disabled.
* **CVE-2026-99934:** upstream
  [085bb18a0b91007f04ddca13af30277c78040157](https://github.com/torvalds/linux/commit/085bb18a0b91007f04ddca13af30277c78040157)
  marks the disk dead when runtime resume fails during removal. This backport
  retains the older int/device-pointer remove callback signature and applies the
  identical check and operation. Successful resume behavior is unchanged. As
  upstream documents, a temporary resume failure at removal becomes permanent;
  the resulting failed I/O behavior requires disposable storage qualification.
* **CVE-2026-99664:** upstream
  [79cb51d538abc459f74e046d27797d36b133ce0e](https://github.com/torvalds/linux/commit/79cb51d538abc459f74e046d27797d36b133ce0e)
  rechecks PUD presence and leaf status under the lock, releases the lock before
  the non-leaf fallback, and validates the passed PUD before PMD traversal.
  The local adaptation preserves 6.12's follow_page_context and devmap reference
  management while transferring that control flow, including the upstream final
  return behavior. Both calls to follow_pmd_mask supply the validated PUD value.

A [proposed four-patch 6.12 series from Sasha Levin](https://lore-kernel.gnuweeb.org/stable/20261112023429.1348841-1-sashal%40kernel.org/T/)
also exists for GUP. Its first three patches remove older devmap/pgmap handling.
Those broad refactoring prerequisites were not imported into this narrowly scoped
adaptation. Their presence in a proposal is not proof of released 6.12 support.
Independent review must explicitly check the retained 6.12 reference model and
changed NULL/error return paths before approving this local patch for integration.

## Completed checks

Each patch passed exact forward application to a fresh source copy. All resulting
files matched the prepared postimage hashes in `manifest.json`. No fuzz or manual
post-application edits were used.

With matching packaged headers/config and GCC 14, original per-directory Kbuild
files compiled cpuset.o, sd.o and gup.o in a private writable overlay with one job.
The verbose commands confirm cpuset/GUP retained built-in compilation context;
SCSI retained module compilation context, matching CONFIG_BLK_DEV_SD=m.
Compilation and generated symbol-version checks passed without warnings/errors.
No full kernel link, modpost, boot or runtime behavior is claimed for these three
object checks. Configuration and baseline Module.symvers hashes were unchanged.

| Object | SHA-256 |
| --- | --- |
| cpuset.o | `5814cbdb4e7b92a8723f4d96ca6b835be6c505ff3720b0fc37d7311c2c743def` |
| sd.o | `6d4007d6d20a852270b45580137f77a5fa0c9e094b5feaed173edccb746ba733` |
| gup.o | `557ff96d7dcd8be0d278fca87b4d2a42164fd8df6a0622e3f32e646dde5d7b4a` |

`compile-results.json` binds logs and object identities. Complete source material,
the preparation script, compile script and logs are preserved under
`D:/PlainNVR-024-release-completion-2026-12-19/kernel-source-check/`.
Scratch objects remain under
`/mnt/plainnvr-chromium159-build/plainnvr-kernel-three-components-20261220`.
No signing, key access, installation, module loading, exploit/race reproduction,
production operation or risk acceptance occurred.

Remaining gates are independent technical review, authenticated package/source
selection, consolidated kernel packaging/linking and affected disposable runtime
qualification. These patches do not clear other kernel findings.
