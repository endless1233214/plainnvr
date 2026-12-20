# Browser options for revision 26

**Hold all four findings.** The normal graphical interface stays enabled. On December 17 the 15:43:49 UTC trixie-security index and the stable, updates and backports checks did not supply a newer supported Debian package. The later 16:56:29 UTC security index still selected .149. The source check below is separate from the locked binary in this build. The existing [isolation tests](README.md) reduce navigation exposure. They cannot exclude compromised local content, DOM processing, camera-derived data or browser bugs.

## Supported branch investigation

The [desktop announcement](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_01009249016.html) and CNA records identify the issues. Follow the issue IDs through the M156 branch even when the release announcement refers to M159. [Tag 156.0.8078.149](https://chromium.googlesource.com/chromium/src/+/refs/tags/156.0.8078.149) is branch position 2633. The Debian 156.0.8078.149-1~deb13u1 patch set showed no matching issue or target-file correction.

| Advisory | Issue | M156 change |
|---|---|---|
| CVE-2026-147895 | 576850257 | [ResourceFetcher snapshot](https://chromium-review.googlesource.com/c/chromium/src/+/8828548) at 2645 |
| CVE-2026-147986 | 575200203 | [Slot and shadow-root style invalidation](https://chromium-review.googlesource.com/c/chromium/src/+/8796813) at 2730 |
| CVE-2026-148009 | 576136338 | Same 2730 change |
| CVE-2026-148081 | 577332970 | Same 2730 change |

Verify the Debian archive signature and Sources.xz SHA-256 `0933d9704ca813caea3d0dfdaee159f1f4f4a445aa07cc9bdbb9f1ca194b84b7`. Verify the dsc, orig and Debian archive against that index in order.

```
1350b1e65c1909034bd45e22c3dcf6096528b8af5376e48e97135fa4ada4c6ac
320606ae0427bd0dc670a59125520aa3b7fb85716899797b66993454d6fa2942
817e456ca4235c1640aaa4d9d0d6df5eba7ea1afb4f2e30d6b0a6e43713b589a
```

In a scratch extraction, applying production hunks from the two changes alone left four DOM and slot files different from upstream. The following sequence applied cleanly to the extracted production files. Reproduce using the merged Gerrit revisions in order, checking each patch with git apply --check before applying. Exclude test files only for this source comparison.

```
8828548  89c848e642de8806a0c29b7e36df7fbe33503cb7
8916327  912ca7ff1f04a7f77d248c091750be6da83429b5
8902906  e38831cfb0337e942c41b0edffa8ff04439fee1a
8938645  086ece91ce97965db6ae6c41147ae6b350baf106
8955340  4d5e5d1c1b7298ab8076dc5459e90ed7c910e16b
8796813  ea9a01ccab4a3cc35b7e18b5208b4a35873adc0a
```

All 12 resulting files matched the last patch's abbreviated Git object ID for that file. All six original targets matched the upstream postimages byte for byte. This checks source composition only. It does not establish minimality, completeness of branch dependencies or authenticated binary provenance. Prefer a Debian security update. A project backport needs independent review of all prerequisite and test changes, full Debian patch stack, clean reproducible package builds, locked sandbox/common/browser packages, upstream Blink and loader tests, Cage, recovery, setup, MSE, WebRTC, navigation and update regression coverage, plus ongoing security maintenance. Do not promote scratch sources or silently replace this candidate.

## Alternatives

* The [Google Linux repository](https://www.google.com/linuxrepositories/) InRelease verified under primary fingerprint `EB4C1BFD4F042F6DDDCCEC917721F63BD38B4796`. The indexed amd64 google-chrome-stable 159.0.8154.107-1 deb verified at `eba0cc859cf5a41516fc74caffcfda5630da3a44cb89742500fd172424685fb2`. A simulated install with Debian fonts-liberation 1:2.1.5-3 required two additions and zero removals. No package was installed. The deb contains cron and repository/key setup logic. Redistribution rights are unverified. Require licensing clearance, coverage of the four fixes and newer advisories, an authenticated immutable intake, no independent package updates or new guest trust anchors, policy path and launcher migration, sandbox checks and complete kiosk qualification. Dependency resolution alone is insufficient.
* Simulated removal of the three Chromium packages left the remaining packages installed. A headless variant would lose local setup, diagnostics, recovery and camera display. It needs a separately identified product, a secure remote access preflight and recovery path, service and tool restart changes, revised lock assertions and variant-aware discovery. The updater selects strictly newer versions. Shipping headless 0.2.4 could strand users wanting graphical 0.2.4. Disabling autostart leaves browser code present. No headless variant or automatic fallback is proposed for this build.
