# Mobile maintenance candidate, December 11, 2026

This temporary branch combines the iPhone startup and zoom correction with the
equivalent Android maintenance. It is based on `main`
`1eda6f9db579019cd23c263da87f37071c7bf834`. Store submission is pending.

## Behavior

- iPhone: digital zoom is the default on fixed and pan/tilt-only cameras;
  confirmed optical zoom uses PTZ unless the user selects digital. The shared
  client restores a saved session asynchronously, exposes Cancel during
  connection and sign-in, cancels its URLSession task, and rejects late results
  after server edits.
- Android: the existing Media3 HLS player gains local pinch, drag and double-tap
  reset through its TextureView. Hardware zoom buttons appear only for
  confirmed zoom capability. Launch presents an interactive form without a
  network request. Explicit Connect, Test connection and sign-in attempts have
  Cancel actions that disconnect the active HttpURLConnection. Old responses
  cannot replace a newer server or auth state. The session cookie remains in
  memory; the password is not saved.

## Verification

- iPhone: 12 zoom-policy configurations and nine connection fixtures passed.
  The simulator closed a delayed request 1.33 seconds after Cancel, before its
  five-second deadline. Fixed, pan/tilt-only, optical, manual-digital,
  portrait, landscape, reset and camera-switch cases passed. Digital gestures
  generated zero PTZ requests. Both Apple targets built.
- WebRTC 159.0.0: both targets built against pinned package revisions, and
  native iPhone-simulator and macOS playback smoke checks decoded disposable
  video. A completed warm-simulator UI run passed both targeted XCTest cases
  for startup controls, rotation, zoom gestures and camera switching. The
  synthetic PTZ fixture saw only two expected optical zoom requests.
- Against the exact qualified Docker 0.1.9 image, the iPhone simulator passed
  sign-in, saved-session restoration, logout, native WebRTC video, switching
  and reconnecting between two video-only cameras, and authenticated remote
  recording playback and seeking. A follow-up isolated fixture returned HTTP
  101 for all nine traced WebSocket upgrades, and AAC camera switching decoded
  video. The earlier 502/503 did not recur; its backend trigger remains
  unresolved. The AAC live audio counter remained flat, while a separate Opus
  feed advanced the audio counter. Physical audible output remains unverified.
  Sign-in and account setup now allow a 16-second request and a 26-second
  overall deadline; quick connection and session checks retain five/eight
  seconds. Eleven HTTP fixtures passed, including an 11-second credential
  response, real cancellation, and one POST on a stalled login.
- Android: `testDebugUnitTest`, `connectedDebugAndroidTest` (four device tests),
  `assembleDebug` and `assembleRelease` passed. The delayed-server device test
  checked immediate UI access and that Cancel closed the socket before timeout.
  The zoom device test checked the real TextureView transform. On a disposable
  emulator, the app authenticated, displayed synthetic HLS live video, and
  played and sought a completed recording against both published Docker 0.1.8
  and qualified Docker 0.1.9. The 0.1.8 screenshots and Android test XML are
  archived in the private mobile evidence folder.

Docker manifests: 0.1.8
`sha256:09ea6edf1fad0268e569a65a0819e6b50f3f17f845332671a42359f862c371d3`;
0.1.9
`sha256:9d986c0f5eb1909f971cab6a38abaddae1786c30d98eb12d419673b016365c13`.

## Dependencies and release identity

- Android Media3 remains stable 1.11.1. Resolved Guava was constrained to
  33.8.0-android for the applicable 2026 advisories. The Android package ID
  remains `com.versarepair.plainnvr_companion`; the candidate uses version
  0.1.1, code 2, and is unsigned.
- The original archived runtime dependency listing predates that constraint
  and shows Guava 33.3.1-android. A fresh graph from the current maintenance
  source resolves 33.8.0-android and failureaccess 1.0.3. Reassembling the
  Android Release APK produced the same SHA-256 as the preserved unsigned APK,
  `a8e8c176607949de5d88a407acb8853bbac11a04746ca3fa8aa63a74fcc72b4b`.
  The corrected graph is archived separately as
  `Android/release-runtime-dependencies-626654b.txt` (SHA-256
  `e8363cbe311323ba3cebf499c8e3bb4696c80002970c96b87346b3b402d3a95a`);
  the older listing remains preserved as historical evidence.
- Authenticated Play Console readback on December 11 confirms package
  `com.versarepair.plainnvr_companion` and production release `1 (0.1.0)`,
  code 1, at 100% rollout with no unpublished changes. Play app signing is
  active. Its upload-key SHA-256 certificate fingerprint is
  `AC:98:97:3B:78:53:A6:9A:D3:BA:4F:0D:09:73:D7:AB:01:6C:56:24:B1:30:07:61:BD:97:A3:FA:AF:C6:3D:A8`.
  The matching private upload key has not been found in the inspected project
  paths. Code 2 remains an unsigned engineering candidate until that key is
  available and a signed in-place update is tested. Do not reset the Play
  upload key merely to advance this release.
- The reviewed CVE-2026-148124 fix changes Chromium Blink's browser
  Encoded Transform implementation. PlainNVR's native Apple WebRTC package
  does not bundle Blink, so this Chrome advisory does not apply to its native
  player. The 159.0.0 framework change is supported dependency maintenance;
  its exact provenance and smoke results are in the private Apple handoff.
- iPhone retains `com.versarepair.PlainNVRiPhone` and Xcode team
  `2XC4MPD9AK`. The unsigned WebRTC 159 candidate uses provisional version
  1.0.1 (2026121103), ZIP SHA-256
  `f6d6512410470f5a70b416d5882c15e787d915f72c91f8094078a815cc1549d2`.
  The public App Store marketing version is 1.0, and a
  paired iPhone has developer build 1.0 (2026092302). The current live App
  Store and TestFlight build numbers remain unverified without App Store
  Connect access. Local automatic development signing is available, but no
  usable Apple Distribution identity or signed in-place upgrade was verified.
- Android still uses HLS. Native WebRTC parity is tracked separately in
  [issue #64](https://github.com/endless1233214/plainnvr/issues/64).

Physical Wi-Fi and VPN transitions, physical optical PTZ, audible output and a
signed store upgrade remain unverified. The detailed iPhone 0.1.9, login
deadline and release identity records are in the private Apple WebRTC 159
handoff. No store submission or server build is part of this candidate.
