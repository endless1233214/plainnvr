# macOS 1.0.1 maintenance candidate (2026-12-13)

Source-only draft; native macOS build, playback and distribution gates remain open.

- Reuse the iOS 1.0.1 cancellable connection implementation in the Mac-specific view model, excluding iOS Photos integration. Use the existing interactive URLSession, deadlines, cookie commit and attempt identity protections. Guard late recording responses against a changed camera, date or session.
- Add Mac sign-in progress, Cancel and inline feedback without blocking entry fields. Restore only a saved session once on startup.
- Add digital zoom (1x–6x), mouse drag, trackpad magnification, reset, configured rotation and explicit optical zoom buttons using the shared camera zoom policy. Gestures never send optical PTZ commands. Live fullscreen uses the Mac window; recording AVPlayer controls remain unchanged.
- Keep HLS audio when native video arrives without decoded audio; expose the existing inbound-audio statistics check on both Apple targets, without changing the iOS implementation or Mac audio device. Verify Mac native-audio detection and real output before release. Stop duplicate consumers after handoff and cancel observers/timers/tasks on exit. Add bounded-delay HLS retry for failures/stalls.
- Preserve bundle ID, team, sandbox, deployment minimum macOS 14.0, pinned WebRTC 159.0.0 and the existing app record. Candidate version 1.0.1, proposed build 2026121301; verify availability in App Store Connect before archiving.

Portable regression command, from repository root:

```sh
swiftc MacOS/PlainNVRMac/PlainNVRMac/MacLivePolicy.swift MacOS/tests/MacLivePolicyTests.swift -o /tmp/plainnvr-mac-policy
/tmp/plainnvr-mac-policy
```

15 pure Swift zoom/transport checks passed with Swift 6.2.1 on Linux. This does not establish SwiftUI/AppKit/WebRTC compilation or native playback.

Remaining on the Mac: unsigned Xcode build with the resolved WebRTC package, native startup/real request cancellation/stale response fixture, actual zoom and PTZ policy with synthetic cameras, measured AAC and Opus output/mute/handoff, camera switching/reconnection, recording playback/seek, close/navigation cleanup, saved-settings in-place upgrade, signing and App Store submission after owner approval. Use isolated fixtures against exact Docker 0.1.10; do not modify production, iOS, Android, Docker, or OS releases. Keep the draft until verified.
