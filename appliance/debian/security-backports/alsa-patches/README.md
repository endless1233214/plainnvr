# ALSA security backport scope

Build exact Debian 1.2.14-1+deb13u1 source with its existing rules, ABI and features.
Source/patch/postimage locks are mandatory. All packages are unsigned; these are
qualification outputs, not released packages. Active OS package locks are separate.

CVE-2026-56109 and CVE-2026-90781 use upstream patches referenced by Debian.
The latter's modern numid-loop predecessor is not applicable to 1.2.14's atoi path.
The PCM patch composes authenticated Debian 1.2.16.1-3 parts1/2/5, preserving valid
sparse mappings and cleanup. It retains older formatting in one cosmetic hunk.
Part1 imposes the upstream 1024-channel route limit. Broader new relative-path API
parts3/4 are outside this backport; no ABI symbol additions or feature removals.
Topology CVE-2026-96674 remains excluded only for current absent-component scopes;
do not distribute libatopology from these outputs as fixed for that advisory.

See ALSA-APPLICABILITY.md and alsa-pcm-backport-review.json in the release evidence.
Reproducible recipe/input identities do not assert a completed independent
byte-for-byte second build. Qualification must inspect actual packages and verify
ordinary null, route and sparse multi PCM configurations without physical devices.
