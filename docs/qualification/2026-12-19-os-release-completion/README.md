# OS 0.2.4 release completion checkpoint

**Not release-ready. No successor candidate built. No risk accepted.** Work continues from PR #83 source `5d9b2bccde842a03d9831610ff762362c4ac1fc2`. Revisions 23–26 and their evidence remain preserved. These changes are a source draft, not a change to the qualified revision 26 binaries.

## PTZ

The web pointer-down path used an ONVIF ContinuousMove without a device timeout. Release waited for the movement HTTP response and then selected the current camera again for Stop. Camera switching and missing focus/navigation cancellation could leave the original camera moving. These code paths explain the reported overtravel mechanism; no production-camera experiment was performed.

The correction uses server-issued camera-bound leases, monotonic command sequences, finite 300 ms movement renewals, explicit cancellation and per-camera serialized wire commands. Leases do not survive restart. Expired, duplicate and reordered movements are rejected. Cancellation invalidates queued work before waiting for camera I/O. Movement eligibility is checked again after discovery and before SOAP dispatch. Every ONVIF move includes a timeout. A separate backend timer sends Stop without requiring a live browser. Uncertain movement delivery triggers Stop without retrying movement at another endpoint. Three failed Stop attempts hold further movement until an explicit Stop succeeds. Graceful shutdown attempts bounded cleanup; forced process loss relies on the device timeout.

The browser sends Stop without waiting for the movement response. Release, pointer cancellation, lost capture, blur, hidden document, page departure, navigation, logout and camera switching cancel the captured camera. Digital zoom no longer consumes a physical Stop. Holds renew finite movement, and keyboard clicks remain finite. Cancellation before lease acquisition deliberately sends no late movement.

An iPhone source adaptation captures the client/camera and renews the same lease, cancelling on release, disappearance, backgrounding, selection or server changes and logout. **Apple compilation and simulator qualification remain pending.** The currently distributed iPhone build sends one continuous command and cannot sustain a hold against the finite-expiry backend. A coordinated compatible client is a release prerequisite unless the owner explicitly approves a different compatibility policy. No mobile signing, upload or release occurred. Android's existing 300 ms request format and the Victure driver paths are retained.

Evidence includes 65 passing Python state-machine, driver, ONVIF and authentication regressions; a loopback HTTP SOAP actuator; 14 passing Node/controller and UI-shell tests; and eleven real-browser event scenarios with every network request intercepted. See the adjacent logs. The loopback fixture admits only its own address in a test-local override; production endpoint validation is unchanged. The real-browser run used Edge `159.0.4402.72`, not the OS Chromium candidate. No physical camera was contacted.

Limitations remain explicit. Transport/authentication already in flight can delay a serialized Stop. A camera that ignores or rejects the advertised timeout cannot be guaranteed to stop after server power loss or a network partition. Such hardware needs device-specific qualification before a safety claim. Tests do not establish physical stopping distance or motor latency. Higher-latency connections may expire rather than continue a hold. Home and preset travel retain their existing destination semantics.

## Browser and security

See [browser intake](BROWSER.md), [security delta](SECURITY.md) and the [boot-chain assessment](BOOT.md). Current Chromium corrections have authenticated source provenance but no qualified binary. New shim and SQLite findings remain open. The five new Vim findings have candidate-specific exclusions, and the SSSD sudo finding has a supported-configuration exclusion. None is an owner risk acceptance.

## Consolidated successor and release route

1. Complete PTZ source review, Apple compilation/simulator checks and compatibility coordination. Keep the physical-appliance configuration unchanged.
2. Build Chromium separately from authenticated maintained sources with the trixie packaging adaptations. Record the complete source, patch, toolchain, dependency and licensing inputs. Verify reproducibility and all three matching browser/common/sandbox packages. Qualify sandboxing, Cage/Wayland, setup/recovery, camera metadata, redirects, CSP/navigation, MSE and WebRTC before changing OS locks.
3. Complete each remaining Debian/kernel/firmware/installer applicability row and all applicable corrections, including the newly added rows. Reconcile CodeQL on the final source. Keep FFmpeg attribution and relay-crash root cause separate from successful recovery.
4. Freeze one successor source commit and dependency lock. Build one replacement ISO and clearly marked disposable CI-test RAUC bundle. Do not overwrite revisions 23–26. Reuse source investigations where valid, but repeat artifact checks and affected upgrade/rollback, persistent-data, streaming, PTZ and browser tests against the successor's exact bytes.
5. Bind the ten proposed GRUB decisions and eight proposed exclusions to that successor. Obtain legitimate independent review under the existing verifier, then individual owner decisions and the protected OS security record. The existing verifier requires a distinct real reviewer, a matching reviewed head/draft digest, protected-main ancestry and seven-day freshness. A merged review requires separate merge authorization. No control was changed.
6. Complete protected VM evidence import/attestation and verify the exact signing inputs. Only then request official signing authorization. Rebind any changed official envelope, revalidate all gates, and obtain separate OS publication authorization. Production deployment remains separate.

Root-filesystem-only delivery remains technically separable but is not currently an approved alternative release schema. It preserves the existing ESP and boot mode; it cannot clear retained-loader vulnerabilities. Fresh-install unsigned EFI and SPL/module-signing limitations remain separate blockers. Secure Boot enablement has not been added as an upgrade prerequisite.

No final risk decision is requested at this checkpoint. Chromium qualification, substantive security review, mobile compatibility and successor artifact identity are still technical work. The protected independent review, risk decisions, merge, official signing, publication and deployment approvals are not interchangeable.

Sanitized text evidence uses LF line endings and removes trailing presentation whitespace. Original logs remain in the local intake directory named in BROWSER.md. SHA256SUMS covers the committed evidence bytes.
