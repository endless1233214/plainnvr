# System SQLite consumer and input assessment

This supplements the individual baseline rows and SQLITE-FOLLOWUP.md. It does not
accept risks, dismiss alerts, change runtime bytes or clear Chromium's private
SQLite. The four new findings remain separate records.

## Exact component and consumers

The preserved revision 26 build-root library is libsqlite3-0
**3.46.1-7+deb13u2**, SHA-256
`317d80bf5d592f98a71e14d2330591d6a339f631f37c5977835af748a1f26715`.
This matches the measured root archive and revision 25's in-memory compile-option
probe. Reuse that probe: **FTS5 is enabled**, alongside FTS3/4, RTree and other
features. No compiled-feature exclusion is claimed and the probe was not repeated.
The five-scope package join includes this package in root/installed, not GTK/text
or offline. Other embedded SQLite implementations require separate inventories.

Read-only ELF dependency inspection confirmed the same four direct consumers as
revision 25. Paths and hashes are retained in the adjacent JSON and raw
`sqlite-review/consumers.txt`:

| Consumer | Supported use and additional evidence |
| --- | --- |
| Python `_sqlite3` | NVR managed database, account seeding, upgrade snapshot/restore. General-purpose Python also exposes SQLite, which does not mean the NVR exposes arbitrary SQL. |
| `liblastlog2.so.2.0.0` | `lslogins` links this library. Fixed Lastlog2 schema and prepared lookup/delete/replace statements with bound account values. |
| `libwtmpdb.so.0.73.0` | OpenSSH `sshd-auth` and `sshd-session` link it. Fixed wtmp schema; user, host, terminal and service values are parameters, not SQL text. |
| `libsoftokn3.so` | NSS database layer. Source SQL uses fixed database tables/schema and generated attribute identifiers with bound data. Review here concerns storage/API inputs only, not cryptographic algorithms. |

There is no sqlite3 shell package in the preserved inventory. ELF inspection
does not enumerate every possible dlopen caller or administrator-installed tool.

## Source and configuration binding

The exact util-linux **2.41.5-0+deb13u1**, wtmpdb **0.73.0-3+deb13u1** and NSS
**2:3.110-1+deb13u5** sources were downloaded against the already authenticated
trixie Sources index, after rechecking its InRelease SHA256/length binding.
Every source archive matches the signed-index record. Only relevant source and
packaging members were extracted. `source-intake.json` records identities.

Reviewed `liblastlog2/src/lastlog2.c`, wtmpdb `lib/sqlite.c` and NSS softoken
`sdb.c` contain no FTS table creation, MATCH query, FTS auxiliary invocation or
extension-loading path. This is a specific operation review, not proof that
arbitrary database schema is safe. Debian's active wtmpdb patch moves its default
database to **/var/log/wtmp.db** and creates its fixed ordinary table when opening
an empty database. The older upstream `/var/lib/wtmpdb` path alone was not used
for a reachability conclusion. In the clean build root, /var/log is root:root
0755 and the wtmp/lastlog databases are absent. Runtime-created databases and
upgraded/custom paths must retain appropriate ownership; no production inspection
or absence-of-use conclusion follows from the clean image alone.

No active Debian patch targeting NSS `sdb.c` or liblastlog2 was found. The relevant
wtmpdb patches were reviewed alongside its original source. Other NSS source
security issues are outside this SQL-input assessment.

## NVR migration and restore boundary

The existing literal-SQL and fixed migration-tuple review remains relevant.
Current `app/persistence.py` opens only the managed NVR database, uses ordinary
tables and bound data, and contains no FTS schema/query or SQL import API. No
extension-loader or arbitrary database upload route was identified in app source.
This supports an exclusion for normal camera metadata/settings/recording requests
against a database created and maintained by PlainNVR.

`appliance/update/health.py` restricts the snapshot source to the appliance data
volume, opens it read-only and invokes SQLite's backup API; rollback copies the
preserved snapshot back. It does not perform an FTS query or run supplied SQL.
That mechanism preserves data rather than sanitizing an arbitrary database.
The owner backup procedure copies existing appliance bytes and checks hashes;
authentication or a matching transfer checksum alone cannot prove a third-party
database/schema trustworthy. A restored database containing substituted views or
triggers is outside the fixed-schema exclusion. No malicious database was created
or opened during this review.

## Individual new findings

| Advisory | Technical disposition |
| --- | --- |
| [CVE-2026-154739](https://security-tracker.debian.org/tracker/CVE-2026-154739) | Required FTS query path absent from reviewed normal NVR and native-consumer operations. Supported-input exclusion for those paths; FTS-capable package remains vulnerable. |
| [CVE-2026-154740](https://security-tracker.debian.org/tracker/CVE-2026-154740) | No reviewed normal consumer issues the affected FTS prefix query. Crafted database/index/schema import remains outside the exclusion; profile/restore provenance is a remaining OS-wide review condition. |
| [CVE-2026-154741](https://security-tracker.debian.org/tracker/CVE-2026-154741) | No reviewed normal consumer creates FTS external-content schema or invokes its auxiliary functions. Substituted database views/triggers remain outside the exclusion. |
| [CVE-2026-154742](https://security-tracker.debian.org/tracker/CVE-2026-154742) | Reviewed consumers do not perform the FTS secure-delete/vocabulary operations. Supported-input exclusion for their normal managed schemas, not an absent-feature or fixed-package claim. |

**OS-wide closure remains conditional on input provenance**, especially restored
NVR databases and NSS profile/database import. Arbitrary Python SQL, alternate
consumers, user-supplied schemas, changesets or extensions reopen the assessment.
The original 18 findings retain their individual revision-25 operation mappings;
this review does not newly clear unrelated SQLite parser or extension findings.
The exact successor must rebind changed Python/native binaries and configuration.
No owner decision is fabricated and no broad risk acceptance is substituted for
remaining evidence.
