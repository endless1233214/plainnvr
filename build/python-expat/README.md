# Docker 0.1.8 CPython and Expat gate

The Linux/amd64 build pins the official images `python:3.14.11-alpine3.24` and `golang:1.27.5-alpine3.24` by platform manifest digest in the Dockerfile. The Python preflight also uses the digest in `build/python-base.txt`. The Docker Official Images recipes and Docker Hub platform manifests were checked independently. Both go2rtc and tapoctl compile with Go 1.27.5 and local toolchain selection.

The separate `build/python-http` stage applies the reviewed Python 3.14
[CVE-2026-147483 backport](https://github.com/python/cpython/pull/163469) to
the exact 3.14.11 standard-library `http.client` file. Its original, patch and
patched hashes are checked before the corrected file enters the runtime; the
interpreter and the existing Expat extension are not rebuilt for this fix.

The official Python recipe uses the Python 3.14.11 source published December 8. Its SHA-256 is `700b6544c39dab58dcde2d9358e77a3408995aa1bf9fa6eb51105432fe4e6335`. The published Sigstore bundle verified as `hugo@python.org` with issuer `https://github.com/login/oauth`. Source review confirms the retained fixes for CVE-2026-115557, CVE-2026-114583, CVE-2026-103995 and CVE-2026-116566.

The checked-in standalone Expat inventory carries four independent corrections:

| Advisory | Evidence to verify in final source |
| --- | --- |
| CVE-2026-139881 | Verify the secure-entropy read correction and whether CPython compiles the affected standalone code path. |
| CVE-2026-137992 | Verify the upstream correction using the commit and patch digest in `patches.lock`. |
| CVE-2026-141595 | Verify the upstream correction using the commit and patch digest in `patches.lock`. |
| CVE-2026-141596 | Verify the upstream correction using the commit and patch digest in `patches.lock`. |

The authenticated CPython tarball bundles Expat 2.11.0 and lacks the reviewed fixes for CVE-2026-137992, CVE-2026-141595 and CVE-2026-141596. The standalone entropy source for CVE-2026-139881 is absent from the vendor tarball. The component build authenticates standalone Expat 2.11.0, verifies and applies all four locked patches, and runs the upstream test suite. It builds the ABI-matched CPython extension from the authenticated Python source using `--with-system-expat` and links it to the private library under `/usr/local/lib/plainnvr-expat`. The official CPython executable and libpython remain byte-identical.

The exact runtime review records the extension and library hashes. The final-image check imports pyexpat and ElementTree, checks the loaded library path and SHA-256 through `/proc/self/maps`, verifies general entity and character-width settings, and compares the shipped patch lock with the audited source inventory. It runs against the final image because both the original and corrected Expat identify as 2.11.0.

The qualification workflow inspects the exact saved Linux/amd64 image and runs binary-mode govulncheck against the same Go executables used by the container. Retain the image digest, binary hashes, application and media checks, exact-image Trivy report and independent component advisory review. Use only the new qualified image. The archived historical 0.1.8 image is excluded. Run ONVIF discovery and camera reconnect against disposable fixtures. Upgrade from the published image using copies of disposable database, configuration and recording volumes, then verify each survives using the candidate image.

## TrueNAS Community acceptance

Begin after the exact replacement Linux/amd64 OCI manifest has passed Docker security qualification and the owner has authorized isolated testing. Reuse that manifest and its reviewed OCI archive. Record its digest, config digest, source SHA, qualification receipt and binary hashes before provisioning TrueNAS.

1. Use a disposable Linux/amd64 TrueNAS Community Edition VM on a supported stable release. The current stable baseline is 25.10.8. At execution verify the supported release and installer checksum, then record the exact installed version. Use isolated virtual disks, a separate Apps pool and fixture network. Keep production endpoints and credentials out of the lab. [TrueNAS downloads](https://www.truenas.com/download/)
2. Use an exact copy of Community app 1.0.17, including app metadata, values, questions, rendered Compose template and its library version. Record the catalog commit and file hashes. The starting image is PlainNVR 0.1.7 at sha256:9acf708b9d668b7bee4087ab7bfa106ccac756fe10a36ae035bc83b2e7a2706b. Preserve the container-utils pin, volume mappings, port settings and permission checks. Use synthetic camera settings, a disposable administrator and playable fixture recordings. Capture a consistent app configuration and storage recovery point. [Generated Community 1.0.17](https://github.com/truenas/apps/tree/master/trains/community/plainnvr/1.0.17)
3. Upgrade the disposable app by changing only the image reference in the isolated catalog copy or another owner-authorized private mechanism. Use a digest-preserving OCI transfer to a lab registry if needed. Verify the private registry's Linux/amd64 manifest digest and the running container's resolved image and config against qualification. Stop on any digest drift.
4. Execute the acceptance matrix below. Save a sanitized before-and-after configuration diff, actual mount sources and ACLs, on-disk and playback digests, fixture evidence, rollback result and exact image identities. Repeat the storage and recovery cases once with host-path datasets and once with TrueNAS-managed ixVolumes. Test with UID/GID 568.
5. Have the owner review the TrueNAS evidence with the exact image and security qualification. Complete both reviews before requesting version publication.

| Check | Required evidence |
| --- | --- |
| Administrator, cameras and SQLite | Log in with the baseline fixture administrator. Compare camera and administrator settings with sensitive fields redacted. Run SQLite integrity_check on a consistent quiesced copy. |
| Existing and new recordings | Match baseline SHA-256 values, play back existing clips, create and play a new recording, and exercise a short retention policy against only lab data. |
| Storage and permissions | Map /data and /recordings to the intended persistent volumes. Verify both storage types, UID/GID 568, ACLs, existing access and write behavior after upgrade and restart. |
| Network and WebRTC | Verify the rendered bind modes and configured endpoints. Defaults are WebUI TCP 30452, RTSP 30453 with publication opt-in, and WebRTC 30454 over TCP and UDP. Verify successful media and ICE using advertised reachable candidates, including a TCP path with UDP restricted. |
| Camera and media paths | Discover synthetic ONVIF cameras and verify normal controls. Disconnect and reconnect the RTSP fixture, then verify live video, recording, playback and seeking. |
| Restart and rollback | Restart the app and recheck digest, settings, integrity and recording access. Exercise the supported disposable rollback or restore the matching app configuration and dataset snapshots as a pair. Verify the baseline image and original recordings after recovery. |

## Version publication and automated catalog update

1. After explicit owner approval, use #49's protected version publication to promote the exact qualified OCI manifest to 0.1.8. Check the registry's Linux/amd64 manifest digest and verify the published image by digest, including its bundled component identities.
2. Prepare a separate owner approval for latest promotion under #49. Confirm the version tag and the current latest digest as promotion inputs.
3. Let TrueNAS Renovate discover the versioned 0.1.8 image. Verify the proposed tag and digest. Once the automated catalog update merges, verify the source and generated catalog entries, record the assigned catalog version, and confirm the installed disposable app resolves to the approved manifest.
4. Use the existing Renovate path for routine image updates. Keep the catalog template and maintainer workflow intact. [TrueNAS Renovate PR #6823](https://github.com/truenas/apps/pull/6823) · [PlainNVR release controls #49](https://github.com/endless1233214/plainnvr/pull/49)
