# SQLite backport exact-package qualification

Unsigned **libsqlite3-0 3.46.1-7+deb13u2+plainnvr1 AMD64** built with the unchanged
Debian configuration and reviewed corrective source. The new isolated builder used
one CPU and 2GiB memory and is now stopped. No active OS package lock, frozen OS
artifact or production system changed.

| Artifact | SHA-256 |
| --- | --- |
| Runtime .deb | `84f671feed5abc5e9e6f539e04dd7b1f9a364826a15a32de16b3614fae49a569` |
| Installed library | `1bd2a31c942df2b7a8f3fb497311b9f46e33a7937a848ebac243e5be7ca8e47c` |
| Buildinfo | `6f87df9fdf0398353913f5e04d8d56b65c5b9248830c2fb930216d90aeeae5b1` |

Outputs are in `D:/PlainNVR-024-release-completion-2026-12-19/sqlite-packages/`.
All 18 package/buildinfo/changes hashes were checked against the unsigned Debian
changes record and copied artifacts. Additional CLI/development/extension packages
are build outputs, not authorization to add new OS packages.

## Actual library checks

Thirteen ordinary valid-data checks passed against the installed exact package:
MATCH, NEAR, prefix matching, consumed ranked rows/scores, highlight, snippet,
the corrected SQL-visible NULL cursor value, custom auxiliary functions, vocabulary
through the preserved internal integer *id path, transactional updates/deletion,
backup/restore row preservation, restored FTS queries and ordinary integrity check.
The actual library contains the new `fts5cursor` marker. This positive marker is
corroborating evidence, not an independent security proof.

Compile-option output exactly matches the frozen library, including FTS and other
enabled features. All **1,427** exported symbol names/versions match with no
additions/removals. Feature flags were not disabled to make findings disappear.
The fixture compiler emitted one misleading-indentation warning in test code;
execution and assertions succeeded. No malformed database, exploit SQL, boundary
stress, physical device or production test was used.

## Build provenance and recovered verification stage

The package compilation completed successfully. Its later generated-source verifier
failed because Python was absent from the minimal builder. The original log and
packages/buildinfo were preserved. The recipe now explicitly installs Python and
retains failed scratch directories. Runtime packages were **not rebuilt** to repair
this verification bookkeeping failure.

The executed recipe version was reconstructed from the known two-line edit history
and saved as `sqlite-review/build-sqlite-executed.sh`, SHA-256
`79767774cdbba1915a472df6ed67ee898dc2ef0c1705f287c0b21aa2009f4747`.
That is an identified historical script version, not a checksum collected before
the build. The current corrected recipe is separately versioned in the repository.

Original temporary generated files had been cleaned after the verifier failure.
Only source generation was subsequently reconstructed from authenticated source,
the locked postimages and original generator commands. No C compilation was
repeated. Reconstructed `fts5.c` contains every reviewed corrective marker and
hashes to `8a3135026a9e69f039ca6cc59f338fa113c63537f75a80da89bff3742bf9fe35`.
**It is not retained original build output, and no original generated-file digest
exists for a byte comparison.** Original evidence still records verified source
postimages before compilation, mkfts5c invocation and generated fts5.o compilation.
The actual binary's new cursor behavior was then tested as described above.

Debian uses `--disable-amalgamation` for its runtime while generating the FTS
component amalgamation. The reconstruction covered that component; it does not
claim a second complete package reproducibility result or retained tool amalgamation.
The original buildinfo describes build dependencies; the later Python installation
is recorded separately as qualification-builder packages.

## Remaining integration gate

Independent exact-package inspection and affected disposable VM NVR/native-consumer
qualification remain necessary before updating the OS lock and building a successor.
These package results support the reviewed five FTS corrections; they do not clear
all other SQLite advisories, accept risk or mark frozen candidates fixed. Protected
release review, signing and publication controls remain unchanged.

## Subsequent independent review and source integration

The parent compared the retained upstream production-code changes with the two
local patches before authorizing compilation. The older-version adaptations keep
the existing error API and integer vocabulary path while introducing typed
auxiliary cursor values and retaining the runtime EOF guard. Padding and buffer
state changes remain the reviewed upstream corrections. No claim of upstream
approval of these local adaptations is made.

The parent independently rehashed the completed runtime package and reviewed its
ABI/feature and ordinary compatibility evidence. The subsequent disposable VM
results in `SQLITE-VM-QUALIFICATION.md` verify actual package installation, loaded
bytes, database/configuration and recording preservation. Successor source now
pins only this runtime package in the existing security lock. No extra SQLite
CLI, development or extension package was added. Actual successor artifact binding
and remaining individual SQLite applicability assessments are still required.
