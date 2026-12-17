# Revision 25 security reconciliation

Review basis on 2026-12-17 UTC is [the frozen candidate](README.md). This assessment is technical input to the protected verifier. It grants no approvals. All 196 indexed private files rehashed correctly. Read-only inspection used the preserved candidate filesystem, final package inventories and Debian metadata. GPG verification of the security InRelease and SHA-256 of its amd64 index again yielded Chromium 156.0.8078.149-1~deb13u1. The refreshed Debian tracker snapshot `4425652fbce70d55ae8aa731de8ccede90256fe05a6411758f4c26b2c3f45b78` added and removed zero scope/source/advisory/status tuples relative to the recorded scan. No package fell below a published trixie fix. Source matches remain a separate screening population from the 139 required findings.

## Chromium

The [Debian status](https://security-tracker.debian.org/tracker/source-package/chromium) and the actual Linux executable `694181a5c37e85e61eda9bf8d6ca7c36e4eeb9a925a60b2aaaf8901b4a799332` support the following dispositions.

| CVE | Technical disposition |
|---|---|
| CVE-2026-147884 | Windows ANGLE path excluded on this Debian amd64 target. |
| CVE-2026-147895 | Hold. Crafted HTML reaching Loader can cause use after free with potential code execution in the sandbox. |
| CVE-2026-147986 | Hold. Crafted HTML reaching Paint can expose cross-origin data. |
| CVE-2026-148009 | Hold. Paint authorization defect can disclose cross-origin data. |
| CVE-2026-148081 | Hold. Separate Paint authorization defect with the same content prerequisite. |

The last four are affected browser code. No direct camera-to-HTML exploit was demonstrated. They are outside the GRUB exception and cannot be owner-waived through that gate.

* appliance/kiosk/start.sh launches Cage and Chromium with a runtime profile as plainnvr-kiosk. The file recovery page links and probes only numeric loopback ports 8790 and 8787. Setup completion retains location.hostname and switches to 8787. Login and logout select local paths. The application redirects to / and /login.html. The dashboard, login scripts and styles are bundled. Static serving resolves beneath STATIC_DIR.
* static/appliance-address.js creates clickable links to local interface IPs from appliance/control/server.py over plain HTTP. A LAN address is a distinct origin and its ownership may change. The kiosk has no destination policy preventing other navigation or redirects. The camera compatibility download stays on the same origin. The unlocked file manager uses a downloaded blob. Privileged file and terminal access are administrator trust boundaries, including the ability to change trusted files.
* static/app.js and ui.js escape displayed names and event text. ONVIF profile, preset and status labels use textContent. Camera URLs enter form values or backend requests. Live and recording routes use generated camera IDs and local service URLs. The player can process untrusted media. Its vendored WebRTC client lists external STUN endpoints, which do not deliver HTML. HLS proxy requests target go2rtc. Python urlopen can follow upstream redirects and the proxy forwards selected content headers without forwarding Location. Do not assume a general redirect ban from the Tapo transport. These checks do not establish full isolation or absence of injection across future clients.
* The managed file `e480eb9a45add8356ebf2c64887b4e1b4ae6ceb9a7fcbfc76467d5f1d82b15b9` disables password storage and browser sign-in only. The root-owned mode 4755 sandbox helper is installed. No sandbox-disabling kiosk flag was found. Debian defaults limit background networking and extensions. The dashboard CSP constrains framing and base URI. It does not enforce script, media, connection or top-level navigation allowlists. Sandbox availability cannot clear renderer vulnerabilities. Per-process sandbox enforcement was not measured.

Prefer an authenticated supported trixie security update covering all four issues. If delayed, evaluate [managed Chromium URL filtering](https://support.google.com/chrome/a/answer/7532419?hl=en) with a default deny and narrowly scoped recovery file, loopback setup and dashboard exceptions. Verify actual policy loading, LAN link behavior, external redirects, child windows, downloads, subresources, local files and WebRTC in a disposable installed guest. Pair with per-service egress restrictions and removal of unnecessary external navigation. Preserve setup recovery and camera connectivity. Filtering alone cannot prevent a crafted same-origin page. A separately qualified headless build without the browser execution path is another possible mitigation. Merely stopping the service is insufficient because maintenance units restart it. None of these changes is in revision 25. Keep the release held pending correction or independently proved effective exclusion.

## SQLite across the OS

libsqlite3-0 3.46.1-7+deb13u2 SHA-256 `317d80bf5d592f98a71e14d2330591d6a339f631f37c5977835af748a1f26715`. The read-only root's Python in-memory probe reported FTS3/4, FTS3 parentheses, FTS5, RTree, session and loadable extension support. The module list lacked zipfile. There was no sqlite3 shell package. OS-wide technical disposition is a supported-input exclusion with vulnerable code present, subject to independent review.

* The application and appliance Python call-site review found 49 literal statements and a fixed migration tuple. No user-provided statements, schema import, extension-loading calls or FTS query API were identified. app/persistence.py uses the managed database. The trial health service restricts its source to the local data volume, opens read-only and uses the SQLite backup API. Preserve only authenticated, trusted backups. A crafted database is outside this exclusion.
* The dynamic linkage inventory and ELF imports cover Python, NSS softokn, lastlog2 and wtmpdb. The latter three use database APIs and bound parameters. No exposed SQL interface, session changeset use or ranked FTS callback was identified there. Python exposes extension/authorizer APIs but the reviewed service code does not call them. The browser contains SQLite-related strings without a system SQLite dependency or observed FTS5 build markers. String absence cannot certify its private implementation. No application route offers SQL to the browser. Reassess browser internals if a new SQL exposure is found.
* The inventory covers installed packages, the update root and the offline and initrd mappings in the preserved scan. It does not assume Docker's SQLite assessment transfers. Reopen for user SQL, arbitrary database or profile import, changesets, extensions, altered backup trust, new consumers or browser bindings. An unlocked OS administrator can run arbitrary code and is a trusted principal.

| Debian SQLite findings | Required path absent from reviewed use |
|---|---|
| CVE-2026-152923 | [Exhausted ranked FTS5 cursor and auxiliary callback](https://security-tracker.debian.org/tracker/CVE-2026-152923). No FTS schema, rank query or highlight path. |
| CVE-2026-119372, 119373, 119374 | FTS snippets, rowid merge or secure deletion operations. |
| CVE-2026-119371, 119376, 119591 | Attacker-selected expression, compound query or view structure. |
| CVE-2026-119377, 145577 | Reliance on SQLite authorizer policy for table access control. |
| CVE-2026-119378 | RTree virtual table operations. |
| CVE-2026-119379, 50812, 50813 | Session extension changeset processing. |
| CVE-2025-70873, CVE-2026-145576, 119586 | zipfile extension or command-line shell recovery. |
| CVE-2021-45346, CVE-2026-119375 | Hostile SQL or crafted database input. |

## GitHub analysis

Main has 11 open alerts, numbers 12 through 21 and 23. No open Dependabot or secret-scanning alerts were returned. [PR analysis](https://github.com/endless1233214/plainnvr/runs/154162758253) reports five high path alerts on the candidate's setup implementation. The PR result is red. No dismissals, exclusions in scanner configuration or gate changes were made.

The [139-row ledger](required-review.tsv) keeps the original IDs. Additional alerts below must be tracked in any protected review alongside the Chromium and SQLite deltas. Source 5d21978 changed the operations behind 15–20. The replacement still consumes authenticated setup input. The findings cannot be closed just because their original locations changed.

| PR alert | Operation and assessment |
|---|---|
| CODEQL-24 | Line 223 opens one checked component relative to an open parent with O_DIRECTORY and O_NOFOLLOW. |
| CODEQL-27 | Line 237 creates one component with mode 0700 relative to that descriptor. No absolute path or slash passes component validation. |
| CODEQL-28 | Line 238 reopens the child with the same no-follow flags. A substituted symlink fails. |
| CODEQL-25, CODEQL-26 | Line 255 compares descriptor identity with lstat and canonical path. These are read-side checks. No path-based privileged chmod or chown follows. |

The base is a system-selected mount. Each component rejects empty names, dot navigation and characters outside the ASCII allowlist. Parent ownership is checked. Permission operations use open handles. Network directory creation drops privileges. Existing files prevent fresh setup. Retry rechecks the journal paths. The [focused checks](check-storage.py) and nine original tests passed as an unprivileged account in a temporary Linux fixture against storage.py hash `680f262b9a31a870ffacd6018f9215f2c1838b458ab5320d4c0647c27086754d`. This includes a replacement between creation and reopen. The descriptor does not freeze ancestry against concurrent directory moves or guarantee that later unprivileged pathname consumers see the same object. Trust the local mount and administrator and require private, stable directory ownership during setup. An SMB server controls its own namespace. Independent review of those assumptions and the five findings remains required. No demonstrated need to change candidate bytes merely to silence the scanner.

## EFI, recovery and module trust

The signed installer chain and the generated installed loader are distinct. The fresh VM installed grub-efi-amd64-unsigned. initialize.py uses grub-install for PC, EFI removable fallback and the named EFI entry with --force. Recovery.py also regenerates EFI paths. Both fresh EFI executables lacked a signature table. Installing shim packages alone does not make those files trusted. The fresh VM did not provide an enforcing Secure Boot test. An enforcing host may reject this path. Before claiming support, qualify a distribution-signed shim and compatible signed GRUB path, A/B selection, recovery, firmware revocation policy and kernel verification in an enforcing disposable VM. Never substitute an unsigned local GRUB patch or disable enforcement.

Both SPL and ZFS report a DKMS module signature under key ID `73:71:31:E1:C2:83:AD:75:90:00:A4:A8:4C:22:52:A4:76:2C:DD:34`. The installer hook removes the build MOK private key and public certificate. A signature with an untrusted key explains the observed module warning. Enforcement may reject those modules, affecting ZFS availability. Require trusted module provenance or a supported distribution-signed alternative before claiming enforced-mode ZFS support. No test key enrollment. See [Debian Secure Boot guidance](https://wiki.debian.org/SecureBoot).

The root-only RAUC path retained both measured EFI binaries, changed the inactive root UUID in the menu and updated slot payloads. It does not fix loader vulnerabilities or preserve module trust automatically. Preflight actual firmware policy, loaders, storage dependencies and restore capability before any separately authorized deployment. No new Secure Boot prerequisite. No physical inventory was taken.
