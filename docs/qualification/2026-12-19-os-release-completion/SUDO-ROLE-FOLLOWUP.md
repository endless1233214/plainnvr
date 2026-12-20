# Sudo log-server applicability: revision 26

Individual rows: [CVE-2026-149763](https://security-tracker.debian.org/tracker/CVE-2026-149763)
and [CVE-2026-150135](https://security-tracker.debian.org/tracker/CVE-2026-150135).
Both concern remote denial of service in sudo_logsrvd's message processing, rather
than ordinary local sudo authentication. Debian still lists shipped trixie
`1.9.16p2-3+deb13u5` as vulnerable; sid `1.9.17p2-13` is marked fixed.
Do not substitute sid binaries into the appliance or treat the tracker as proof
of a qualified trixie correction.

The frozen revision 26 root archive was streamed from a read-only, noload mount.
No service was executed. The mount was released afterward. The adjacent
sudo-role.json records exact binary/configuration hashes and static startup scan
results; inspect-sudo-role.py preserves the reproducer. Prior root/archive identity
and qualification remain unchanged.

Evidence: sudo_logsrvd and its configuration are present. All 464 regular files
under packaged systemd, SysV init/rc, cron and supervisor startup paths were
checked for sudo_logsrvd references; none was found. The sudo.service symlink is
masked to /dev/null. SysV sudo startup links exist, but their target is included
in the scan and contains no sudo_logsrvd reference. Repository app/appliance code
also has no sudo_logsrvd launcher. These results narrow the affected execution
path; they do not establish absence of the vulnerable binary.

For each advisory, proposed disposition is **not reachable through the measured
default packaged startup configuration**. Final release disposition remains open
until disposable candidate runtime evidence confirms no log-server process or
listener and the installer/startup inventory is reconciled. Do not equate static
scan success with a live runtime observation.

For upgrades, retained administrator configuration can enable a custom log server
outside these packaged startup paths. Default-image evidence cannot exclude that
case. Confirm the supported upgrade configuration or qualify the applicable
correction before making an upgrade-wide exclusion. No production inspection was
performed. Reopen on startup changes, remote sudo logging adoption, installed
service changes or alternate executable paths. No owner risk acceptance or alert
dismissal is recorded. The separate sudoedit and other sudo rows are unaffected.
