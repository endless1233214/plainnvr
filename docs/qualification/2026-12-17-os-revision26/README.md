# PlainNVR OS 0.2.4 revision 26

**Release held.** This is a disposable qualification build. The remaining Chromium, component, boot and independent review holds prevent clearance. [Revision 25](../2026-12-17-os-revision25/README.md) and earlier work remain frozen. No owner risk decision, trusted VM attestation or official signing is recorded.

| Input or output | Git commit or SHA-256 |
|---|---|
| Source | `bef1166b971c6efe884436effaed06125235b0eb` |
| LF Git archive | `263f6ce124c57ed2339818472ccc06109c92d1d9467f111826c9720fe8bc6243` |
| Installer 26 amd64 hybrid ISO | `eb64f7226241eedf0bac6669f6a13c12b414922c5a7086f9040227ce05b83465` |
| Disposable CI verity bundle | `28065f47c1d14c3d332fc0bc33c3fbbc85509fba8791f12c9784bd3658d27d55` |
| Root archive | `81b858404c82fce1951cae3590ed62d170039eb02cbfd9544552338f4bd2472a` |
| CI public certificate | `e99d68aa1dc729d6ce5ac661b5b5f1a399284fdf6b9e8d6a0576adab2b0dd384` |

Read the [candidate tests](RESULTS.md), [Debian review](DEBIAN.md), [Chromium alternatives](BROWSER.md), [upgrade boundary](ROOT-ONLY.md), [GRUB proposals](GRUB-OWNER-DECISION-DRAFT.md) and [independent review procedure](REVIEW.md). No production hardware or official keys were used. The first builder setup lacked the file utility and stopped before bootstrap. One completed ISO and one CI envelope were produced. The normal kiosk stays enabled. No source-only browser changes have been included.

## Pre-build package and advisory comparison

On 17 December 2026 the trixie, trixie-security, trixie-updates and trixie-backports InRelease signatures verified using Debian archive keyrings. Each main, contrib, non-free and non-free-firmware amd64 Packages.xz was fetched by its signed SHA-256 and verified. The 12:38:26 UTC security index was `70f45af4610a07b7bfa268dfcaf8fea85248a30e9ac9fb57201e5c9a4a6b9fad`. Comparison of the live root, installed and offline binary names to stable, security and updates found two newer packages. No Chromium replacement in updates or backports. Recheck before freezing.

