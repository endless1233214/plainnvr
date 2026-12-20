# Individual SQLite dispositions for successor review

`sqlite-successor-dispositions.tsv` retains all **22** reviewed system-SQLite
advisories individually. It joins the original 18 operation mappings with the four
later advisories and the exact qualified replacement package. The parent rechecked
the [Debian package tracker](https://security-tracker.debian.org/tracker/source-package/sqlite3)
on December 20; the new package is a local correction, not a claim that Debian's
unchanged trixie package is fixed.

* **Five** rows have reviewed corrections in the qualified component: 152923 and
  154739–154742. Exact successor artifact binding remains pending.
* **Three** retain absent-component exclusion proposals: the unshipped SQLite
  shell/zipfile extension. No new shell or extension package was installed.
* **Fourteen** retain supported-input exclusion proposals, with compiled vulnerable
  code potentially present. Their original operation mappings and later native-
  consumer source review remain explicit; they are not called fixed or accepted.

The parent rechecked the unchanged managed-database entry point and update
snapshot/restore code. The application supplies ordinary fixed schema/query
operations and bound data. The health service restricts its database source to
the local data volume, uses the read-only SQLite backup API and restores its own
snapshot bytes. Neither operation sanitizes an arbitrary supplied database.
The backend runs as `plainnvr`; privileged update work remains a separate trust
boundary. No assertion that arbitrary schema is safe follows from authentication
or a transfer checksum.

The four measured system-library consumers and their source bindings are in
`SQLITE-SYSTEM-APPLICABILITY.md`. The new library retains its original feature
flags and exported ABI. Its actual VM installation preserved managed database
contents and recording bytes; this supports ordinary-operation compatibility,
not malicious-database safety. Chromium's private SQLite remains a separate
implementation assessed in `BROWSER-SQLITE-BUILDINFO.md`.

Before protected clearance, bind the exact successor's consumers, package scopes,
backup/restore provenance and unchanged supported execution paths. Reopen any
exclusion for arbitrary SQL, database/profile import, changesets, extensions,
new native consumers or administrator-customized behavior. The source pin will
also stage the corrected runtime package into the offline pool; that future scope
must be checked rather than inferred from the old pool's absence.

No historical finding was removed, no owner decision was recorded, and no broad
OS-wide fixed claim is made. These completed technical dispositions allow review
to proceed individually instead of leaving all findings identically pending.
