# Revision 26 disposable qualification

Use the [frozen identities](README.md) and [case references](attestation-inputs.json). This is local evidence. No protected host, archive ID, VM signature, official envelope or production qualification is claimed.

## Artifact checks

The repository import verifier passed locally against the saved source.tar, ISO, public test certificate and CI bundle. The ISO copy passed SHA-256 readback. A read-only ISO mount matched both staged installer initrds and the squashfs. The CI certificate verified the verity signature and extracted payload. Extracted root archive and four hook files matched the inputs. The squashfs and RAUC dpkg status files were identical at `c871abfd1792d21c418e4733e59ad909d3c85d26789a66f1ef4ca657f3052162`. No SSH host private key or MOK private key appeared in either member list. The source app and static trees matched the staged root. Common hashes from the two payloads follow.

| File | SHA-256 |
|---|---|
| ffmpeg | `2020bdf2fd500d9fa41dd8045f41baac9be80d58b7f713294f93d5a662c40625` |
| ffprobe | `e9b4558f13e216d17b79f471276d4d895e91b4967bcd917c4cca412366648690` |
| go2rtc | `6e3f723021a5d41f4ffb5e70fe7b91f624522ba69e26aefe690c47a9544f2b4b` |
| Tapo helper | `c489c9b83ef85ee1936dd923d0c5a5ce210d5147feb004c9bf9977e76dba6e41` |
| Factory public release certificate | `a8e279739cfae46ef7f51b33bb01a6cd37fd196d8657c6d1cddb1070d74ddea2` |

## Fresh installation

The graphical USB installer ran with restricted networking in QEMU/OVMF, using only the new 100 GiB virtio target. GParted returned to the wizard. After installer success the VM shut down and booted without the USB. The local setup page displayed the one-time pairing flow. Pairing, admin creation and default storage completed. Checked kernel 6.12.122+deb13-amd64, slot A, ksmbd blacklist and module absence, Cage, Chromium, Xwayland 24.1.15 and local dashboard CSP. Startup was slow under concurrent disk load. No startup latency target was tested.

* Key login and SFTP worked. Root login, passwords and keyboard interactive were disabled. Reused the [revision 25 installer network console](../2026-12-17-os-revision25/attestation-inputs.json) only after checking identical boot input hashes, GTK and text status files, network-console and OpenSSH udeb rows with hashes. No new console session on the installer is claimed.
* Synthetic ONVIF device, capabilities, profiles, stream URI, PTZ, preset list and GotoPreset passed. WebRTC received 20 H.264 and 20 Opus packets. H.264/AAC recording, decoding, midpoint range and explicit rawvideo seek passed.
* The SMB fixture used a network-isolated Samba container with a single guest forward. An initial copy failed on the private test source directory. Supplied the recording through standard input without relaxing directory access. The plainnvr service account wrote the recording via authenticated SMB3 using the appliance credential writer and mount options. After unmount and remount the recording matched byte for byte at SHA-256 `cc2b76377f1943bf2361b48314dd2378588704d921cdba97d2eb1bceb11cf073`. Removal passed. This exercises CIFS operations, not a full SMB provisioning or failover cycle.
* Fresh EFI PlainNVR and fallback files matched the prior unsigned pair. The additional Debian EFI loader at `ad60da9c23bdc77303f96c8dfbbb3423f0ba86049e4f9bad058fe7f7842a17be` also lacked a signature table. The installer shim inspection listed two signatures with a PE section gap warning. The installer GRUB listed one signature. Enumeration alone cannot establish firmware acceptance. SPL reported a DKMS signer and a missing signature or required key warning at load. Preserve this limitation separately from the RAUC chain.

## Upgrade from 0.2.3

A private overlay backed by the unchanged synthetic reference used slot A and kernel 6.12.107. An expired clip was restored from its verified fixture copy and retention extended to 365 days before baseline. Original recording SHA-256 `af5832ecc0c599a0044ccadb3b760aca0c3fc65310001b805c5b2621d9e7758c`. Factory trust rejected the CI certificate. Only the disposable update VM used test trust. The first login timed out before submission. Verified idle state and resumed at login with a longer client timeout.

* Reset after staging and before normal reboot led to healthy slot B. The installed package query matched the root inventory byte for byte. Dashboard CSP, Chromium and Samba versions were confirmed. The same menu hash during trial and rollback covered ksmbd blacklisting on both entries. The rollback A and deliberately unhealthy B boot command lines also enforced the blacklist. Of 618 ESP files outside slot payloads, only grub.cfg and grubenv differed during trial.
* Interrupted the synthetic publisher for 12 seconds. Retrieved HLS media before interruption, after reconnect and after a forced managed relay restart (4,324, 4,324 and 10,340 bytes). Finalized recording count rose from one to two. This demonstrates watchdog recovery. The underlying intermittent crash and physical Apple client behavior remain unverified.
* Manual rollback returned to healthy 0.2.3 slot A. Camera configuration, SQLite integrity and the original recording digest passed on B and after rollback.

* A disposable systemd condition kept the app inactive only on the staged B slot. The health check automatically returned to healthy A. A separate QMP reset followed confirmation of the active RAUC D-Bus installing state with A running and B targeted. Recovery returned to 0.2.3 A. The harness allowed additional time for checksum validation before checking the install state. No specific offset within the write is claimed.
* Camera settings, SQLite integrity and the original recording hash passed after both recoveries. The final menu retained both ksmbd blacklist entries. Of the 618 measured files, only grub.cfg differed from baseline at recovery. This comparison excludes kernel and initrd slot contents.

## Security gates

All seven GitHub code scanning analyses returned zero results at the build source. Alerts 24–29 show fixed on the PR head. On main, 12–21 and 23 remained open. Keep [the 139-entry baseline](../2026-12-17-os-revision25/required-review.tsv) separate from the expanded Debian join. Retain its scoped media and TLS limitations, follow-up review for the hardened storage paths and the independent FFmpeg attribution decision. Neither a clean PR scan nor a Debian package update closes unrelated risks.
