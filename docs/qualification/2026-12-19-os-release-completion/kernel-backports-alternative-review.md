# Authenticated Debian backports kernel alternatives

The December 20 08:14:04 UTC trixie-backports InRelease has good signatures from
the existing Debian archive keyring and remains valid through December 27.
The main/contrib binary and main source indexes match its SHA-256 entries.
This establishes a genuine Debian-signed-package route to investigate, so the
absence of a newer stable-security kernel is not proof that alternatives do not
exist. No active APT configuration, package pin, bootloader or candidate changed.

## 7.2.12: available but still missing required corrections

The authenticated index offers image, binary, modules, architecture/common headers
and 48 matching installer udebs at `7.2.12-1~bpo13+1`. The signed image source is
`linux-signed-amd64 7.2.12+1~bpo13+1`, built using linux at the same binary version.
The actual downloaded `linux-binary` package SHA-256 is
`0d916c7f1310a7cb0567f235785d1c4511d894eb95e9810a2bc1f67e7ec18c2f`.
`sbverify --list` reports a Debian Secure Boot Signer 2022 - linux certificate,
issued by Debian Secure Boot CA. This is signature metadata inspection, not an
actual boot or verification against the owner's firmware trust configuration.

The full orig archive and Debian source packaging were downloaded once and
verified against the authenticated Sources index. Orig archive SHA-256:
`f348e721511f17dc41343b147ab0252382a62d3c4633ff88007b025bd99ce71d`.
Only selected source files were extracted. No Debian series patch modifies the
reviewed runtime files; four Makefile changes are tracked separately.

| Advisory | Exact 7.2.12 source observation |
| --- | --- |
| CVE-2026-98972 | Upstream correction reverse-applies exactly: correction present in the inspected source. |
| CVE-2026-99215 | Upstream correction forward-applies exactly: required power-supply lifetime correction absent. |
| CVE-2026-99380 | Upstream correction forward-applies exactly; original NT transaction layout/range checks remain. |
| CVE-2026-99664 | Upstream correction forward-applies exactly: required GUP locked recheck absent. |
| CVE-2026-99934 | Upstream correction forward-applies exactly: required failed-resume correction absent. |
| CVE-2026-98983, 99381, 99873 | Neither direction applies to the selected subset; this is inconclusive and not an exclusion. |

The exact shipped ZFS 2.3.9 META declares Linux 4.18–7.2, so this route fits the
declared range without a ZFS version change. That does not overcome its confirmed
missing source corrections or qualify ZFS DKMS/module trust. It is not ready as
the consolidated successor kernel. Original source identities and command output
are retained under the local `kernel-source-check/trixie-backports/kernel-7.2.12/`
evidence directory.

## 7.3.4: newer signed package, still missing required corrections

The same authenticated Sources index binds `linux 7.3.4-1~bpo13+1`. Its verified
Debian packaging/changelog contains no patches to the inspected GUP or L2CAP
files. The backports changelog lists rebuilding for trixie, toolchain compatibility
and XFS v4 enablement. Exact upstream v7.3.4 files were inspected through the
maintained stable repository's HTTPS tag; their hashes and this narrower binding
are recorded. The full orig tar was not downloaded again merely to establish a
negative readiness result.

| Advisory | Maintained stable reference and source observation |
| --- | --- |
| CVE-2026-99664 | [Debian records the correction at 7.3.5](https://kernel-team.pages.debian.net/kernel-sec/CVE-2026-99664.html). The upstream corrective patch forward-applies exactly to v7.3.4 `mm/gup.c`. |
| CVE-2026-139082 | [Debian records the correction at 7.3.6](https://kernel-team.pages.debian.net/kernel-sec/CVE-2026-139082.html). Stable corrective patch 878dd63b forward-applies exactly to v7.3.4. |
| CVE-2026-139085 | [Debian records the correction at 7.3.6](https://kernel-team.pages.debian.net/kernel-sec/CVE-2026-139085.html). Stable corrective patch 6dbe2ac0 forward-applies exactly to v7.3.4. |

This route also cannot supply all required corrections now. It would additionally
require the separately available ZFS 2.4.5 update for declared kernel-version
support, with pool feature compatibility, trusted DKMS modules and rollback still
unqualified. No ZFS pool upgrade is proposed. Neither inspected backports kernel
is selected. A future updated signed package must be reconciled against every
applicable advisory; 7.3.6 is only the earliest version for these two L2CAP fixes,
not a blanket safe-version recommendation.

`kernel-backports-alternative-source-evidence.json` preserves source/index/patch
hashes, exact forward/reverse checks, signature listing and the limits above.
The authenticated backports indexes also establish that newer package availability
can be checked directly rather than assuming the stable-security suite is the
only vendor-signed path.

## Maintenance and upgrade conditions

Debian's [backports FAQ](https://backports.debian.org/FAQ/) states that security
updates are best effort by package maintainers, rather than security-team
support. Any chosen backports path needs an explicit maintained update procedure
and complete individual advisory reconciliation. Availability does not clear
findings.

The RAUC hook prepares the inactive root, builds its initramfs and copies its
kernel into the corresponding boot slot. This permits a separately qualified
kernel in principle, but ABI, modules, pool import, recordings, A/B rollback and
boot trust require actual disposable qualification. Preserve current ZFS pool
features and format; do not run `zpool upgrade`. A newer kernel/package layout
also requires reviewing package inventory controls. The existing ISO builder
requires matching live/text/graphical installer ABIs; udebs alone are not a
qualified installer. No installation, full build, signing or risk acceptance was
performed during this alternative assessment.
