# SQLite correction preparation — independent review required

This is the preserved source-preparation record. Subsequent parent patch review,
single package build, ABI/ordinary-operation checks and disposable VM integration
are recorded in `SQLITE-PACKAGE-QUALIFICATION.md` and
`SQLITE-VM-QUALIFICATION.md`. The source pin now binds that qualified component;
exact successor artifact qualification and protected review remain outstanding.

Exact Debian **3.46.1-7+deb13u2** source files were authenticated against the
preserved signed Sources index. Existing Debian FTS corrections were applied to
an isolated source copy. The four new findings are not resolved merely by this
preparation; no package build, database test or runtime integration has occurred.

Only production C/header hunks were retained from the upstream corrective commits.
No malformed database, exploit SQL or upstream security-reproduction tests were
retained or executed. Raw source inputs and review material are under
`D:/PlainNVR-024-release-completion-2026-12-19/sqlite-review/`.

## Three findings: narrowly adapted source patch

Upstream `2e21a28e8d6f579abceae3e995797a866e83356e` covers 154740/154742;
`2f98790dd224128726c92a5771334d50fbab5f3a` covers 154739 and follows it.
The first applies at fuzz=0. The second needs one context adaptation: older
`*pbBadkey` output-parameter syntax rather than the newer local `bBadkey` variable.
Corrective logic is otherwise unchanged. The combined patch applies at fuzz=0 to
a fresh copy of the exact Debian FTS baseline and produces the recorded postimages.

Patch `debian-3.46-three-fts-findings.patch`:
**f5cabe5793fa44e8cb9da7210606ad1e2571170d0b3fab2bcdeb6dcbf8e504c8**.
`sqlite-three-finding-backport.json` records each preimage/postimage.

## Cursor finding: explicit older-version compatibility draft

Upstream `028c36f0c9d947aae67fe00aa37b7464c6596d7a` for 154741 does not
apply directly to 3.46. The older callback lacks newer error helpers and guard
logic. The Debian-referenced 152923 correction
`3504ed01978e059f6cdc1610d91e6ce77b59cd2b` supplies the exhausted-cursor guard.

A locally adapted draft combines typed cursor-value passing with special-plan and
runtime EOF rejection. It uses the older existing SQLite error API; no unrelated
newer error-storage cleanup is imported. The internal `FTS5_PLAN_SPECIAL` integer
`*id` path and `sqlite3Fts5TableFromCsrid()` remain unchanged. Source inspection
shows fts5vocab uses that separate path, so ordinary typed hidden-column values
need not replace its internal cursor identifiers. This is source reasoning for
review, not demonstrated binary compatibility.

Patch `debian-3.46-cursor-correction.patch`:
**a01469b5c8b9aebc74e542cc9f38a08cecb857491210e50490168225dd3e424b**.
Fresh-copy fuzz=0 application passed. `sqlite-cursor-backport-review.json` names
every local adaptation and exact postimage. The draft retains runtime EOF rejection
instead of relying solely on the later upstream assertion.

## Next gate

Independently review both patches and the older cursor semantics before a combined
package build. Preserve all Debian compile features and library ABI. Qualification
must cover ordinary FTS MATCH, proximity, prefix, ranking, highlighting, snippets,
vocabulary and custom auxiliary-function behavior; preserve the upstream intentional
SQL-visible hidden-column change. Verify Debian amalgamation regeneration actually
includes the corrected source. Do not claim fixed merely from successful patching
or unmodified system-library callers. Exact packages and affected NVR/native consumer
regressions remain necessary; no active package lock or owner risk decision changed.
