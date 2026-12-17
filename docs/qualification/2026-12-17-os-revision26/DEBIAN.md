# Debian exposure review

Use [components](components.tsv) to select a source, compare exact binaries in each scope and identify the supported entry point. Join [individual rows](advisories.tsv) by source and advisory. [Kernel evidence](kernel.tsv) and [installer-only scope](media-only.tsv) are subsets, not additional advisories. The earlier debian-scope.tsv remains the pre-build comparison. The reported symbols column extracts search hints from advisory descriptions. It does not assert those symbols exist in the shipped binaries. These screening tables are outside the protected security record.

## Evidence and interpretation

Rejoin the [Debian tracker](https://security-tracker.debian.org/tracker/data/json) snapshot SHA-256 `605ba612c1f9c5482c7d53c20686d17d64161e40cb27d8f72e382d72d82b7047` with dpkg binary and source versions from the root, clean VM, offline pool and both installer status files. Include open and undetermined entries, and compare any nonzero fixed_version with Debian version ordering. The two generated debian-installer profile records lack package source mappings. Compare their component inventories and initrd provenance separately. Include the signed amd64 kernel and its installer modules in Linux review despite the separate linux-signed-amd64 source name. The module and library evidence does not cover independently bundled copies.

* **Updated** tracks a corrected package threshold. Samba u3 changes libtalloc2 and libwbclient0. The follow-up server exclusions depend on retaining a CIFS client without domain controller or server roles.
* **Excluded path** identifies a missing role, utility or architecture in the specified scope. **Conditional exclusion** depends on a specific supported configuration, caller or input boundary. Reopen on changed packages, features, consumers or trust boundary. **Backport** routes to existing patch evidence or an upstream version comparison. A comparison alone requires confirmation against Debian changes before closure.
* **Affected hold** identifies the four Chromium findings and ten conditional GRUB rows. Only the latter are candidates for the specific protected GRUB process. **Hardware hold** requires the matching controller, processor or firmware matrix. **Media hold** concerns installer inputs and package selection. **Hold for evidence** keeps the advisory open pending code, version or reachability evidence. No category is release approval. Treat unassigned urgency, missing mappings and incomplete references as uncertainty.

## Kernel

Verified linux-source-6.12 6.12.122-1 against the signed trixie-security package index at SHA-256 `3472bf028ae51e39ff3459b7154f1d1cfd0fed40b9f51e5da980cc96c234ccbc`. The actual amd64 config digest is `16df549cbe0ee7192599493a86ca7606994888e5c10f71285ad2def4d744c6f8`. Kernel image digest `13ded5fca1b02fa7d147024193ada49840330bbd75383be2559ad0d68a49a04b`. Both match revision 25.

Joined Linux CNA programFiles from [CVE records](https://github.com/CVEProject/cvelistV5) to the Debian source tree. Walk each file and its parent directories for simple Kbuild obj-$(CONFIG_...) assignments. Check disabled rules against explicit unset config entries. Complex composite targets, alternatives and renamed files require review. The screen found eight disabled-rule candidates, 27 with no matching file at the supplied path, 82 without usable file maps and 287 other rows. Never exclude by missing filename or VM hardware alone. Version hints are partial. Check full ranges, introduced commits, stable backports and Debian patches. CVE-2025-71188 has conflicting tracker and stable-range evidence. For ksmbd, keep server blacklisting on all paths and independently assess the client.

## Enabled features and execution paths

The runtime BusyBox SHA-256 is `b8744863758c9e192ecc6aa758699b3ee865bf1df3727f7f6eff12021ea51ca3`. The GTK and text installer BusyBox binaries both hash to `72d6b65258228562913742cf6b37c20995549d92b39dafc3dcedecacadd52e00`. The installer lacks the root's httpd, wget, dpkg and cpio applets. Both have ash, awk, tar, mount, tftp and DHCP clients. Check actual invocation and shared helpers. No BusyBox FTP or TFTP server applet was listed.

The network client library includes GnuTLS, nghttp2, nghttp3, LDAP, SSH and RTMP. RAUC consumes a local staged file. The updater uses Python HTTPS. Check CFITSIO and other linked consumers before transferring a protocol exclusion. Python HTTP client digest `79217d4f16fef33de42d4dfa8131ab0f8c171e83acebbd08b80da7a6e7061b19` covers the existing Content-Length patch. It does not establish chunk parser safety for CVE-2026-103995. Prioritize that path, ONVIF Digest redirects for CVE-2026-15806, host resolution for CVE-2026-116566 and Expat binding entropy for CVE-2026-7210. Continue to distinguish firmware, packaged decoder libraries, compiled media tools and browser code.

## Revision 26 results

The five inventories contain 626 root, 627 clean installed, 449 offline, 175 GTK and 99 text package records. The trial B inventory matched the entire 626-row root file. Relative to the earlier inventory, the only changes were the two upgraded Samba libraries in the installed and base roots plus their addition to the offline pool. Signed-index recheck at 16:56:29 UTC verified main amd64 Packages.xz SHA-256 `8239a8f862b79cc034eeae947d39b69c2de51f44492df5b976b98e4979cde439`. The only changed or new binary tuples concerned Dropbear and LibTomCrypt, absent from all five scopes. The other three security components had unchanged digests.

The sorted five-scope sources table hashed to `590f0ce7a226972c714a54c2d026282046014574c5cfca5428cae8608b7d35a6` and the 3,162 tracker matches to `db303c66f9fcdd78bf0a9a4d6e6e29863676a07fc82f31c3c65ca13384b4d434`. These represent 1,266 distinct outstanding package/advisory pairs. Add the 18 corrected thresholds for comparison with all 1,284 baseline rows. No below-fix rows remained. Five already known open Samba entries now also join to the offline pool.

| Technical classification | Distinct pairs |
|---|---:|
| Updated | 18 |
| Excluded path | 181 |
| Conditional exclusion | 155 |
| Backport or version evidence | 118 |
| Affected hold | 14 |
| Hardware hold | 43 |
| Media hold | 42 |
| Hold for evidence | 713 |

This completes the inventory reconciliation. It leaves substantive technical review open, including 363 kernel evidence holds. The media-only list contains 43 rows, including the absent DHCP relay role. It excludes the supplied ISO path from a hypothetical upgrade-only assessment, never an existing loader or any shared code that remains installed.
