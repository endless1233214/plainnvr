# Official Chromium .159 disposable runtime qualification

The authenticated Debian trixie-security tuple
`156.0.8078.159-1~deb13u1` was installed together in a new disposable overlay of
the preserved revision 26 clean VM. Package/source provenance and exact package
hashes are in `browser-official-inspection.json` and
`browser-official-source-binding.json`. Frozen backing images were mounted
read-only; no production appliance or physical camera was contacted.

Actual installed browser SHA-256:
`f1095b76c1ccb0e86021b751d456295a130683c273bc48819021c454fc79d55d`.
Sandbox helper SHA-256:
`df25de1a557f1d038387c6ac8d1937490074121b59c809af07a50a7ba382e336`.
The helper retained root ownership and mode 04755. Cage/Wayland launched the
browser as the unprivileged kiosk user. Renderer processes reported seccomp mode
2 and NoNewPrivs=1; neither sandbox-disabling flag was present.

## Completed checks

* Actual UI authentication, dashboard and focused live view.
* MSE decoded video/clock progression, and WebRTC inbound-byte and decoded-frame
  progression. These were separate modes, not a fallback mistaken for WebRTC.
* Authenticated recorded MP4 playback and seeking.
* Managed external HTTPS and arbitrary local-file navigation denial; CSP denied
  injected inline script. Camera metadata containing markup rendered as text.
* First-boot administrator form and authenticated storage form rendering and
  selection. No formatting or storage apply occurred. Temporary setup state was
  restored and its original completion marker verified.
* Recovery and diagnostic local pages with the backend stopped, followed by
  automatic return to the dashboard when the backend resumed.
* Forced compositor termination followed by systemd kiosk restart, with the same
  backend/recorder PIDs and recording segment count increasing from 65 to 66.
* A 35-second synthetic source interruption followed by automatic MSE recovery
  and resumed recording after the publisher returned.

The first interruption attempt did not restore the synthetic publisher: its
RTSP connection expired and FFmpeg exited on resume. That failed harness result
is retained separately. The fixture was corrected to restart its publisher;
the application/relay were not modified to obtain the passing result. The pass
does not establish resolution of the separate intermittent go2rtc crash.

The six media/policy checks are in `browser-159-media-policy.json`; adjacent
metadata, setup, recovery and interruption JSON records preserve their scope.
Temporary CDP instrumentation bound only to VM loopback and was accessed through
an SSH tunnel. It was removed after testing. `browser-default-restored.log`
records the normal kiosk restart, unchanged policy/binary hashes and sandbox
checks. The earlier media harness hung only while closing its temporary page;
all six assertions had completed. Bounded CDP cleanup preserved the main page.

These are component checks on the exact official browser packages with revision
26's existing application bytes. They do not qualify a successor ISO/RAUC bundle,
updated PTZ bytes, physical GPU/camera behavior or browser byte reproducibility.
The separately running local source build was not restarted or treated as an
identical reproduction of the official packages. Protected review and final
artifact qualification remain independent requirements.
