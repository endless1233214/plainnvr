# Production appliance read-only inventory — 2026-12-15

The owner unlocked the administrator terminal at `192.168.1.118:8787` for a read-only inspection. No package, mount, boot variable, file or service was changed. The terminal was closed after the inspection. This records observed state, not permission to upgrade.

| Item | Observed result |
| --- | --- |
| Installed OS | PlainNVR OS 0.2.3; RAUC compatible `plainnvr-os-amd64-ab-v1` |
| A/B state | Booted and activated `rootfs.0` (A), good; `rootfs.1` (B), good |
| Disk and mounts | One 465.8 GiB disk. `sda2` is a 977 MiB FAT ESP; `sda3` A and `sda4` B are 29.8 GiB ext4 roots; `sda5` is a 405.2 GiB ext4 persistent partition. `/persist` is `/dev/sda5`; `/var/lib/plainnvr` is a bind mount of `/dev/sda5[/nvr]`. The configured database and recording directories are `/var/lib/plainnvr/config` and `/var/lib/plainnvr/recordings`, inside that same persistent tree. |
| RAUC trust | `/etc/rauc/system.conf` uses `/usr/lib/plainnvr/update/release.pem` as keyring. SHA-256 `a8e279739cfae46ef7f51b33bb01a6cd37fd196d8657c6d1cddb1070d74ddea2`, exactly matching `appliance/update/release.pem` in this checkout. The A/B boot backend is `/usr/lib/plainnvr/update/boot.py`. This is a trust-anchor identity check, not a bundle-signature verification. |
| Installed packages | `grub-efi-amd64-bin` and `grub2-common` `2.12-9+deb13u2`; `python3.13` `3.13.5-2+deb13u5`; `rauc` `1.13-3+deb13u1`. `grub-efi-amd64-signed` and `shim-signed` are not installed. |
| UEFI boot | `BootCurrent 0000` selects `PlainNVR` at `\EFI\PlainNVR\grubx64.efi` directly. The ESP was not mounted for this inspection, so the installed EFI binary's bytes, hash and signature remain unknown. |
| Secure Boot | Reading `/sys/firmware/efi/efivars/SecureBoot-*` returned bytes `6 0 0 0 0`: four UEFI attribute bytes followed by SecureBoot value `0`. **Secure Boot is disabled on this appliance.** `mokutil` is not installed. |
| Incident log | A read-only `journalctl -u plainnvr.service` query for 13:00–13:15 local, filtered for media errors, showed only HTTP 200 requests for go2rtc player scripts. The dashboard Events view separately recorded RTSP timeouts, 404 input failures, empty FFmpeg outputs and recorder restarts. The journal query does not resolve the media interruption's origin. |

An inactive-slot RAUC bundle can preserve the installed RAUC trust anchor and persistent partition if its exact bytes pass signature, compatibility, hook and disposable VM checks. The current production boot path does **not** have an enabled trusted Secure Boot chain to preserve. The RAUC hook does not replace the installed EFI loader and cannot correct its GRUB vulnerability. Do not describe a RAUC update as establishing Secure Boot or fixing the installed loader. Installed-loader inspection and a separately qualified trusted boot remediation are required before claiming that property. Neither is authorized for production execution in this work.
