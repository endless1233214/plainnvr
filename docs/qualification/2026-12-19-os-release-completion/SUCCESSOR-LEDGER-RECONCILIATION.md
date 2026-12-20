# Scoped successor security reconciliation

`successor-ledger-reconciliation.tsv` preserves all **1,312** baseline/delta pairs
and adds current component decisions without replacing frozen revision 26 fields.
The source/hash-bound input list and exact per-component counts are in the adjacent
JSON. Three historical vendor-fixed collector advisories are explicitly added for
the newly enabled component, producing **1,315** total pairs. **223** pairs now have
explicit successor component projections. The old
812 screening holds are not presented as 812 confirmed reachable vulnerabilities.

| Component | Current individual dispositions |
| --- | --- |
| Chromium | 18 corrected official-package rows; actual browser/media component qualification passed |
| curl | 8 corrected qualified rows, 13 component exclusions, 31 reviewed-consumer exclusions retaining custom-consumer boundaries |
| libxml2 | 7 corrected qualified rows, 5 component/branch exclusions, 6 reviewed-consumer exclusions retaining custom-caller holds |
| System SQLite | 5 corrected qualified rows, 3 absent-component proposals, 14 supported-input proposals; compiled vulnerable code may remain |
| Python | 1 newly corrected qualified framing row; other Python findings remain individual |
| XZ | 3 corrected qualified rows, retaining their Debian TEMP and upstream GHSA identities |
| BusyBox | 27 component corrections qualified, 5 correction/integration holds, 2 specified-path exclusion proposals; runtime and installer scopes preserved |
| elfutils | 5 absent CLI-component exclusions, 2 collector-only exclusions retaining other/custom library-caller holds |
| glibc | 3 maintained corrections prepared with component qualification pending; 8 individual scoped dispositions retaining conditions |
| Perl | 12 individual supported-path/caller dispositions and corrective routes; optional/custom scopes remain explicit |
| sudo | 2 measured default log-server-role exclusions; retained/custom configuration still held |
| initramfs-tools | 1 exact-source/generated-initramfs path exclusion; custom hooks and successor binding remain explicit |
| ALSA | 3 corrected qualified runtime rows, 1 absent topology-component exclusion |
| Intel miscellaneous firmware | 6 vendor-corrected package rows; hardware and exact successor binding pending |
| AMD microcode | 20 vendor-corrected package rows; 2 hardware advisories unresolved; CPU/BIOS/kernel limits remain individual |
| Core collection | 1 component-qualified mitigation; not a kernel-fixed claim |
| systemd | All 6 original open rows retained individually, plus 3 vendor-fixed collector rows; no inherited absent-collector exclusion |

All corrected component rows still require exact successor artifact binding.
Input/caller exclusions require unchanged supported paths and explicit review of
preserved custom configuration. Neither authentication nor ordinary valid-data
tests make arbitrary databases, profiles, XML callers or network options safe.
Firmware package/initramfs compatibility does not establish physical hardware
execution or effective mitigation on an unknown CPU/BIOS.

The **404** kernel baseline rows retain a separate, unadopted Debian-signed 7.3.9
alternative column: 324 vendor-fixed source records and 80 vendor-open/undetermined
records, of which 19 have scoped exclusions and one has maintained corrective
source evidence. **60** remain unresolved for that alternative; not all are proven
reachable. The 6.12.122 frozen image is unchanged. Authenticated refresh still finds
no newer signed stable 6.12 replacement. The testing route needs a support decision,
NTFS3/SMC compatibility resolution and preservation of the existing module-trust
configuration. It must not impose mandatory Secure Boot enablement or treat
unsigned ZFS compilation as trusted-module qualification.

Other baseline supplements remain visible rather than being discarded. The
unprojected-by-source counts identify remaining reconciliation work, not an
exploitable-vulnerability total. The five remaining BusyBox holds are not promoted
by its 27 completed component corrections. Open-iSCSI corrections are not promoted
here before their final component receipts. GRUB, FFmpeg uncertainty,
and protected external-review/owner decisions remain separate and unaccepted.
No finding, alert or historical artifact was removed or relabeled as approved.
