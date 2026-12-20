# Maintained core collection mitigation — component qualified

The offline integration utility, fifteen regressions and ordinary disposable-QEMU
component qualification passed. `coredump-component-qualification.json` binds the
exact package, source, configuration and sanitized receipts. This supersedes the
preparation status below; no successor artifact or production system was changed.

The parent technical review required exact root:root/0644 verification of managed
files, policy metadata and preserved vendor configuration. Those checks passed
after package installation and same-version reconfiguration. The exact Debian
baseline defaults were authenticated separately: manager/PAM soft zero, hard
infinity. The new `64M:infinity` manager limit preserves that existing hard limit;
explicit owner limits or changed vendor files are rejected for review.

The unprivileged `nobody` fixture used an ordinary deliberate process termination,
with no credential transition or vulnerability reproduction. The maintained pipe
collected a 590,785-byte compressed core as root:root/0640 in its protected directory;
`coredumpctl` supplied metadata. Only that synthetic raw core was removed afterward.
The collector package was the only package added. `fs.suid_dumpable=0`, recorder
PID, configuration, database schema/settings/users and all 662 completed recordings
were preserved; 664 recordings existed afterward and new segments continued.

Unit validation used exact systemd 257.13 and disabled only rendering of manual
pages because the minimal staging root lacks a manual reader. The package manuals
remain intact. The worker slice loaded a 250 ms-per-second CPU quota, 256 MiB memory
cap and 32-task cap; the socket loaded two connections, one per source. No stress
or concurrent-crash qualification is claimed. Per-file atomic replacement and
idempotent preparation do not constitute an all-files filesystem transaction.

Offline build integration is now implemented and qualified separately in
`coredump-offline-build-integration.json`. The exact reviewed collector is held out
of automatic chroot installation, with a temporary negative APT pin. After the
base chroot finishes and API filesystems are unmounted, the offline helper prepares
and checks the diversion/policy before configuring the package. The build-only pin
is removed before binary construction. The protected package lock binds its hash.

The actual helper passed in a private mount-namespace overlay over the read-only
frozen factory root. Package configuration, its ordinary triggers, policy checks
and package audit passed. Expected postinst messages report that sysctls cannot
be written because the offline root has no live `/proc`; host sysctl values and
frozen package/account/identity metadata were unchanged. The overlay was unmounted.
The existing builder's live-build **1:20250505+deb13u1** scripts were inspected
read-only to verify preference paths, cleanup and binary-stage ordering. This was
not another ISO build.

Twenty-three staging regressions and both shell syntax checks pass. Factory roots
with nonempty/redirected collector storage or ELF core dumps are rejected before
ISO/RAUC packing. RAUC additionally excludes collector contents; both resulting
archive member inventories reject collected entries. Nothing silently deletes
diagnostics from an input root. Exact successor installation/RAUC/slot qualification
remains pending. CVE-2021-3864 is a component-qualified mitigation, not a claim
that kernel semantics were fixed or that a security risk was accepted.

## Newly enabled component security reconciliation

`systemd-collector-applicability.json` reconciles every systemd baseline/delta row
and the preserved complete vendor source metadata: 63 records, 57 resolved and the
same six open IDs already in the baseline. No collector-absence exclusion carries
over. The newly shipped collector's three known advisories are vendor-fixed in the
exact 257.13 package; their fixed versions remain individual in the accompanying TSV.

The collector package adds neither oomd nor homed, so the two affected-component
exclusions remain scoped to their measured absence. CVE-2013-4392 remains open for
preserved/custom SELinux policy: Debian restricts its applicability to SELinux, but
SELinux is compiled and default AppArmor does not establish a whole-appliance
exclusion. The three existing journal conditional records remain unapproved and
were not subjected to additional cryptographic investigation. Collector activation
also introduces an ELF/debug-metadata consumer; unrelated unresolved elfutils
findings require their own caller assessment and are not cleared by this review.

## Preserved preparation review

The following dated preparation text records the earlier state before the
component tests and source integration above; its unperformed steps are historical.

CVE-2021-3864 remains open. The disposable VM has `kernel.core_pattern=core` and
`fs.suid_dumpable=0`. The latter alone does not exclude the advisory's descendant
credential case. No credential-transition test or core generation was performed.

