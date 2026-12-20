# Collector ELF/debug-library scope

The newly enabled collector uses the unchanged Debian libdw/libelf 0.192-4.
Read-only QEMU hashes match the frozen libraries and the authenticated collector
package. Exact systemd 257.13 and elfutils 0.192 Debian sources were authenticated
against preserved signed trixie metadata and extracted without installation or
build. Source hashes, maintained production correction references, actual binary
hashes and seven individual rows are in `elfutils-collector-review.json` and
`elfutils-collector-dispositions.tsv`.

Five findings belong to the `eu-readelf` or `eu-strip` executable targets. Those
tools are absent from both the frozen and current disposable runtime. Their
functions are not part of the supplied libraries. These are component exclusions,
not repaired-binary claims.

CVE-2025-1352 and CVE-2025-1376 affect library APIs and therefore required separate
caller review. The collector does not invoke `dwarf_offabbrev` or create/edit ELF
sections. Its actual source uses read-only ELF mappings and DWFL helpers. The
abbreviation path it uses supplies library-owned storage; the string-section read
path validates and acquires file-backed data. The maintained corrections identify
different caller conditions. Both public library APIs remain compiled and
uncorrected: other native/custom callers remain unresolved, not globally excluded.

The existing ordinary unprivileged process-termination receipt contains a decoded
stack trace. Its unchanged library and collector identities were rechecked without
creating another core. This reuses functional evidence; it is not a security test.
Source and unit inspection also preserve credential dropping before analysis,
parser-process isolation, network restrictions and the qualified resource limits.
Those controls are not treated as fixes for unrelated findings.

No crafted ELF/DWARF, malformed input, privilege transition, exploit reproduction,
package rebuild, cryptographic-journal investigation or risk acceptance occurred.
Exact successor binding and the two broader caller scopes remain open.
