# SQLite 3.46 FTS corrective backport

Exact source, patches and six postimages are locked. Debian build rules and compile
features remain unchanged. The recipe builds unsigned qualification packages and
checks the generated FTS amalgamation; it does not update active OS locks.

The first patch covers CVE-2026-154739/154740/154742 using two upstream corrections
and one older output-parameter context adaptation. The cursor patch adapts upstream
154741 and 152923 corrections to the older error API, retaining explicit EOF guards
and the internal integer *id vocabulary path. The ordinary SQL-visible hidden
column now returns a typed pointer (SQL sees NULL), as intended upstream. Details
and original provenance are in SQLITE-CORRECTION-REVIEW.md.

Only ordinary valid-data fixtures are run here: MATCH/NEAR/prefix/ranking,
highlight/snippet, custom auxiliary API, vocabulary, transactions and backup/restore.
No malformed database, exploit SQL, boundary stress or upstream security-reproduction
test suite is part of this qualification. Successful functional checks are not
exhaustive security proof. Independent exact-package inspection and affected OS
consumer/browser/NVR tests remain required before integration.
