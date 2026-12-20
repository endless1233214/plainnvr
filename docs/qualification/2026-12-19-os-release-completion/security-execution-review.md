# Scoped execution review supplement

This technical review supplements the frozen revision 26 ledger. It does not alter
prior evidence or constitute protected GitHub approval, owner risk acceptance or
release clearance. Each individual disposition and scope is retained in the
adjacent TSV. The source-package versions are not described as fixed.

## Subsequent exact initramfs and firmware work

[CVE-2008-4996](https://security-tracker.debian.org/tracker/CVE-2008-4996)
describes the historical `/tmp/initramfs.debug` path. The exact rootfs archive's
`usr/share/initramfs-tools/init` has SHA-256
`0a9bb34973c78987922b57f010e99c36ddf102e8a5a2fd198385566539f5d6d5`.
Its debug target is `/run/initramfs/initramfs.debug`; the script first mounts a
fresh tmpfs on `/run`, creates `/run/initramfs` with mode0700, then opens the log,
before executing init-top hooks or mounting the real root. The actual archived
`boot/initrd.img-6.12.122+deb13-amd64` hashes to
`433fa4d5c879b60fc3d496cdb4723cce5e5ab8b1f20ecca52a9ff4b8b129a7e9`;
its extracted `/init` matches that package script exactly. This supports the
individual original-path exclusion without relying solely on the vendor's
disputed classification. `initramfs-applicability.json` binds both archive members.
Custom/retained initramfs, changed hooks or debug behavior remain outside this
exclusion. No boot shell, malformed file or fault test was executed.

The six firmware-nonfree rows now have a maintained correction route, with exact
package provenance, preserved normal loader paths and documented interface checks.
See `FIRMWARE-PACKAGE-REVIEW.md` and `firmware-package-review.json`. Subsequent parent
review/isolated VM integration is successor preparation only: frozen revision26
firmware is not relabeled fixed, and no physical NPU execution is claimed.

## Evidence reused and checked

* `D:/PlainNVR-r26/final/sources.tsv`, SHA-256
  `590f0ce7a226972c714a54c2d026282046014574c5cfca5428cae8608b7d35a6`:
  exact five-scope binary/source join. Dracut occurs only as dracut-install 106-6
  in root, installed and offline. No dracut join in GTK/text.
* `D:/PlainNVR-024-release-completion-2026-12-19/root-file-list.txt`, SHA-256
  `f6e4629ff88622d44366d289162b53412baf70b9dab99e6012d29d2247d6b84e`:
  preserved exact root archive inventory. Dracut executable paths contain only
  `/usr/lib/dracut/dracut-install`. Initramfs-tools/live-boot files are present;
  dracut runtime modules are absent. GNU ACL/attribute utilities are absent, while
  libacl and libattr are present. Installed mapping reuses clean-installed.tsv and
  prior exact-root qualification, not an inspection of production.
* The existing components.tsv identifies offline ACL and attr udebs. Their utility
  paths remain open; root exclusions must not be transferred to installer scopes.

Debian's [dracut-install contents](https://packages.debian.org/trixie/amd64/dracut-install/filelist)
confirms the helper binary/documentation split from
[dracut-core runtime scripts](https://packages.debian.org/trixie/amd64/dracut-core/filelist).
The individually verified advisories concern error-hook scripts
([CVE-2026-15816](https://security-tracker.debian.org/tracker/CVE-2026-15816)),
NetworkManager initrd handling
([CVE-2026-16445](https://security-tracker.debian.org/tracker/CVE-2026-16445)), and
legacy DHCP scripts
([CVE-2026-6893](https://security-tracker.debian.org/tracker/CVE-2026-6893)).
These affected runtime components are absent in the measured package scopes.
Reopen if a supported upgrade preserves an alternate dracut-generated initramfs,
or if packages/modules/boot generation change. This does not clear unrelated
DHCP clients, initramfs-tools or firmware vulnerabilities.

[CVE-2026-54370](https://security-tracker.debian.org/tracker/CVE-2026-54370)
concerns GNU ACL utility traversal; [CVE-2026-54371](https://security-tracker.debian.org/tracker/CVE-2026-54371)
concerns GNU attribute utility traversal. Their absent root utilities support
scoped exclusions. BusyBox's separate implementation is not a source match.
Installer utilities need their own input/caller assessment.

[CVE-2026-54369](https://security-tracker.debian.org/tracker/CVE-2026-54369)
affects libacl pathname APIs and remains open. Debian describes ACL/attr corrections
as ABI/traversal rewrites unsuitable for individual patch backporting; do not
promise a narrow patch without compatibility review. Library consumer review must
cover privileged callers and attacker-controlled path components. Administrator
trust alone does not exclude service-account-controlled storage paths.

## Additional narrowed open reviews

[CVE-2026-42250](https://security-tracker.debian.org/tracker/CVE-2026-42250)
concerns bzip2recover, which is present at `usr/bin/bzip2recover` in the measured
root. Ordinary bzip2 decompression does not establish reachability of that utility.
Debian lists fixed source version 1.0.8-7 and the upstream correction
`35d122a3df8b0cc4082a4d89fdc6ee99f375fe67`. Authenticating and qualifying that
correction remains work; the utility is not absent or fixed in this candidate.

The three XZ temporary tracker keys are retained for joining the baseline ledger;
the upstream advisory IDs should be used in external communication:

* [GHSA-vhhh-g38j-pr8q](https://github.com/tukaani-project/xz/security/advisories/GHSA-vhhh-g38j-pr8q)
  is LZMA2 encoder corruption, not a general decoder finding.
* [GHSA-6237-3fq8-r2hg](https://github.com/tukaani-project/xz/security/advisories/GHSA-6237-3fq8-r2hg)
  requires an individual x86 BCJ filter input buffer exceeding 4 GiB. A large
  input file processed in bounded chunks does not meet that condition.
* [GHSA-jvh7-x64f-69mg](https://github.com/tukaani-project/xz/security/advisories/GHSA-jvh7-x64f-69mg)
  concerns threaded encoder reinitialization, including changed block size and
  reinitialization before stream completion. A fresh decoder is a different path.

Upstream marks these corrected in 5.8.5; the candidate is 5.8.1-1+deb13u2.
These are narrowed review obligations, not blanket exclusions. Enumerate all
liblzma consumers and build-time compression as well as runtime decoding before
closing the rows. Existing authenticated media does not by itself exclude encoder
data corruption. No payload experiments or additional package builds were run.

## Additional BusyBox installer-only exclusions

Prior ledger review confirmed all six appended rows were still `hold for evidence`.
Previously excluded ftpd/tftpd rows were not repeated. Exact applet-list evidence:

* Root list `D:/PlainNVR-r26/features/applets`, SHA-256
  `6456a88e905c77be489be7683ef7e3b12c5a44b58cff20cf60337ac9169f8dbd`.
* Installer list `D:/PlainNVR-r26/features/installer-applets`, SHA-256
  `2962b3a1a0085824d8f98321a8ee286a78182a31ff38a13790dc15306112e369`.
* Frozen DEBIAN.md binds both GTK/text installer BusyBox binaries to
  `72d6b65258228562913742cf6b37c20995549d92b39dafc3dcedecacadd52e00`;
  root binary is `b8744863758c9e192ecc6aa758699b3ee865bf1df3727f7f6eff12021ea51ca3`.

The installer lacks netstat, wget, dpkg, ftpget and ftpput. The following fresh
individual advisory reads map defects to those applets:

* [CVE-2024-58251](https://security-tracker.debian.org/tracker/CVE-2024-58251): netstat terminal output.
* [CVE-2025-60876](https://security-tracker.debian.org/tracker/CVE-2025-60876): wget request-target parsing.
* [CVE-2026-76014](https://security-tracker.debian.org/tracker/CVE-2026-76014): wget timeout argument handling.
* [CVE-2026-88835](https://security-tracker.debian.org/tracker/CVE-2026-88835): dpkg package-field parser.
* [CVE-2026-88842](https://security-tracker.debian.org/tracker/CVE-2026-88842): dpkg status writer.
* [CVE-2026-124747](https://security-tracker.debian.org/tracker/CVE-2026-124747): FTP resume arithmetic. Current advisory names wget; the earlier screening table named ftpget. Both applets are absent in the installer, but retain that distinction for runtime review.

These six exclusions are limited to the identical GTK/text binaries. The offline
pool includes the normal runtime package, so it does not inherit installer applet
exclusions. Runtime rows remain open. BusyBox ar/tar/shared archive helpers are
present in the installer; dpkg-deb absence alone was deliberately not used to
exclude CVE-2026-90954, which describes shared ar extraction behavior. DHCP clients,
mount, ash and awk are also present and do not qualify for absent-applet exclusion.

## Kernel source reconciliation: three corrections and one affected hold

Read-only inspection used the existing authenticated Debian linux-source-6.12
6.12.122-1 tree on the frozen revision 26 image. The established kernel/source
package authentication, image and config binding in frozen DEBIAN.md is reused.
No kernel was rebuilt, booted or changed. Existing eight compiled-feature
exclusions were not repeated. Measured file hashes:

| Source file | SHA-256 |
| --- | --- |
| drivers/dma/lpc18xx-dmamux.c | `5b93846cda1b300cd027158e6420fb9dcf45de4aa7ba3a2a4d6f2aedecfbd485` |
| io_uring/kbuf.c | `fa78a6d56a3a7d3ebe1e3fee58c0f18f294b3dc30e2b9cfbdd916e210461a83b` |
| drivers/gpu/drm/amd/pm/amdgpu_dpm.c | `99afb85e2c5093a52715c02910549ed54327f713c75d78512cbf992eb7d32e41` |
| net/bluetooth/l2cap_sock.c | `b6a4cd02ade74fb2627bce4d06096c17db9c278ebbfe7a326d35be389abb6770` |

* **CVE-2025-71188:** CNA identifies 6.12.67 onward in 6.12 as unaffected. Actual
  source confirms reference release on successful allocation and all failure
  exits, matching [upstream correction d4d6305](https://github.com/torvalds/linux/commit/d4d63059dee7e7cae0c4d9a532ed558bc90efb55).
  This resolves the earlier source/scan discrepancy without relying on architecture.
* **CVE-2025-39822:** actual incremental-buffer commit path is present despite a
  generic CNA pre-6.15 unaffected range. It uses unsigned minimum arithmetic,
  matching [correction c64eff3](https://github.com/torvalds/linux/commit/c64eff368ac676e8540344d27a3de47e0ad90d21).
  Record correction present, not absent feature or simple version exclusion.
* **CVE-2026-98389:** both power-profile switch and pause functions skip work
  during GPU reset, matching both hunks of
  [correction 1f1d434](https://github.com/torvalds/linux/commit/1f1d43418d61c8511779e0f63a954a78b9433b43).
  CONFIG_DRM_AMDGPU=m; absent VM graphics hardware is irrelevant to this source check.
* **CVE-2026-139082 remains affected:** the measured receive function still invokes
  `__l2cap_ecred_conn_rsp_defer` without the connection-lock refactor shown in
  [correction 32d86e0](https://github.com/torvalds/linux/commit/32d86e048d8efedb7aa6cbbd3c36c3c435401c92).
  CONFIG_BT=m. The explicit CNA 6.12.20-to-6.13 affected range prevents using its
  generic pre-6.14 range as an exclusion. Local socket/deferred Bluetooth paths
  need correction or demonstrated supported-path exclusion. No exploit was run;
  neither absence of VM radio hardware nor absence of an ordinary user interface
  closes this finding. The upstream commit also notes a separate sibling-channel
  locking issue; do not treat this single correction as all Bluetooth clearance.

Preserved CNA JSON hashes (under `D:/PlainNVR-r26/refresh/cna/`):

| Advisory | SHA-256 |
| --- | --- |
| CVE-2025-71188 | `2302ed08b75e189963fefa88f03823bff99325e897decc08d7932196188df64a` |
| CVE-2025-39822 | `dd4efb500502eec1630117b40cbef954857681ad85028f0924e4ead4f6048b9f` |
| CVE-2026-98389 | `db14ae5551d8e6f09f026b38ca7fa30f548363691209e72c749b455ecc958603` |
| CVE-2026-139082 | `8ad0161f762c514cd53e37d518133d0344b2eca9495c87034e5b23a5510fd83e` |

Fresh Debian tracker rows still label the distribution source vulnerable for these
matches. The specific correction-presence evidence is retained alongside that
status; no scanner row is removed or alert dismissed. All other kernel findings
remain under their existing individual dispositions.

## L2CAP correction intake: second affected finding and proposed stable series

**CVE-2026-139085 also remains affected.** The exact measured `l2cap_sock.c`
shutdown function looks up the connection, drops the channel lock, and later
reacquires it before closing. It lacks the corrective `l2cap_chan_close_unlocked`
call. The CNA explicitly marks the 6.12 branch from 6.12.20 affected. Its generic
pre-6.14 range is therefore not a valid exclusion. Preserved CNA SHA-256 is
`c579527c0682613b753048293b1cbd6023584f304aa461aef9f190ba19b74dff`.

The two corrections need shared locking helpers absent from this source. A
[five-patch submission to stable 6.12.y](https://lore-kernel.gnuweeb.org/stable/20261217212640.484098-6-mkbund%40amazon.com/T/)
was posted by Mark Bundschuh on December 17. Its first four messages use
`20261217210721.595193-{2,3,4,5}-mkbund@amazon.com`; the receive-path correction
uses `20261217212640.484098-6-mkbund@amazon.com`. This is evidence of a proposed
maintained-branch backport, **not proof of stable acceptance, a Debian package,
or a release-qualified correction**.

The normal public HTML pages were fetched and their preformatted message text
decoded with the preserved `extract-series.py`. The earlier raw endpoint responses
were anti-bot HTML and are explicitly unusable as patch/email evidence. No access
challenge was bypassed. Each upstream commit was independently fetched from
`github.com/torvalds/linux/commit/<commit>.patch` and compared with the submission:

| Order | Upstream commit | Technical comparison |
| --- | --- | --- |
| 1 | `608e0b7a675b2affbbf38167cad0fa63d8e064f7` | Same connection reference/retry and lock ordering; omits newer Clang context annotations unavailable on 6.12. |
| 2 | `79ff49a72c06abdf76872dccc687e2a83c4f407f` | Same shutdown replacement with the unlocked-close helper; addresses CVE-2026-139085. |
| 3 | `a69dd52612ea6c763f76553e355ee03b981b4ed4` | Same 6LoWPAN helper conversion; older source lacks four lock/unlock pairs removed upstream, so those removals are absent. |
| 4 | `df5175dfcf4879f6bcdadee614ac089e5627b721` | Same peer/channel lifetime protection under devices_lock and reference hold/put. |
| 5 | `32d86e048d8efedb7aa6cbbd3c36c3c435401c92` | Same deferred-response lock ordering and error behavior; preserves existing 6.12 receive-credit locking and does not introduce newer TX-timestamp functionality. Addresses CVE-2026-139082. |

All five exact extracted patches passed `git apply --check` and sequential
application to **copies of only four source files** from the frozen read-only
tree. No fuzz, rejected hunk, manual source adaptation or kernel compilation was
needed. The log's executable-mode warnings arise from the Windows scratch mount;
content application succeeded. Frozen source, packages, configuration and artifacts
were untouched. Content hashes, original HTML, upstream patches, extraction
script, scratch postimages and complete apply log are retained at
`D:/PlainNVR-024-release-completion-2026-12-19/kernel-l2cap-review/`.
The adjacent `kernel-l2cap-intake.json` records exact inputs and output identities.

Same-component review: patches 3 and 4 relate to CVE-2026-139084 and
CVE-2026-139083, respectively. Debian currently labels trixie not affected because
the recorded introducing commit is newer; the proposed stable series nevertheless
hardens actual older close paths. This supplement does not silently override those
individual baseline dispositions or claim a new exploitability finding. Preserving
the complete reviewed series avoids dropping adjacent lifetime/locking changes.
The upstream receive correction also explicitly leaves a sibling-channel locking
question for separate work. It is not a blanket Bluetooth security clearance.

Next necessary work is independent review of the exact backport/provenance,
consolidated kernel packaging and disposable compilation/boot/functional regression,
including Bluetooth initialization, connect/shutdown, deferred receive and receive
credits with synthetic adapters where supported. Retain existing Bluetooth features;
do not disable them or use VM radio absence as an exclusion. Both current affected
rows remain open until the actual replacement kernel is qualified.

## Additional exact-source checks: no automatic clearance

Eight non-cryptographic corrections were downloaded by the exact commits named
in preserved Linux CNA references and reverse-checked read-only against the frozen
source. None reverse-applied completely. A failed reverse check alone proves
neither applicability nor absence of a correction; source-level follow-up produced
two concrete affected holds:

* **CVE-2026-98972:** `is_in_v2_mode()` still directly reads
  `cpuset_cgrp_subsys.root->flags`, and `cpuset_bind()` lacks the cached-mode
  assignment from upstream `e06b678e3b4e12fdaa0b51a7a5a54abc5dbd6469`.
  CONFIG_CPUSETS=y. Source SHA-256:
  `294c6c06b0955be7ffbad366461bb0528f2a6a15efd248432bd8437dbed2cefb`.
  The [Debian finding](https://security-tracker.debian.org/tracker/CVE-2026-98972)
  still lists exact 6.12.122-1 as vulnerable.
* **CVE-2026-99934:** `sd_remove()` ignores `scsi_autopm_get_device()` failure,
  then invokes `del_gendisk()`. The actual block layer still reports removal
  with surprise=false before marking the disk dead. The corrective failed-resume
  `blk_mark_disk_dead()` check from upstream
  `085bb18a0b91007f04ddca13af30277c78040157` is absent.
  CONFIG_BLK_DEV_SD=m and CONFIG_PM=y. `drivers/scsi/sd.c` SHA-256:
  `0960e5da297424320ecc2a4c50c8cffed5d828fba02cdf91fe7b8049e7e65c92`;
  `block/genhd.c` SHA-256:
  `086294324eea713de0b812460759464bdb2f878fc306229b7edda61fda33ce8d`.
  The [Debian finding](https://security-tracker.debian.org/tracker/CVE-2026-99934)
  also lists exact 6.12.122-1 vulnerable. No unplug or fault-inducing test was run.

The six other reverse-check failures (98983, 99215, 99380, 99381, 99664, 99873)
remain under their prior unresolved dispositions. In particular, 98983 has an
explicit affected 6.12 CNA range but the actual older namespace reference model
does not match the newer active-reference description; it needs deeper semantic
reconciliation, not automatic exclusion or an unreviewed modern patch. For 99873,
the older AMD disconnect path lacks the newer teardown helper, so complete lifecycle
review is required before claiming the described defect or selecting a backport.

All eight patches, source-file hashes and unedited reverse-check results are at
`D:/PlainNVR-024-release-completion-2026-12-19/kernel-source-check/`, with a
repository copy of the identity/results record in `kernel-source-check.json`.
No source mutation, workload test or new risk acceptance occurred.

Follow-up **CVE-2026-99664 affected hold:** actual `follow_pud_mask()` tests
`pud_leaf()` before acquiring the PUD lock and never repeats that test under the
lock. `follow_huge_pud()` tests presence but can proceed to the page mapping path
without proving the entry remains a leaf. This is the pre-correction behavior
addressed by upstream `79cb51d538abc459f74e046d27797d36b133ce0e`.
CONFIG_PGTABLE_HAS_HUGE_LEAVES, CONFIG_HAVE_ARCH_TRANSPARENT_HUGEPAGE_PUD and
CONFIG_ZONE_DEVICE are y; CONFIG_DEV_DAX=m. Exact `mm/gup.c` SHA-256 is
`1b0da1ed96a4249ff625ae15edd148403966d743e3c03e0f7bef9d98f8d4708e`.
The [Debian kernel team](https://kernel-team.pages.debian.net/kernel-sec/CVE-2026-99664.html)
also records the 6.12 correction as needed. No absence-of-hardware exclusion or
race reproduction was used. This refines the preceding unresolved status; it
does not close the row or imply that the newer patch applies unchanged to 6.12.

## Remaining five semantic reviews

* **CVE-2026-99215:** confirmed affected callback lifetime pattern. The exact
  core routes supplier work through `power_supply_external_power_changed`, but
  that helper only samples use_cnt before invoking the callback. Unregister
  cancels its own work and marks removing without the upstream semaphore that
  also waits for callbacks running on another supplier's work. CONFIG_POWER_SUPPLY=y.
  The existing helper-routing correction does not substitute for the missing
  lifetime correction. [Debian 6.12 status remains needed](https://kernel-team.pages.debian.net/kernel-sec/CVE-2026-99215.html).
* **CVE-2026-99380:** the exact NT transaction validator lacks the required
  WordCount check and constructs data/parameter pointers before checking bounds.
  The WordCount/layout aspect is not restricted to 32-bit arithmetic.
  CONFIG_CIFS=m and CONFIG_CIFS_ALLOW_INSECURE_LEGACY=y. This is conditional SMB1
  client exposure, requiring explicit legacy protocol selection, not default
  SMB3 exposure. A server-side ksmbd blacklist does not exclude the client code.
  [Debian 6.12 status remains needed](https://kernel-team.pages.debian.net/kernel-sec/CVE-2026-99380.html).
* **CVE-2026-99381:** both FIND paths already validate the returned data area,
  but neither validates minimum parameter structure size and parameter range
  against received bytes before reading fields. Existing data-range handling is
  therefore not the separate parameter correction. Same conditional SMB1 scope.
  `cifssmb.c` SHA-256 is
  `795420a38ef11db3db5da1f2bd783bd31464e5f72a59c43587385044ae914a30`.
  [Debian 6.12 status remains needed](https://kernel-team.pages.debian.net/kernel-sec/CVE-2026-99381.html).
* **CVE-2026-99873:** tracing the older lifecycle confirms the disconnected path
  calls device_fini_sw, which invokes kgd2kfd_device_exit and clears kfd.dev.
  That exit frees nodes and KFD state; process destruction retains accesses to
  its per-device KFD data. Node cleanup drains interrupt work, not all associated
  process lifetime. CONFIG_HSA_AMD=y. The older tree lacks the modern process
  teardown helper, so the published two-file correction requires prerequisite
  analysis instead of a blind hunk adaptation. This remains a correction hold,
  with no hardware-absence or VM-only exclusion.
* **CVE-2026-98983 remains unresolved, with concrete counter-evidence:** CNA and
  Debian label 6.12 affected, but the exact reference model differs from the
  described newer active-reference system. create_nsproxy starts one reference;
  put_nsproxy decrements that reference and calls free_nsproxy; the latter drops
  the ordinary component namespace references acquired during construction.
  copy_namespaces and switch_task_namespaces do not take separate active namespace
  references. Actual ns_common contains only stashed, ops, inum and count; it has
  no active-reference field. The described decrement of never-acquired active
  references therefore has no demonstrated matching operation in this tree.
  This is a candidate for independent source-based exclusion, **not a cleared row**;
  reconcile the explicit affected stable range before changing its disposition.

Additional exact-file SHA-256 bindings:

| File | SHA-256 |
| --- | --- |
| include/linux/ns_common.h | `364f4a33335b09fb1473c5b7e0a030327183f4b4a8b52b88c3980d94dcaded77` |
| drivers/gpu/drm/amd/amdgpu/amdgpu_amdkfd.c | `6f093c34f1bbfca2a22fb580ed4e588290133c47fd6e33a7ad38ca15edca3354` |
| drivers/gpu/drm/amd/amdkfd/kfd_process.c | `02d2b525f38875e2092857269e84b69a21fd8a64ab537e2ebbf175d3d2228784` |
| drivers/gpu/drm/amd/amdgpu/amdgpu_drv.c | `cd510733d99d793539fa44a17d1371df37ccc3cf61c500cf9c0417e562f01caa` |
| drivers/gpu/drm/amd/amdkfd/kfd_device_queue_manager.c | `955687460d316cb8162490f70df72b452b5131bae0f2ad524b0578c1baf6bff6` |

The remaining primary file hashes and exact upstream patch identities are in
`kernel-source-check.json`. These are read-only source/applicability findings;
no race, malformed-response, hardware or exploit reproduction was performed.

## Native XML component scope

Two individual libxml2 rows now have component exclusions for the frozen root and
installed inventories. CVE-2026-11979 concerns the `xmlcatalog` executable's shell
handler; neither that executable nor libxml2-utils is shipped. The present
`update-xmlcatalog` program is a distinct Perl script. The upstream build target
and [correction](https://github.com/GNOME/libxml2/commit/c2e233fc1b341685fc99621b2768b503f777a72e)
bind the affected code to the absent utility.

CVE-2026-74860 concerns the CPython SAX wrapper in `python/libxml.c`, as shown by
the [upstream correction](https://github.com/GNOME/libxml2/commit/f41e1865781f74d1cadfe2fbdfeefed946026f12).
Neither `libxml2.py` nor the `libxml2mod` extension is shipped. The native shared
library and present GI typelib do not constitute that Python wrapper. The native
library's remaining sixteen findings are not cleared by these two exclusions.

`libxml-component-scope-review.json` binds the exact root file list, package
manifest, helper, library and upstream source references. The library SHA-256 is
`8f2643af68a9eba917929046806dabd1848867068d0eee0f6799288a8e886963`.
No libxml2 source joins occur in the frozen offline, GTK or text inventories.
Reopen these exclusions if the corresponding utility/binding is added or if
artifact inventories change. No vulnerability reproduction was performed.

## Additional exact kernel conditions

Four historical reports have a condition absent from both exact 6.12.122 and
authenticated 7.3.9 sources: CVE-2019-12378 and 12381 have allocation-failure
checks before IPv6/IPv4 router-alert object use; CVE-2019-12382 checks EDID string
allocation before use; CVE-2014-9900 zeroes the entire Wake-on-LAN output structure
before the driver callback and user copy. Debian additionally identifies the
three 2019 reports as invalid/no security impact. The source observations, not
that label alone, support the individual exclusions.

Two further compiled-feature exclusions apply to the actual amd64 configs:
CVE-2023-23039's VCC object is controlled by CONFIG_VCC/SUN_LDOMS and is not enabled;
CVE-2019-12455's clock object is controlled by CONFIG_CLK_SUNXI_CLOCKS and is not
enabled. The controlling Kbuild/Kconfig files and config hashes are bound in
`kernel-additional-feature-review.json`. This is not an inference from missing
VM hardware, and no configuration was changed.

`kernel-open-source-condition-review.json` records both source versions' file and
function hashes for the four source-condition exclusions. Vendor-open records
remain visible, and new root/installer bytes still need their own binding. No
fault, race, allocation-failure or hardware test was used to reach these findings.

Five more individual source reviews are recorded. CVE-2019-16089 has a checked
NBD nesting-allocation result and exits before use on failure. CVE-2019-15213 has
the later maintained DW2102 lifetime correction, not merely the earlier patch
that Debian records as incomplete: all eleven probe-property arguments refer to
static declarations and the corrected descriptor count is present. Both exact
sources match these conditions; see `kernel-nbd-dw2102-source-review.json`.

CVE-2014-9892's timestamp outputs are initialized before their callback and user
copy. CVE-2019-16231 checks both FJES workqueue allocations and cleans up on
failure; CVE-2019-16233 checks QLA2xxx workqueue allocation before adapter
initialization. `kernel-three-source-guard-review.json` binds exact functions,
source files and the preserved Debian kernel-team records. These exclusions use
present source conditions, not the vendor's low-severity labels or absent hardware.

The authenticated 7.3.9 route still has 80 vendor-open/undetermined baseline IDs.
Nineteen now have narrower source/config exclusions and one a later maintained source
correction; 60 remain without a supported source-review disposition. The vendor
records and frozen candidate are unchanged.

`kernel-driver-allocation-review.json` adds the corresponding checked allocation
paths for CVE-2019-16229 (KFD), CVE-2019-16230 (Radeon) and CVE-2019-16232 (Libertas
SDIO). Both exact sources clean up and exit before initialization continues.

`kernel-prioritized-network-holds.json` records the enabled legacy iptables and
namespace controls relevant to CVE-2020-36694. The disposable VM's read-only
receipt confirms unprivileged user namespaces are enabled and the two units do
not restrict namespaces. The capability bounding set is not evidence that the
non-root services possess those effective capabilities. No race or namespace
experiment was performed. The old reverted patch is not a supported correction.
Bluetooth attribution and other individually named network/core-dump cases remain
open; suspicion of a duplicate or configuration issue is not clearance.
