# Sudo log-server default runtime result

A new disposable overlay booted the frozen revision 26 clean-install disk with its
backing image mounted read-only, noload. QEMU used one vCPU, 3 GiB RAM and restricted
user networking with loopback SSH forwarding only. No production system was read
or changed. Script: local intake `runtime-role-check.sh`; static evidence remains
in `sudo-role.json` and `inspect-sudo-role.py`.

The guest reported kernel `6.12.122+deb13-amd64`, sudo `1.9.16p2-3+deb13u5` and:

* sudo_logsrvd SHA-256 `9c5fdf09d0eff734d4f316bffe0966e1fae4b3080a033bd1671ddfc8f41be6d9`.
* Configuration SHA-256 `4826edf5a95781d40cdaccb5ef88340896a6911cd121cced4003abec7fabb09c`.
* sudoers SHA-256 `76d0f5775326cea72600a8d590342ca1173403e5bee040fbfc9bded896492c98`.
* Zero sudo_logsrvd processes; zero listeners on ports 30343/30344.
* sudo.service masked; no packaged log-server startup references; ROLE_CHECK_PASS.

These hashes match the static root inspection. CVE-2026-149763 and CVE-2026-150135
are not reachable through the measured default log-server role, which is inactive.
This is a configuration exclusion, not a repaired binary. Retained/custom upgrade
configuration and any enabled log-server role remain outside the exclusion.
Reopen when services, startup configuration or remote sudo logging change.

The initial host cleanup raced QEMU termination and reported a busy mount after
all guest assertions passed. After confirming the QEMU process had exited, the
read-only mount was successfully released. The disposable overlay is preserved.
No scan finding was dismissed and no protected approval or owner acceptance is
inferred from this runtime check. Bind this evidence only where the successor's
relevant runtime bytes and startup configuration remain identical.
