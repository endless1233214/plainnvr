# Actual Debian vendor EFI fallback installation

**PASS for file installation and exact vendor-byte identity; not firmware boot
qualification.** The unmodified `vendor_efi.py` helper successfully ran Debian's
actual `grub-install 2.12-9+deb13u4` against a newly created 64 MiB FAT32 image.
No incompatible copy behavior was found in this supported fallback path.

## Isolation and provenance

The frozen revision 26 installer chroot remained on its existing
`ro,relatime,norecovery` mount. A new private mount namespace used that chroot as
the read-only lower layer, with a separate writable scratch overlay. Only the
three authenticated signed-vendor packages were extracted into that overlay;
no package maintainer scripts were run. A fresh tmpfs `/dev` exposed the
explicitly allocated fixture loop device and basic character devices, not
existing disks. `/proc` and `/sys` were mounted read-only. The browser VM was not
used or changed.

Eight cached package hashes and sizes were verified against their frozen Debian
InRelease → Packages authentication chain, including GRUB tools, dosfstools,
signed GRUB, signed shim and signed helpers. The actual frozen `grub-install`
and `mkfs.fat` executable bytes also match their authenticated package members.
[Input authentication](vendor-efi-runtime/authenticated-inputs.json) and
[tool binding/cleanup](vendor-efi-runtime/tool-binding-cleanup.json) preserve the
verification results. Authentication of these inputs does not clear their
outstanding advisories or establish freshness of a future successor lock.

The signed inputs were:

- `grub-efi-amd64-signed 1+2.12+9+deb13u4`
- `shim-signed 1.51~1+deb13u1+16.1-2~deb13u1`
- `shim-helpers-amd64-signed 1+16.1+2~deb13u1`

## Actual execution

The helper SHA-256 was
`002da0e21218ddc192d4c95ae13d72dd65219607ae460a621ea3b8e33b1f55bb`.
Its one EFI command was:

```text
grub-install --target=x86_64-efi --efi-directory=/efi --boot-directory=/efi
  --uefi-secure-boot --removable --no-nvram
```

It exited 0 and reported successful installation. Neither `--force`, primary
firmware registration, signing, key enrollment nor trust-policy changes were
used. The helper's real post-install checks passed for all three files:

| Installed fallback file | SHA-256, equal to authenticated vendor input |
| --- | --- |
| `EFI/BOOT/BOOTX64.EFI` | `e103c5d02657879f141b086ed703584d28bb9e2721b423333be085ee1b4d397b` |
| `EFI/BOOT/grubx64.efi` | `970bccf30d50a10b6f8559474a8de0f61218431c0f969a22231f8c8542573565` |
| `EFI/BOOT/mmx64.efi` | `30ea13138310f0819c1d875fcf3a6cdce8a1607cfd7578053a2df894a41630ae` |

The helper also observed Debian's generated `EFI/BOOT/grub.cfg`; its identity is
recorded separately. [Command result](vendor-efi-runtime/actual-commands.json)
and [installed-file identities](vendor-efi-runtime/actual-result.json) are
preserved. All fixture mounts were unmounted successfully, its loop device was
detached, and the frozen lower mount remained read-only afterward.

The final disposable FAT image is retained outside Git:
`D:/PlainNVR-024-release-completion-2026-12-19/vendor-efi-runtime/fallback-1797763500379889563.img`.
SHA-256: `fed4c0da20ca55062d4b151cf357c4535424c6e29d969ff61a0932890510d592`.
The same intake directory contains the full runtime record. The reproducer and
authentication scripts are adjacent in its parent directory.

## Remaining qualification

This removes the mock-only limitation for the fallback file-copy operation.
It does not qualify primary NVRAM registration, firmware certificate acceptance,
Secure Boot bootability, GRUB/shim vulnerability dispositions, BIOS coexistence,
the full installer or repair UI, A/B menu routing, mirrored ESPs or rollback.
Those checks remain for disposable VM qualification of the exact successor.
No existing appliance, physical camera, release artifact or official key was
modified, and no risk acceptance or protected approval is recorded.