Debian's matching `systemd-coredump 257.13-1~deb13u1` is available and authenticated:
SHA-256 `37cbea4723c82a9a23f9984ed09319d0ace48eee8e8bde4b9c556d91c1cfaed6`,
118,280 bytes. Existing systemd and libsystemd-shared already have that exact
version; libc6 satisfies the dependency. No systemd upgrade or debugger is required
for collection and `coredumpctl` metadata. The package was extracted, not installed.
APT simulation against copied frozen status passed: one new collector package,
zero upgrades and zero removals. Ordinary collection qualification remains required.

The protected collector replaces current-directory core creation with the
maintained kernel-to-service pipe and controlled external storage. Debian documents
this interface in [systemd-coredump(8)](https://manpages.debian.org/trixie/systemd-coredump/systemd-coredump.8.en.html).
The saved tracker snapshot reports its collector advisories CVE-2022-4415,
CVE-2022-45873 and CVE-2025-4598 resolved before the selected version. This is
vendor metadata, not qualification of the proposed configuration.

## Installation detail that must be addressed

The package's `50-coredump.conf` sets `fs.suid_dumpable=2`. Its postinst explicitly
applies that file, so merely shipping a later sysctl drop-in would not prevent the
maintainer script from changing the established value during configuration.

The prepared approach uses a declared local `dpkg-divert` for exactly
`/usr/lib/sysctl.d/50-coredump.conf`, established before unpack/configure. Debian's
file remains preserved as `.distrib`; the reviewed managed file at the original
path uses the identical collector invocation, `core_pipe_limit=2`, and retains
`fs.suid_dumpable=0`. Postinst then reads the managed file. This is a proposed
package integration change, not executed approval or a modified vendor package.
Subsequent updates must compare the diverted vendor file and reopen this review
if collector arguments, package identity or upstream defaults change. Existing
owner sysctl overrides must be detected; they must not be silently overwritten.

The package also raises manager, user-manager and PAM core limits to infinity.
Prepared later drop-ins use a finite 64 MiB soft limit instead. Existing hard
limits and explicit service limits remain meaningful. No diagnostic service is
globally disabled.

## Prepared resource and diagnostic bounds

Configuration files are staged only in
`D:/PlainNVR-024-release-completion-2026-12-19/coredump-review/proposal/`.

* External compressed cores, 64 MiB processing/storage per core, 128 MiB aggregate
  target, and at least 1 GiB free-space target. Namespace entry remains disabled.
* At most two concurrent connections, one per source; a separate diagnostic slice
  caps worker CPU at 25% of one CPU and memory at 256 MiB. Each worker has a
  128 MiB limit, 16 tasks, idle I/O scheduling, low priority and a 30-second limit.
* Vendor socket permissions, service sandboxing and two-week age cleanup remain.
  The kernel-invoked intake is distinct from the worker slice; complete intake
  resource isolation has not been demonstrated.

The size settings follow [coredump.conf(5)](https://manpages.debian.org/trixie/systemd-coredump/coredump.conf.5.en.html).
Aggregate disk limits can be exceeded temporarily while cores are processed, so
they are not a hard filesystem quota. Large-process full dumps may be unavailable;
ordinary metadata and bounded diagnostics must remain useful. Recording continuity
under normal synthetic collection must be measured before integration.

`/var/lib/systemd/coredump` belongs to the current root slot, not the recordings
bind mount. No new persistent data format or database path is proposed. Existing
startup/recovery tools collect bounded journal text; they do not collect raw cores.
Memory images may contain credentials and must not be automatically exported or
included in qualification evidence. The bundle/ISO clean-root checks must explicitly
reject/exclude collected cores before a successor build.

## Remaining ordinary checks

1. Review the local diversion, managed configuration and install/upgrade ordering.
   Dependency closure against the frozen inventory passed without package removal.
2. Validate units/configuration using the exact systemd version in disposable
   staging. Verify `suid_dumpable` stays zero throughout package configuration and
   that owner override conflicts fail visibly.
3. In a disposable VM, collect a small intentionally terminating unprivileged
   fixture with no credential transitions. Confirm pipe routing, restricted stored
   core permissions, `coredumpctl`/journal usefulness, resource limits and continued
   synthetic recording. Do not reproduce CVE-2021-3864 or other collector defects.
4. Qualify a supported package upgrade/reconfigure and root-slot transition with
   the diversion intact. Confirm no raw core enters a release artifact. Reconcile
   the individual advisory as mitigation only after exact configuration qualifies.

No package installation, active sysctl/service change, kernel pin, successor
build, risk acceptance or protected approval has occurred in this review.
