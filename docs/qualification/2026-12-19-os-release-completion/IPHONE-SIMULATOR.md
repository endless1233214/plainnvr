# iPhone companion qualification on supported Apple CI

[Run 50613863492](https://github.com/endless1233214/plainnvr/actions/runs/50613863492)
passed on the standard `macos-26` runner with Xcode 26.6 (17F113) and Swift 6.3.3.
The initial workflow-validation failure, run 50613630915, started no jobs; moving
the `runner.temp` references from job-level environment to step context corrected
that configuration error. It was not an application compile failure.

## Exact source and evidence

- PR head: `96d91faa7821c7466281d75e4ddac3417ed159b8`.
- Actual checked-out PR test merge: `b10d9197a555674fb4ae2ce5b5df0cfa9fd88e61`.
  Parents are main `b4c04393a412ce5621249f79d6cdb61db2024d4f` and that PR head.
  The `ios/PlainNVRiPhone`, `ios/ci` and `ios/tests` Git subtree identities match
  the PR head exactly; no project merge or release promotion occurred.
  [Source ancestry record](ios-simulator-50613863492/source-ancestry.json).
- CI evidence artifact: `17361431205`, name
  `iphone-simulator-evidence-50613863492-1`.
- Downloaded ZIP SHA-256:
  `52a141e75a492102788a6e2f302513fcbd35ae62b0c1d0790babe99618f2e342`.
  It independently matches GitHub's artifact digest. All 20 extracted files
  were compared byte-for-byte to the ZIP; hashes and lengths are retained in
  [the manifest](ios-simulator-50613863492/artifact-manifest.json).
- Simulator executable SHA-256:
  `a650eac9daaa4a88d7faea95dba6849715d1ab280f4a539d132973dd9b6eb111`.
  This is an unsigned simulator product identity, not a distribution artifact.
- `Package.resolved` SHA-256:
  `32be216f115d3708a8b7c3027291239cb664904cfe63ebfad93dfcd5522dea03`;
  it remained unchanged. Existing WebRTC 159.0.0 revision
  `bd2581ba9b7303ce058fc29bf8b387736991a930` was retained.

Original full intake: `D:/PlainNVR-024-release-completion-2026-12-19/ios-ci-50613863492`
and adjacent ZIP/manifest. CI artifact retention is seven days; these local
copies preserve the completed evidence beyond that retention window.
Preserving evidence does not extend the existing release-evidence freshness
requirements or substitute for the OS protected attestation.

## Passed checks

The actual iOS application compiled with `CODE_SIGNING_ALLOWED=NO`,
`CODE_SIGNING_REQUIRED=NO`, empty signing identity and empty development team.
It installed and launched on a newly created iPhone 17 Pro/iOS 26.5 simulator,
remained alive with a positive process ID, and rendered
[the sign-in interface](ios-simulator-50613863492/simulator-login.png).

The simulator had no saved server address before launch. The displayed
`192.168.1.172` text is the pre-existing TextField placeholder, not an entered or
saved target. The fresh-defaults host regression independently verifies that an
empty saved address creates no restore attempt. No login button was operated,
and only the host Swift fixture connected to its explicit `127.0.0.1` server.

All 12 existing zoom-policy cases passed. Six host Swift scenarios compile the
real Models, Client and ViewModel sources without test-only runtime branches:

1. Fresh defaults have no network target or restore attempt.
2. Holds renew with increasing sequence, one captured lease, 300 ms requests and
   a scoped Stop on cancellation.
3. Releasing before a delayed lease reply sends no movement.
4. Camera switching sends Stop to the captured camera before a delayed movement
   response completes.
5. Failed Stop blocks further same-camera movement; deliberate retry after a
   selection change still targets the original camera and clears the failure.
6. A fully received movement with a dropped response is sent exactly once.

The last case validates the focused client correction: PTZ POSTs, including
lease and Stop requests, no longer use the generic automatic transport retry.
Explicit gesture/coordinator/user actions retain control of retries; unrelated
request retry behavior remains unchanged. [PTZ receipt](ios-simulator-50613863492/ptz-tests.log)
and [zoom receipt](ios-simulator-50613863492/zoom-tests.log) are preserved.

This does not qualify physical camera timeout compliance, physical overtravel,
touch interaction on real devices, or native media playback in this simulator.
No provisioning, private keys, official signing, mobile upload or distribution
was performed. CI uploaded logs/JSON/screenshot only, not an application or
archive. The existing owner-approved bounded legacy-client policy remains in
force, and companion distribution still needs separate owner review.

Workflow review: only pull-request and manual triggers, standard `macos-26`,
40-minute job timeout, `contents: read`, SHA-pinned checkout/upload actions and
checkout credential persistence disabled. No repository/environment secrets,
provisioning access or keychain actions are requested. The artifact allowlist is
logs, JSON and PNG in the dedicated evidence directory, retained for seven days.
The ephemeral compiled products and simulator data are outside that directory.
No additional workflow permission or secret-scope concern was found.