* [Samba](https://security-tracker.debian.org/tracker/source-package/samba) 2:4.22.11+dfsg-0+deb13u3 supersedes u2. The signed-index digests are now in [the component lock](../../../appliance/installer/security-packages.lock). Supply both verified amd64 debs to the component directory. Staging, installation in a throwaway factory-root overlay, dpkg audit and the complete root lock check passed. Verify the installed root, offline copies and extracted RAUC payload on new media.
* Both libtalloc2 and libwbclient0 are dependencies of cifs-utils. CVE-2026-151236 concerns allocation counts passed by callers. Update both libraries and check the client rather than inferring all 18 Samba fixes affect the appliance. The five additional open Samba advisories require absent server roles listed in the table. No smbd, nmbd, AD DC, DNS RPC server or SAMR server package was found. Retest disposable SMB storage before release.
* The [Debian tracker](https://security-tracker.debian.org/tracker/data/json) snapshot SHA-256 is `b1c810a4989429dff89bfc15de67e84c2dca52f93a77ce714c87d3a67121554c`. The refreshed five-scope join SHA-256 is `4634132ad88003fed92207b3e48c93a509f667eab8e52f7ac03799be54a1c905`. The [scope table](debian-scope.tsv) groups 3,193 matches into 1,284 distinct source/advisory pairs. The 36 below-fix rows are the same 18 Samba advisories in two roots. No tracker urgency high or medium appeared. Unassigned urgency cannot justify exclusion.
* Scope columns reflect source joins. Include linux-signed-amd64 6.12.122+1 in all five scopes for Linux 6.12.122 review, including both installer kernels. Do not infer absence from the different source name. The ksmbd blacklist remains required. The Tesla 535 package is GSP firmware only. Check firmware applicability separately. Remaining reviews include 561 general component pairs, 372 kernel pairs, 15 firmware or unspecified NVIDIA pairs, eight cryptsetup pairs, the Avahi client and the undetermined Android report. These counts represent screening work. They do not establish exploitability. Backport references apply only when package and feature coverage match the [prior ledger](../2026-12-17-os-revision25/required-review.tsv).
* The eight new cryptsetup matches are offline only. Verify optional installer and recovery use with encrypted media. The offline wide-dhcpv6 udeb contains dhcp6c only. CVE-2026-154831 targets dhcp6relay. No OpenJPIP server package was present for CVE-2026-147812. No active pam_namespace line in factory PAM configuration was found for CVE-2025-8941. Confirm both on the final installation. Android 11 CVE-2020-0347 remains undetermined for Debian.
* CFITSIO is pulled by libindidriver1. No supported FITS input was identified. librtmp is pulled through libcurl by RAUC and CFITSIO. The update manager restricts release URLs and redirects to HTTPS on approved hosts and stages local bundles. The exclusions concern those specific consumers only. Reopen for new schemes, arbitrary files or new services. Retain the [libXtst client assessment](../2026-12-17-os-revision25/README.md) only for unchanged optional installer clients.

## Additional scope checks

* Only libavahi-client3 and common packages, libcups2t64 and libldap2 were observed from their respective sources. Separate daemon, scheduler, backend, notifier and slapd paths from the installed client code. CVE-2026-145353 still requires local D-Bus client assessment. Never infer client safety from an absent daemon.
* Twenty kernel findings concern non-amd64 architecture code. Eleven ksmbd server findings depend on preserving the blacklist across every boot path. The kernel has SMB_SERVER as a module. Client-side CIFS remains a separate review. Verify all revised menus, installed command lines and recovery boots.
* Of 83 NVIDIA source matches, 68 identify an absent driver component or Windows path. Check six firmware entries (CVE-2026-47526, 47527, 47528, 47538, 47546, 47547) and secure microcontroller CVE-2026-47518 against the actual GSP payload. Eight descriptions lack sufficient component detail. Do not infer absence based on VM hardware.
* The upstream version comparisons use actual OpenSSH 10.6p2, Xwayland 24.1.15 and Expat 2.11.0. The indicated fixed-source baselines are comparison aids. Verify downstream patch inclusion and [the component recipes](../../../appliance/debian/security-backports/README.md) rather than treating unstable as an authorized package source. For CVE-2026-137951, XML_GetFeatureList reported sizeof(XML_Char) and sizeof(XML_LChar) equal to one with no XML_UNICODE entry in both the runtime library and extracted installer libexpat1-udeb (SHA-256 `a5d3184b94cd885c0311e01a63c99502ad885bd9946de326129e1b8142f26bea`). The required wide-character build is absent. No Docker decision is used.

## Browser, SQLite and storage

[Chromium](https://security-tracker.debian.org/tracker/source-package/chromium) remains 156.0.8078.149-1~deb13u1. CVE-2026-147895, CVE-2026-147986, CVE-2026-148009 and CVE-2026-148081 are **open**. The [managed URL policy](https://support.google.com/chrome/a/answer/7532419?hl=en) blocks navigation by default with exceptions for numeric loopback setup and dashboard and the two startup file paths. Filters can match path prefixes. The kiosk can no longer follow LAN interface links. Addresses remain available to other devices. No change to remote clients, boot configuration or browser sandbox flags.

Tested policy SHA-256 `5736a7bf7691c0c9b334d85675d62d4723ed57c21c30713508fb4a1dee65a5a8` with the package overlay above. The read-only source was mounted with journal replay disabled. A disposable network, process and mount namespace had no external uplink. The unprivileged kiosk ran the packaged Chromium through Cage with a virtual Wayland output and software renderer. A separate headless Chromium pass also succeeded.

| Check | Observed on virtual Wayland |
|---|---|
| Recovery and diagnostics | Packaged recovery rendered. Fixture diagnostics downloaded exact test text. |
| Local services | Packaged account setup and dashboard HTML loaded with fixture responses. |
| Navigation | Administrator block for unrelated local file, wrong port, alternate loopback address, external HTTPS, misleading userinfo and off-port redirect. No request reached the blocked child-frame listener. |
| WebRTC | Two browser peers connected and displayed synthetic 300-pixel video with advancing time. |
| Camera | Synthetic 320×240 H.264 RTSP publisher, packaged go2rtc, fixture WebSocket proxy and packaged PlainNVR player displayed advancing MSE video. |
| Evidence | Wayland log SHA-256 `19bd8dbd641dfd25c741be7484c04073decf6a2c2cb6f8b2c38848a1b8129a23`. Headless log `d48159f6e3f612437f2ab4ce29141d10e069e09c3e1096f01779d4ee3af59a47`. |

Earlier fixture attempts lacked a multicast-capable interface or attempted publication before the relay listened. The final tests used an isolated virtual pair and waited for the RTSP listener. Remote debugging existed only in that namespace. No physical GPU, real account provisioning, complete authenticated backend or external ICE service was exercised here. The browser policy does not control all subresource, same-origin HTML or media paths. Do not use it to clear affected code. Verify popup, blob/download, external resource and same-origin controls before relying on any exclusion. Do not impose a blanket network block that breaks ICE. Prefer a supported authenticated correction.

### Additional kiosk boundary test

With URL filtering alone, a popup attempt made no off-port request, but an image load and fetch both reached a second synthetic HTTP listener. The baseline log SHA-256 is `48bb3f2cb4c1c1771c73c413f7f92adec85cbc80fcb55d6314e10e0642877fac`.

The native service now opts in to a separate content security policy for requests from loopback to the exact dashboard host. It defaults to denying resources, pins the two bundled inline script bodies by hash, allows local scripts, styles, images, media, the local WebSocket and required blob uses, and disables MIME sniffing. Network clients and default container configuration retain their previous response headers. Kiosk navigation and setup keep their separate policies.

The virtual Wayland fixture served the exact additional header values from the code on the test dashboard and login responses. The second listener recorded zero requests for the iframe, popup, image and fetch checks. Login script and theme initialization, local setup and recovery, synthetic log and blob downloads, 320-pixel MSE playback and advancing 300-pixel WebRTC video all passed. The final log SHA-256 is `ce110284cf31688523da09545f955ad9696852e5cf720180437659c0a6951e9c`. Three unit tests cover the actual header selection, hashes and navigation settings. Nineteen existing security tests passed. Confirm the systemd service, authenticated routes and live response headers on final media. The fixture did not capture every browser request or qualify resistance to a compromised allowed origin. Keep the four affected Chromium rows open.

### SQLite and storage

All 18 sqlite3 IDs still match the [OS-specific input assessment](../2026-12-17-os-revision25/SECURITY.md#sqlite-across-the-os). The two Samba library updates leave the reviewed application SQL unchanged. The browser probe returned undefined for window.openDatabase. This only checks the web binding. Embedded browser code remains outside the system library version claim. Treat these as supported-input exclusions with vulnerable features present. Preserve the trusted-backup boundary. Recheck final consumers, extensions and profile handling.

[Python analysis](https://github.com/endless1233214/plainnvr/actions/runs/50067193055/job/154352933254) passed. GitHub reported #24–28 fixed on the PR after explicit mount-boundary validation and use of checked leaves for the walk and handoff. No dismissal. The new tests reject malformed components before partial creation and reject a sibling prefix even when form validation is mocked out. All 17 setup tests passed. No-follow directory descriptors and post-walk identity checks remain required. Concurrent hostile mounts or administrator moves remain outside trusted provisioning.

## Release sequence

Resolve the remaining supported-path findings and recheck the signed upstream package indexes. A runtime correction requires a new artifact identity. Preserve this set and transfer only unaffected evidence. Follow [review preparation](REVIEW.md) and [the protected gate sequence](../2026-12-17-os-revision25/RELEASE-GATES.md) with the final source and hashes. The [local evidence map](attestation-inputs.json) cannot stand in for an authorized VM attestation.
