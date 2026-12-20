# Security reconciliation supplement

This supplements the frozen revision 26 [individual ledger](../2026-12-17-os-revision26/advisories.tsv). It does not replace protected decisions or assert that all findings are complete. The fresh Debian tracker JSON hashes to `88f16f910de36f8434613e64882a1446d881c80ea86ecc1e69ddb7b13fffa543`. Comparison of trixie records for the candidate's existing source-package set found 32 changed records. Some are metadata changes, not new vulnerabilities. The separate delta table retains every changed advisory.

## Candidate-bound exclusions established in this pass

The frozen root archive was streamed read-only and compared with the installer staging root. `vim.tiny`, sudo, SQLite and nsswitch bytes matched exactly. The image was mounted with `ro,noload`; no guest service was started. [File hashes](root-file-hashes.json) and [Vim features](vim-features.txt) are included.

* Vim CVE-2026-155333 requires the README filetype script and expression evaluation. `filetype.vim` is absent, and this binary reports `-eval`.
* Vim CVE-2026-155334 requires terminal/libvterm support. This binary reports `-terminal`.
* Vim CVE-2026-155335 and CVE-2026-155336 require spell-file processing. This binary reports `-spell` and no spell runtime is shipped.
* Vim CVE-2026-155337 requires the netrw GUI path. This is Tiny without GUI, and netrw is absent.
* Sudo CVE-2026-155918 requires SSSD sudo rules/defaults. No SSSD or libsss_sudo file exists in the root archive and nsswitch has no SSSD entry. Exclude this path for the measured supported configuration, not for arbitrary administrator-added services.

These are non-applicability findings, not package repairs or accepted risks. Reopen on added runtime scripts, plugins, alternate Vim binaries, SSSD integration, changed packages or changed configuration. The additional baseline dispositions below identify the specific older rows also reviewed; other rows remain open.


The [baseline supplement](baseline-disposition-supplement.tsv) additionally excludes five older Vim paths using the same measured binary and absent runtime files. CVE-2017-1000382 (swap-file permissions) remains open. Sudo CVE-2026-82474 has a configuration exclusion because the measured sudoers contains no intercept option/tag; its file hashes are recorded. The remote sudo log-server findings remain open for role verification; the utility is present, so binary absence must not be claimed. The sudoedit canonicalization entry also remains open.

Eight kernel rows now have [compiled-feature exclusions](kernel-exclusions.json). The candidate config hash matches the previously verified `6.12.122+deb13-amd64` config. The controlling Kbuild gates are disabled for VKMS, FBNIC, I3C, AMD pstate unit tests, BCMGENET and SPI PCI1XXXX, and the corresponding loadable modules are absent from the packaged root list. Each advisory retains its source rule, config and CNA evidence hashes. These are compile-time exclusions for this exact kernel, not claims based on absent VM hardware or blanket exclusions for those source packages. Reopen on kernel/config/module changes. Source and package provenance reuse the frozen revision 26 evidence.

## Open technical blockers and review

* Chromium now has 18 open trixie entries. Authenticated `.159` source declares their corrections; the candidate still ships `.149`. [Separate build and qualification](BROWSER.md) is required.
* Shim CVE-2026-154626, CVE-2026-155269 and CVE-2026-155352 are newly tracked. Keep them open for exact loader/package mapping and supported corrections. The root payload lacks shim packages, while fresh installation includes shim-unsigned `16.1-2~deb13u1`. Existing ESP/firmware selection must be assessed separately. They are not covered by a GRUB decision.
* SQLite CVE-2026-154739, CVE-2026-154740, CVE-2026-154741 and CVE-2026-154742 concern FTS5. The NVR uses its own fixed SQL and local database; this alone is not an OS-wide exclusion. Preserve the prior supported-input analysis and complete the consumer, extension, backup/schema and browser-bundled-copy boundaries. No arbitrary SQL or untrusted database import may be assumed safe. CVE-2026-152923 remains a separate existing row.
* Sudo's tracker entry for sudoedit filename canonicalization, currently `TEMP-0000000-E665C4`, remains open pending the actual rules/callers and supported correction review. The temporary identifier is a tracker key, not a CVE. The SSSD exclusion does not cover it.
* Linux CVE-2026-146060 changed to Debian `resolved` with `fixed_version=0`, indicating vendor non-applicability rather than a new shipped correction. Preserve its row and reconcile the exact kernel source before final closure. Other kernel, firmware, shared-library and installer holds remain under individual review.
* The prior expanded ledger still contains substantive unresolved technical reviews. Its screening categories and counts must not be advertised as a final cleared security record. The original 139 required baseline entries remain preserved.

## Decisions kept separate

OS FFmpeg CVE-2025-25468 attribution remains unresolved. The CNA/linked Debian entry cites ticket 11415 and commit `d5873be583ada9e1fb887e2fe8dcfd4b12e0efcd`; the documented IAMF correction addresses ticket 11416. Debian's distribution-package non-applicability is not proof for the independently compiled OS binaries. The preserved revision 26 ffmpeg SHA-256 is `2020bdf2fd500d9fa41dd8045f41baac9be80d58b7f713294f93d5a662c40625`; ffprobe is `e9b4558f13e216d17b79f471276d4d895e91b4967bcd917c4cca412366648690`. Retain configured-camera/trusted-recording input limits, constrained media build, worker-memory/failure monitoring and reopening conditions. Docker authorization does not apply to OS. No uncertainty decision has been made here.

The frozen [GRUB draft](../2026-12-17-os-revision26/GRUB-OWNER-DECISION-DRAFT.md) remains at SHA-256 `0d8748d84af5b00a8337ad89f2ed6702f49ad065a3dbe35721babdb4bf13e278`, with ten proposed individual conditional decisions and eight proposed exclusions. It is not an approval and cannot be transferred to an unbuilt successor. Exact successor binding and legitimate independent review remain required, with owner decisions only afterward. Unsigned fresh-install EFI and SPL signing warnings remain distinct. Neither a root-only upgrade nor a successful watchdog recovery resolves those findings or the intermittent relay crash.

Current evidence: [Chromium tracker](https://security-tracker.debian.org/tracker/source-package/chromium), [Vim README advisory](https://security-tracker.debian.org/tracker/CVE-2026-155333), [sudoedit tracker entry](https://security-tracker.debian.org/tracker/TEMP-0000000-E665C4), [FFmpeg attribution](https://security-tracker.debian.org/tracker/CVE-2025-25468). No alert was dismissed, security gate changed, independent approval fabricated or owner acceptance recorded.
