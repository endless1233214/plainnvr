# Vendor EFI installation and recovery correction

Fresh initialization and live-media boot repair now share `vendor_efi.py`.
Before fresh-install disk changes or writable repair mounts, it requires the
packaged Debian signed shim, GRUB and MokManager images. This is necessary
because Debian's `grub-install --uefi-secure-boot` can otherwise fall back to an
unsigned GRUB image when the signed input is missing. The installer package list
now explicitly includes `grub-efi-amd64-signed` and `shim-signed`.

The EFI invocations replace `--force` with `--uefi-secure-boot`; SHA-256 equality
checks bind each installed fallback/primary image to the preflight vendor input.
Package authentication remains a separate build requirement. No claim that a
hash alone verifies a vendor signature is made. The BIOS path, existing primary
NVRAM-registration condition and root-filesystem upgrade behavior are unchanged.
Firmware trust policy and Secure Boot enablement are not modified.

The initial combined 34 update/recovery tests passed; the subsequent expanded
recovery suite passed all 16 cases, alongside the unchanged 19 update cases.
All disk, firmware and installer commands were mocked. Tests cover missing vendor inputs before changes, all three required
images, fallback/primary copies, no forced unsigned path, wrong copied bytes,
preserved A/B menu and cleanup after verification, command or timeout failure.
Repair failures after EFI work begins explicitly instruct the operator not to
reboot and to preserve a log dump, unmount the ESP and skip later root writes.
`vendor-efi-tests.txt` records the initial combined run;
`recovery-failure-state-tests.txt` records the expanded recovery suite. Its mocked
GTK dialog also confirms that a successful repair followed by a failed repair
cannot leave Reboot enabled.

This is a source correction, not completed installation qualification. Copying
boot files is not transactional across BIOS, ESP and NVRAM: a failure can leave
earlier writes. No automatic rollback is claimed. The successor still requires
actual disposable UEFI/BIOS installation and repair, A/B behavior and relevant
Secure Boot checks against its exact images. Existing GRUB/shim advisory holds
and the separate kernel/module signing questions remain open. No official key,
physical firmware or production system was accessed.
