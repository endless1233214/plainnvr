# Curl correction preparation

The six custom-remote hold entries now have an independently agent-reviewed production backport against exact Debian 8.14.1-2+deb13u7. See [the recipe and adaptation record](../../../appliance/debian/security-backports/curl-patches/README.md), `curl-backport-review.json`, `curl-upstream-correction-intake.json` and `curl-vendor-patch-compatibility.json`.

The patch is `4dcccd1d0a889d90951d53a5099882762932810cb600a5f1c623e3e3d8ea10eb`. A fresh fuzz-zero application reproduces all 19 recorded postimages. The first build recipe was captured before execution at `c4847c31d024ca196c4b9b047829ee94a7e5e6479adb228b41da2756eca7fc6e` and copied into the isolated builder. Build/qualification results are recorded separately when complete; this record does not claim package success.

Current vendor reference: [Ubuntu resolute security curl source](https://launchpad.net/ubuntu/+source/curl/8.18.0-1ubuntu2.9), authenticated through its signed InRelease/Sources index. [Rock-solid curl](https://rock-solid.curl.dev/) maintenance releases are customer-only; the 8.14.4 notation in upstream advisories must not be mistaken for a freely downloadable maintained package. The public upstream fixes and authenticated Ubuntu adaptations supply the implemented route instead.

No baseline row, exclusion scope, risk decision, official signer or protected approval was changed. The recipe is a local Debian backport; it does not adopt Ubuntu packages or classify unrelated curl findings as fixed.
