# XZ correction and component qualification — 20 December 2026

The three XZ findings now have a built and component-qualified correction for the successor source. This does not alter or clear frozen revisions 23–26, qualify a replacement ISO/RAUC bundle, or constitute protected review approval. Individual rows remain in [xz-successor-dispositions.tsv](xz-successor-dispositions.tsv).

## Authenticated route and review

Current authenticated Debian trixie and trixie-security source indexes still select `5.8.1-1+deb13u2`; no trixie-backports tuple supplies the required correction. Authenticated forky `5.8.5-1` supplies corrected source, but its installer udeb requires `libc6-udeb >= 2.43`, exceeding the existing installer’s 2.41. The selected route keeps trixie packaging and ABI and backports production changes only.

The [source records](xz-component/authenticated-source-records.json), [current trixie authentication](xz-component/current-trixie-source-authentication.json), [source file hashes](xz-component/source-files.json), and [package comparison](xz-component/package-route.json) bind this assessment to signed Debian indexes. Public archive verification keys only were used. Source authenticity here follows the archive index hashes; this is not an assertion that the upstream detached signatures were independently checked.

The [12-commit composition](xz-component/upstream-production-review.json) applies without fuzz over Debian’s existing five-patch series and changes four production files. Every complete resulting file matches the corresponding file in authenticated Debian 5.8.5 source. This covers:

- [GHSA-vhhh-g38j-pr8q](https://github.com/tukaani-project/xz/security/advisories/GHSA-vhhh-g38j-pr8q): LZMA2 encoder, including upstream prerequisites.
- [GHSA-6237-3fq8-r2hg](https://github.com/tukaani-project/xz/security/advisories/GHSA-6237-3fq8-r2hg): x86 BCJ correction and maintained implementation.
- [GHSA-jvh7-x64f-69mg](https://github.com/tukaani-project/xz/security/advisories/GHSA-jvh7-x64f-69mg): threaded encoder state and worker lifetime.

The parent agent separately reviewed the production composition before authorizing the isolated build. This technical review is not a protected GitHub review or owner risk acceptance. Existing Debian packaging, licensing files and public symbol version script remain unchanged. All 128 defined public symbols/version labels match the prior runtime and corrected runtime/udeb. See [ABI and scope](xz-component/abi-and-scope.json).

## Exact selected packages

Version: `5.8.1-1+deb13u2+plainnvr1`, architecture `amd64`.

| Package | SHA-256 |
|---|---|
| liblzma5 | `d03cfa855990ecc2086a6fdf224982d79d22537ebc5228f029ec87b3ea6f021a` |
| xz-utils | `5b241a31cfd50a112f29d1f74f7ac559cf621f7eb832fd5d030f050a46f39b34` |
| liblzma5-udeb | `b475f7e2f3cf839df8209c98fb04c78e3056b887438504f2ab2ccab4e5f72f11` |

The runtime library SHA-256 is `01040f94d8f0fb2a07ccf21fa37e2de6211c99ffb9e57fa6ec75c5eb5beeb11c`; the udeb library is `9ee7e83eb915e308b53485acee7eeea6e552cc7c7a0b43de2701436086beb2f2`. The utility executable remains byte-identical to the frozen binary (`133d08171b67ba0216b26bfd523b91442a91a1a9a253ba016849b85b6f70d088`). Udeb dependency remains `libc6-udeb >= 2.41`.

The source-locked [build recipe](../../../appliance/debian/security-backports/build-xz.sh) builds the unchanged Debian normal/static/udeb variants using one CPU and unsigned `dpkg-buildpackage -B -us -uc`. An initial NTFS scratch attempt failed on apt permission handling before package compilation; its failure log remains private. The subsequent ext4 scratch build succeeded. Exact build logs, unsigned buildinfo/changes, builder package inventory and outputs remain under `D:/PlainNVR-024-release-completion-2026-12-19/xz-build` and `xz-packages`. No second-build byte reproducibility claim is made.

## Applicability and ordinary qualification

The frozen root has 20 direct native liblzma consumers, including actual encoding imports in xz, dpkg-deb, APT, Python, libtiff and host GRUB utilities; four additional dynamic-load candidates remain recorded. It is not defensible to exclude the whole root as decode-only. Both exact frozen installer profiles contain the same kmod/libkmod binaries with decoder imports. The corrected udeb is nevertheless required in both profiles and the offline pool. Host GRUB utility linkage does not clear embedded EFI GRUB advisories.

Passed in a separate network-disabled Debian container:

- Small valid buffer and stream round trips against both runtime and udeb libraries.
- Two completed threaded encode lifetimes using identical ordinary options.
- Old/new XZ bidirectional interoperability; small native executable BCJ; LZMA-alone.
- Real `dpkg-deb` creation/extraction of a tiny valid XZ package.

Passed in the disposable QEMU appliance after installing only the exact two runtime packages:

- Package identities, installed library hash and absence of unrelated package changes.
- Ordinary Python XZ, LZMA-alone, raw LZMA2, small BCJ and Python/CLI bidirectional interoperability.
- Runtime and extracted udeb C API checks; exact frozen installer kmod/libkmod linkage to the corrected udeb and `kmod --version`.
- Backend/kiosk restart and active services. Configuration, camera/settings/users, schema and all 525 prior completed recordings preserved; 531 completed recordings afterward, new segments observed, database integrity passed.
- Previously qualified Python, SQLite, ALSA and Chromium runtime hashes unchanged.

The first kmod invocation used a synthetic basename and was rejected by its multicall dispatcher. Invoking the same bytes as `kmod` passed; both receipts are retained. No module loading, boot test, firmware action, oversized inputs, allocation-failure injection or vulnerability reproduction was performed. These results establish component compatibility and preservation, not full installer boot or upgrade qualification.

## Build gates and remaining integration

All three exact package hashes are now pinned. `liblzma5-udeb` is mandatory in both text and GTK `initrd-status` checks. Thirteen focused package-gate tests passed, including both-profile valid/missing/old-version cases and existing metadata/hash/uniqueness failure cases. Actual corrected deb/udeb staging and offline verification also passed. [Gate receipt](xz-component/gate-receipt.json) records the exact tested source hashes; script hash (LF bytes) is `4e30f55b1f8b6cc536defec037cc1137c70589cbc89eb37105b6997f83543799`.

The successor must still bind these packages into its root, both installer initrds and offline pools and complete affected exact-artifact qualification. No new owner risk decision is requested for these corrected components. Existing unrelated security findings and signing/release controls remain in force.

Sanitized receipts and binary/source hashes are in [xz-component](xz-component/evidence-SHA256SUMS), manifest SHA-256 `8b2c2ddef82a3d68332c076ce900b98b136d384a24a3fc254044267f02c5e7fc`. Private before/after snapshots and secret-derived configuration/database fingerprints were not copied into public evidence.
