# macOS 1.0.1 maintenance candidate (2026-12-13)

Qualified for owner review on macOS. The candidate remains a draft; signing, archive, upload and publication await owner approval.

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

15 pure Swift zoom/transport checks passed with Swift 6.2.1 on Linux before native qualification. They were reused without rerunning them.

## macOS qualification

- The actual `PlainNVRMac` target built in both Debug and Release on macOS with WebRTC 159.0.0. The final unsigned Release build succeeded after the login branding correction. The compiled asset catalog contains the official PlainNVR logo's existing light and dark artwork as named `PlainNVRLogo` renditions; the login screen displays it with preserved aspect ratio.
- The test server was Docker image `ghcr.io/endless1233214/plainnvr:0.1.10`, digest `sha256:a459ac14e49d5e9c97108611bda6b34af29f62bc646ddbc6e46f4ea37d2f72ac`. Disposable AAC and Opus cameras used the existing local camera fixtures. No production cameras or server were used.
- A native test of the Mac connection model canceled a pending real HTTP request and discarded its late result. A subsequent attempt saved only the latest server address. The app also restored its saved fixture session on launch.
- In the actual app, digital zoom changed from 100% to 125%, mouse drag panned the enlarged image, and Reset returned to 100%. Switching between the AAC and rotated Opus cameras selected the right stream and reconnected. The zoom policy's 15 existing portable checks cover bounds and optical PTZ dispatch.
- Native WebRTC statistics on the Mac reported incoming audio for the Opus camera **while muted** and while unmuted. They reported no incoming native audio for the AAC camera, so the app retained HLS compatibility playback. The AAC HLS master advertised `mp4a.40.2`; its `AVPlayer` item reached ready state and advanced, and measured system output had RMS 0.038 while unmuted versus 0 baseline. Opus WebRTC output measured RMS 0 while muted and 0.074 after unmuting. Remuting reduced output to transition-tail RMS 0.013. The app displayed AAC video through HLS and Opus video through WebRTC.
- Both camera recordings contained video and audio tracks. Native `AVPlayer` playback advanced and seeking to 15 seconds advanced to about 18 seconds for each. In the app, stable AAC and Opus segments rendered and advanced in the recordings view. Navigation from live to recordings reduced active WebRTC stream consumers from two to one; player cleanup removed its item after playback.
- App Store Connect's macOS Build Uploads list showed existing 1.0 builds and no 1.0.1 build or build `2026121301` at the time checked. The proposed macOS version/build is `1.0.1 (2026121301)`.

The disposable Docker image only published a `linux/amd64` manifest, so the fixture ran under arm64 emulation. Its embedded go2rtc process crashed twice and restarted; a focused retry after a fixture restart completed the Opus output check. The app did not show the failure on stable segments. The unsigned build preserves bundle ID `com.versarepair.PlainNVRiPhone`, team `2XC4MPD9AK`, automatic signing, sandbox and network-client entitlements, and minimum macOS 14.0. A signed archive and App Store upload are outside this qualification and require owner approval.
