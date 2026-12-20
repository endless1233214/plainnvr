# SQLite follow-up: individual findings remain open

The revision 26 system SQLite hash matches revision 25's measured library:
`317d80bf5d592f98a71e14d2330591d6a339f631f37c5977835af748a1f26715`.
The earlier FTS5-enabled build evidence therefore remains relevant. It is not a
compiled-feature exclusion. Other consumers and the new browser must be bound
separately; matching this library does not prove every consumer is unchanged.

Fresh Debian advisory reads retain vulnerable trixie `3.46.1-7+deb13u2` for each
row below. Debian's no-dsa classification is not project acceptance.

| Advisory | Required exposure to reconcile | Disposition |
| --- | --- | --- |
| [CVE-2026-154739](https://security-tracker.debian.org/tracker/CVE-2026-154739) | User-directed FTS5 SQL and affected proximity queries | Open: prior fixed-query NVR analysis supports a narrow service exclusion, not OS-wide closure. |
| [CVE-2026-154740](https://security-tracker.debian.org/tracker/CVE-2026-154740) | Crafted FTS index/database followed by prefix query | Open: backup/database provenance and all consumers require review. |
| [CVE-2026-154741](https://security-tracker.debian.org/tracker/CVE-2026-154741) | Crafted database schema with FTS auxiliary-function execution | Open: authentication of a backup uploader alone does not establish safe database contents. |
| [CVE-2026-154742](https://security-tracker.debian.org/tracker/CVE-2026-154742) | FTS secure-delete operations and attacker-directed SQL | Open: map enabled functionality to actual consumer queries. |

The existing literal-SQL, no-FTS application review may be reused only for unchanged
call sites and inputs. NSS softokn, lastlog2, wtmpdb, Python backup/migration paths
and Chromium's private SQLite remain separate boundaries. A supported-input
exclusion requires evidence that affected operations are unreachable through
supported inputs, including restore. No arbitrary SQL or database import is
declared safe. Upstream correction references in the advisory pages are leads
for authenticated patch review, not verified backports. No row is cleared here.
