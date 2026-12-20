# Legacy PTZ compatibility proposal

Draft for owner review; not release approval. The predecessor iPhone source at
`5d9b2bccde842a03d9831610ff762362c4ac1fc2` sends `continuous=true`, duration 300 ms
once on press, and a separate Stop on release. It sends no renewal. This source
inspection is not a new inspection of the signed App Store binary.

For ONVIF, an unleased directional request now receives an 80–300 ms pulse,
even if continuous=true or a longer duration is requested. It creates no lease.
A second unleased movement cannot extend the pulse: the previous backend Stop
must finish first. Explicit Stop remains available. Failed Stop retains the
existing movement hold. Authorization, disabled-camera checks and endpoint
validation remain unchanged. Victure DVRIP retains its timed move/Stop driver;
Victure direct retains bounded step commands. Neither interprets continuous as
an indefinite ONVIF move. No camera-specific driver was replaced.

The legacy iPhone request shape passes the loopback SOAP fixture, including the
300 ms device timeout, independent server Stop and later explicit client Stop.
Individual commands remain protocol-compatible. Actual installed iPhone UI and
hardware usability are not yet qualified. Long holds become a single pulse;
rapid taps can return an error until Stop finishes. Existing source selects the
current camera for Stop, so selection changes in the old client are not repaired
by this policy; expiry still stops the captured original camera.

Legacy requests lack a gesture identity and sequence. A duplicate arriving after
a completed Stop cannot be distinguished from a new intentional tap. It can cause
another short pulse. We do not claim replay/order guarantees for that format.
Leased clients retain ordered camera-bound gestures. No server-generated renewal
or inference of continued user intent is performed.

Owner decision still needed before release integration: accept temporary loss of
sustained legacy ONVIF holds, rejection of overlapping rapid taps and the stated
legacy command-identity limitation, or require a qualified renewable-lease iPhone
update first. The instruction to investigate this behavior is not recorded as
approval of its regressions. Neither choice authorizes hardware testing or release.

Validation: 68 Python tests pass with no skips under the normal WSL user, including
three added legacy tests. A root run skipped the existing read-only-directory
permission test; the unprivileged rerun passed it. Earlier 14 Node and 11 browser
results remain unchanged source evidence, not a new browser run. Xcode and Swift
are unavailable on this Windows host; Apple compilation/simulator checks remain
open. The original physical overtravel defect is not declared fixed.

## Controlled physical acceptance procedure — not executed

1. Obtain separate owner authorization identifying a non-production test camera,
   model/firmware, operator and allowed directions. Use an isolated test NVR and
   camera network; no production inventory or credentials. Record exact software
   hashes, device timeout capability/range and PTZ speed range. If 300 ms is not
   supported, stop and review a driver-specific policy; do not silently extend it.
2. Secure the camera with cables clear and place it near the centre of its travel,
   well away from mechanical limits. Mark a small permitted movement envelope.
   Disable patrol/tracking. An operator must have immediate local power isolation
   for this test camera and an independent vendor Stop control. Do not rely on a
   network disconnect as the emergency stop. Record initial position/settings.
3. Begin with the minimum supported nonzero speed and one 80 ms pulse. Record
   actual start/stop times and angular displacement on video. Send explicit Stop;
   observe at least two seconds stationary. Abort and isolate camera power if it
   crosses the marked envelope or continues beyond timeout plus a predeclared
   200 ms observation margin. Never test by running into an end stop.
4. Only after the first pulse passes, test one 300 ms legacy pulse, then a short
   leased hold capped by the operator at 500 ms. Verify release, cancellation,
   focus loss and switching to a synthetic second camera stop the original.
   Test duplicate/reordered leased requests and overlapping legacy requests using
   the already qualified fixture harness, with the same physical envelope.
5. Separately authorize fault injection on this disposable setup. Test browser
   loss, test-backend termination and blocked Stop delivery, one condition at a
   time. Independent camera timeout compliance must stop movement within the
   declared bound when no network Stop can arrive. Keep the power cutoff attended.
   If this fails, the model is not qualified for continuous PTZ; do not waive it.
6. Preserve timestamps, requests with secrets removed, observed displacement,
   Stop failures, recovery and model-specific limitations. Restore test settings.
   Require a reviewed pass for each supported driver/model claim. Synthetic passes
   alone do not establish physical stopping distance or firmware compliance.
