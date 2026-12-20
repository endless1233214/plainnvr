# Executed source corrections after checkpoint 80327e0

This supplements the earlier frozen reports. It is source and component evidence,
not a successor OS artifact or release approval. Revisions 23–26 remain preserved.

## PTZ and ONVIF

* Lease/home/preset requests cannot cancel a pending legacy pulse's Stop timer.
* Stop follows the captured ONVIF camera and driver even after PTZ is disabled or
  configuration selects another driver. New-driver movement is rejected until
  captured control stops successfully. Automatic/uncertain-delivery Stop stays
  visibly pending throughout I/O; failed Stop remains latched.
* ONVIF refuses redirects before and after HTTP authentication. Cancellation and
  expiry are checked on each authentication attempt and again after TCP/TLS
  connection establishment, immediately before header/body writes. Ordinary
  urllib authentication and TLS behavior are retained.
* Web failed-Stop recovery retains the original camera and offers a labelled
  explicit retry. Selection changes cannot redirect that retry. The iPhone
  source carries the same captured-target recovery and cancellation behavior.

The full application Python suite ran 127 tests: 126 passed and one filesystem
permission case skipped because the runner was root. That exact skipped case
passed separately as the unprivileged WSL user. The saved 17 Node/UI tests passed.
The subsequent real Edge run passed 12 synthetic event cases (13 movement/13 Stop
requests); this result is a tool receipt, not the older saved eleven-case browser
log. All requests in that browser run were intercepted. No physical camera was
operated, and the reported physical overtravel defect is not hardware-qualified.

Independent transport review also checked socket closure after cancellation
before any request bytes and between headers/body. Nineteen ONVIF tests passed.
The reviewer did not find a blocking defect in the guarded byte-payload path;
this does not establish physical-device timeout compliance or HTTPS camera
interoperability. Cancellation cannot recall bytes already delivered. Device
timeout and the backend Stop remain complementary safeguards.

The owner's previously approved legacy behavior remains **unleased 80–300 ms
pulses**, without inferred hold renewal. No new compatibility decision is recorded.
Restoring sustained iPhone holds remains a companion correction; App Store
distribution is not an automatic OS prerequisite under that existing decision.

## Browser, EFI and security evidence

The supported official Chromium/common/sandbox `.159` tuple passed authenticated
source/package intake, independent inspection and disposable graphical/media
checks. Its exact hashes now replace `.149` in the successor source package lock;
the existing stage verifier passed. See `BROWSER-159-RUNTIME.md` and
`BROWSER-SQLITE-BUILDINFO.md` for the actual checks and remaining reproducibility
evidence limits. The original isolated source build continues unchanged.

`EFI-CORRECTION.md` records the signed vendor-image install/repair correction and
mocked failure-state tests. Actual successor installation/repair and Secure Boot
qualification remain required; no firmware trust changes were made.

GitHub's fresh branch-instance read still reports CodeQL #24–#28 fixed on
`refs/pull/83/head`; the default-branch alerts remain separate. No alert was
dismissed. These remote instances predate the current local changes, which need
their own CI analysis. Exact instance records are preserved alongside this file.

The scoped security supplements preserve individual exclusions and unresolved
findings. Prepared unsigned kernel objects and source patches do not establish
release readiness or vendor boot trust. An independently reviewed source change
is not the distinct real GitHub approval required by the protected GRUB process.
No owner risk acceptance, protected attestation, official signing or publication
is asserted here.
