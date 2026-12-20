# Chromium correction intake

On December 19, Debian InRelease signatures verified with the previously established archive keyring. Release dates and Valid-Until were checked, then compressed index sizes and SHA-256 values were matched to the signed records.

| Index | SHA-256 |
|---|---|
| trixie-security main amd64 Packages.xz | `8239a8f862b79cc034eeae947d39b69c2de51f44492df5b976b98e4979cde439` |
| sid main Sources.xz | `edffbaa4c33ec4f8dd861d897a7a1829ee8ded6df248aa536508b3fdcfbd082a` |

The supported trixie-security binaries remain `156.0.8078.149-1~deb13u1`. The [Debian tracker](https://security-tracker.debian.org/tracker/source-package/chromium) now lists 18 open trixie issues, plus the existing Windows-only issue. The prior four-issue review alone is insufficient.

The signed sid source index includes `156.0.8078.159-1`. All four source archives were downloaded, size-checked and SHA-256-verified against that index.

| Input | SHA-256 |
|---|---|
| dsc | `a115a47dd16028dcceee88dffc2ba53e247f99970b64b4ba23909d823432dc4c` |
| orig.tar.xz | `669e554c97fea3caa129f78bc327971594884e7d50f172d41cca39e6532ce4d6` |
| orig-pre-gen.tar.xz | `ded612f277703cb9433bcfa429119e9fb8e4def29d0797c7b586fb3ee135a90f` |
| debian.tar.xz | `5efbfdaf56ec5f6d420bfc6d8573983b22d7e3ed79ee16ec49e5ea8426bf9886` |

The authenticated changelog declares corrections for all 18 open Chromium advisory IDs. This is maintained-source coverage evidence, not binary qualification. Five of the six previously inspected upstream target files match `.159` byte-for-byte. ResourceFetcher differs by renaming the request-initiation guard and adding the same guard in another initiation path. Its prior correction is retained in the inspected source. Twelve target files were extracted for review. The adjacent comparison JSON distinguishes prior upstream postimages from older partial-application hashes; the latter are not the final patch-sequence authority.

Compared with trixie `.149` packaging, sid control uses normal Rust instead of rustc-web, requires newer TypeScript and adds esbuild-wasm/tsx. The rules add `toolchain_supports_rust_thin_lto=false`. The patch series differs only in commented-out entries. Complete file comparison found eight changed packaging files, including four inactive patch files; active patch contents are unchanged.

An isolated trixie dependency simulation resolved 737 additions and six upgrades without removals. A separate disposable 120 GiB scratch filesystem and resource-limited container were then prepared. Authenticated dependencies are installed, the container network is disconnected, and the complete Debian source patch stack applied. GN bootstrap (216 steps) and configuration passed. The main compile has begun with Debian clang 22.1.8 and four jobs (58,409 scheduled build steps). No browser binary is yet qualified.

The local package version is `156.0.8078.159-1~deb13u1~plainnvr1`. Debian version comparison verified it is greater than installed trixie `.149` and lower than a future official trixie `.159`. The intentional backport version decrease relative to sid was acknowledged to dch. Package signing is disabled. The builder lacks the uploader key for the dsc inline signature; source authentication uses the separately verified Debian InRelease, Sources.xz and source-archive SHA-256 chain. No source authenticity gate was waived.

Prefer a maintained trixie-security `.159` package when available. The fallback being tested is a clearly identified trixie rebuild of the complete authenticated `.159` source with reviewed stable packaging adaptations. Do not install sid binaries or add sid as an appliance repository. Preserve Debian copyright/third-party notices, original and generated-source archives, build inputs and corresponding source delivery. Keep browser/common/sandbox versions and hashes coupled. A project package needs an ongoing maintenance and rebase procedure.

Remaining blockers are completion of the compatible build, reproducibility evidence, updated advisory reconciliation and separate browser qualification. Test sandboxing, Cage/Wayland, setup/recovery, camera metadata, redirects, CSP/navigation, MSE and WebRTC before integration. No browser lock, graphical service, navigation restriction or frozen OS candidate changed. Intake, build scripts, dependency inventory, packaging diffs and live build logs are at `D:/PlainNVR-024-release-completion-2026-12-19`. The disposable filesystem is at `C:/Users/Zack/.codex/qualification/plainnvr-chromium159-build-20261219/build.ext4`.
