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
  video. A separate UI XCTest run failed to launch, so the gesture and startup
  UI results remain from the 153.0.0 run before this dependency-only update.
- Against the exact qualified Docker 0.1.9 image, the iPhone simulator passed
  sign-in, saved-session restoration, logout, native WebRTC video, switching
  and reconnecting between two video-only cameras, and authenticated remote
  recording playback and seeking. Switching to a synthetic feed carrying AAC
  returned HTTP 502/503 at the disposable server's WebSocket handshake before
  the client sent its WebRTC offer. The saved trace does not identify the
  server or relay cause; AAC switching and audible output remain unverified.
  A slow disposable login fixture exceeded the intended five-second
  interactive deadline. The WebRTC 159 UI XCTest retry stalled before its
  assertions, so physical-device and exact-SDK gesture coverage remain open.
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
- The public Google Play listing still describes the initial release and shows
  an October 11 update date. The repository's initial Play release source used
  version 0.1.0, code 1. Neither the current Play Console build record nor the
  upload signing identity was available in the checkout or preserved mobile
  evidence. Confirm both before preparing a signed in-place update; code 2 is
  an engineering candidate, not a verified store submission number.
- The reviewed CVE-2026-148124 fix changes Chromium Blink's browser
  Encoded Transform implementation. PlainNVR's native Apple WebRTC package
  does not bundle Blink, so this Chrome advisory does not apply to its native
  player. The 159.0.0 framework change is supported dependency maintenance;
  its exact provenance and smoke results are in the private Apple handoff.
- iPhone retains `com.versarepair.PlainNVRiPhone` and Xcode team
  `2XC4MPD9AK`. The unsigned WebRTC 159 candidate uses provisional version
  1.0.1 (2026121102). The public App Store marketing version is 1.0, and a
  paired iPhone has developer build 1.0 (2026092302). The current live App
  Store and TestFlight build numbers remain unverified without App Store
  Connect access. Local automatic development signing is available, but no
  usable Apple Distribution identity or signed in-place upgrade was verified.
- Android still uses HLS. Native WebRTC parity is tracked separately in
  [issue #64](https://github.com/endless1233214/plainnvr/issues/64).

Physical Wi-Fi and VPN transitions, physical optical PTZ, a signed store
upgrade, the exact WebRTC 159 UI gesture suite, and live AAC switching remain
unverified. The detailed iPhone 0.1.9 and release identity records are in the
private Apple WebRTC 159 handoff. No store submission or server build is part
of this candidate.
