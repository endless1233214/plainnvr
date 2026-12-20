# Open-iSCSI installer correction — 20 December 2026

The exact optional installer package is qualified for ordinary discovery and configuration and pinned for the successor. Frozen revisions are unchanged. This does not qualify iSCSI installation, session login or storage I/O.

`open-iscsi-udeb` version `2.1.11-1+deb13u2+plainnvr1` has SHA-256 `cb88089f814a733cbdfca9f8f8e17c5b6dc11679affa860ab7929be1c3331584`. Only this udeb is added to the security lock; the build's other packages are preserved but not selected for installation. No runtime iSCSI or iscsiuio package is added.

Authenticated Debian sources and two reviewed production corrections address CVE-2026-18724 and CVE-2026-44943. Independent technical review requested the maintained const-qualified pointer follow-up before compilation; it is included in final patch `2c77d0a7c03f64b4f1578dbdc8639524e12e56eafa7bf5b664633ebfe4ce5f9e`. Provider-verified upstream commits are distinguished from Debian archive signatures. No malformed-input or vulnerability-reproduction tests were performed.

The package preserves file names, modes, symlinks, configuration, installer helpers and all 61 exported library symbols. Its generated libcrypto dependency floor rises from 3.5.5 to 3.5.10; the existing authenticated `wifi-security.lock` and frozen offline pool already contain 3.5.10-1~deb13u1. Other dependencies are unchanged. The newer Debian testing package requires incompatible libc/libcrypto versions and was not substituted.

The exact udeb executables passed normal loopback SendTargets discovery, node persistence and configuration update/readback in private network and mount namespaces in the disposable QEMU appliance. No session login or block device was created. Installed package inventory and recorder PID remained unchanged. All 796 pre-existing completed recordings were preserved; 808 were present afterward, with 13 recent segments and intact configuration, database, schema, camera settings and users.

The container's missing transport, the VM's absent optional configuration mountpoints, and a foreground-daemon process-group cleanup interruption are preserved in the [component receipt](iscsi-component/vm-result.json). Cleanup and preservation were independently completed afterward. The reusable harness gives each daemon a separate session. A first package comparison expected identical dependency strings and was corrected to verify the already-satisfied libcrypto floor explicitly; no package rebuild was needed.

The actual udeb passed staging, metadata, SHA-256 and offline uniqueness checks. All 19 focused package-gate tests pass. The package must be present in the offline pool; it remains optional in text/GTK initrds, where any included copy must match the exact pin. The full successor pool and boot paths remain to be qualified.

[Ten individual dispositions](iscsi-disposition-supplement.tsv) retain eight narrow iscsiuio absent-component exclusions and two component-qualified corrections. Kernel iSCSI modules and the live-boot wrapper are separate components. Findings are not suppressed and no risk acceptance or protected approval is recorded. [Evidence hashes](iscsi-component/evidence-SHA256SUMS) bind sanitized results; private configuration fingerprints remain outside Git. The build was unsigned and performed once; reproducibility by a second independent build is not claimed.
