# L2CAP component compilation result

The five reviewed backport patches passed an isolated **unsigned** component
build using the exact Debian 6.12.122 headers, existing configuration and GCC 14.
All four source postimage hashes were checked first. Existing Kbuild compiled
Bluetooth core/socket, 6LoWPAN and the enabled RFCOMM/BNEP/HIDP submodules with
one job. Composite linking, modpost, final module linking and BTF generation
completed without warnings, errors, skipped BTF or unresolved-symbol suppression.

| Component | SHA-256 |
| --- | --- |
| bluetooth.ko | `f15cb335ef0dbf7ee6f65e26a9feb465981cd26c354c366d255ca962fd37a0e5` |
| bluetooth_6lowpan.ko | `4eb44dc0ad54c10c84f26aa1acaedcb5dd0c4d2de2b906b827e604cd13161831` |

Both modules have x86-64 relocatable ELF identity and vermagic
`6.12.122+deb13-amd64 SMP preempt mod_unload modversions`.
The new `l2cap_chan_close_unlocked` export exists in the core module and generated
Module.symvers; the 6LoWPAN module references that export. All five generated
modules contain BTF and have no appended module-signature trailer.

The build used a private mount/network namespace and disposable overlay on
`/mnt/plainnvr-chromium159-build/plainnvr-l2cap-component-20261220`.
The frozen chroot was the read-only lower layer. Only the overlay common header
and scratch source copies received the reviewed changes. Header configuration
and baseline Module.symvers hashes remained unchanged. Post-build checks also
confirmed the frozen socket source and original common header retain their
preimage hashes. The private overlay was unmounted after completion.

No signing, installation, module loading, key access, configuration weakening,
full kernel build or production operation occurred. These modules are compile
fixtures, not release artifacts. This result does not establish boot/runtime
behavior, a supported Debian package, reproducibility or security clearance;
the affected L2CAP finding rows remain open pending actual candidate qualification.

Exact input/output/log identities are in `kernel-l2cap-component-compile.json`.
Complete compile and inspection logs and the executed script are retained in
`D:/PlainNVR-024-release-completion-2026-12-19/kernel-l2cap-review/`.
Compile log SHA-256:
`c48b2919e5b5517e1d069b994d56e3167588595cbac7e673d7c425a4d976ad29`.
