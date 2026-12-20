# Owner decision: temporary legacy ONVIF compatibility

Recorded from the owner's explicit instruction following local checkpoint
`fab7f7dbff1de8346d298d8f829a3527d9f241e6`. This record supersedes the pending
compatibility question in PTZ-COMPATIBILITY.md and the earlier README checkpoint.
Those documents and their evidence remain historical records.

The owner authorizes the policy at that exact checkpoint for the upcoming
maintenance release: unleased ONVIF movement receives a server-enforced 80–300 ms
pulse; legacy sustained holds are unavailable; overlapping requests may be
rejected while Stop completes; legacy commands do not have the gesture identity
and replay protection of leased commands. These are temporary compatibility
regressions, not authorization to restore indefinite motion. Camera-bound expiry,
ordering, cancellation and fail-safe Stop mechanisms must remain intact.

Restoring sustained holds in the iPhone client is a required companion correction.
Completion of its App Store distribution is not an automatic OS 0.2.4 prerequisite
while the bounded policy remains safe and protocol-compatible. The decision does
not waive hardware qualification or establish device timeout compliance.

The physical acceptance procedure is accepted as a proposal only. Each physical
camera execution requires separate authorization. No production camera operation
or configuration change is authorized. The original physical defect is not yet
declared fixed.

This is not security-risk acceptance, independent security review, an alert
disposition, permission to merge, official signing, upload, publication or
deployment. OS FFmpeg and GRUB decisions remain pending. No gate is changed.

## Companion distribution recommendation for later owner review

Prepare a separate PTZ-focused iPhone update after supported Apple-environment
compilation and simulator qualification. Do not sign, archive for distribution,
upload, notify testers or publish under this decision. Keep OS release readiness
separate from store processing. Select the next available version/build only after
reading current App Store Connect state at the authorized distribution stage.

Use simulator builds with signing disabled and a disposable backend/camera fixture.
Record Xcode/SDK/runtime versions, source commit, dependency resolution and build
logs. The project currently has no discovered XCTest target; add focused tests or
an explicit simulator harness before claiming automated Apple coverage. A build
success alone does not validate gesture behavior.

Required PTZ checks: lease acquisition; finite renewal during a hold; release before
lease response; delayed/lost movement responses; duplicate/reordered commands;
Stop failure; camera/server switching; logout; backgrounding; view disappearance;
expired lease and backend restart. Confirm no cross-camera commands and bounded
motion after client loss. Use a synthetic camera only until separately authorized.

Regression checks: login/session expiry, permissions, WebRTC and HLS fallback,
audio, live-stream recovery, camera selection, orientation, digital/hardware zoom,
presets/home, recording browse/playback/share/save, recorder controls and diagnostics.
Include old-backend behavior: if lease acquisition is unsupported, show a clear
error and never silently fall back to indefinite movement. Define and disclose the
minimum compatible backend for renewed holds before recommending distribution.

Apple tooling is unavailable on the current Windows host. Compilation and simulator
qualification are pending, not passed. No new Apple-environment access is assumed.
