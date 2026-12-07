# Qualified Docker publication

The build-only workflow `docker-qualification-ci.yml` tests the Docker image. The owner-dispatched release workflow copies the qualified Linux/amd64 manifest by digest and does not rebuild it.

## Repository settings

- Protect the default branch with reviewed PRs for both workflows and `build/release/`, including restoration receipts. Integrate the exact qualified source through a history-preserving merge, or qualify a source commit already in the protected history. The workflow requires the dispatch commit to remain the current protected head through approval.
- Disable the historical `.github/workflows/docker-image.yml` by its repository workflow ID, `268032432`, using `gh workflow disable 268032432`. Verify its API state is `disabled_manually` and review any queued, waiting or active runs before enabling publication. This is a repository-level control, including references to old commits. Keep the old workflow disabled.
- Create environments `plainnvr-docker-publish-version` and `plainnvr-docker-promote-latest`. Assign the repository owner as sole required reviewer, allow owner self-review, disable administrator bypass, and allow only the default branch. Give package write access to the approved release job. Version publication and latest promotion are serialized.

## Version publication

Review the advisory status, source, qualification run and native artifact hashes. Dispatch `publish-version` with the version, source SHA, native PR run ID, original Actions artifact ID, original ZIP digest, and Linux/amd64 OCI manifest digest. Review the validation summary and approve the publication environment. The job checks the exact native run and copies the qualified manifest with `skopeo --preserve-digests`. A different digest at the requested version blocks the operation.

### Restore an expired Actions artifact

1. While the original artifact is available, preserve its ZIP byte for byte. Capture the Actions API workflow, run, exact successful attempt's jobs, and original artifact responses in one UTF-8 JSON file named `qualification-metadata.json` with keys `workflow`, `run`, `jobs`, and `artifact`. Retain the captured original artifact digest and identity. Verify SHA-256 of both preserved files.
2. Review the original run, checks, metadata, and checksums. Approve a receipt through a protected-branch PR at `build/release/docker-receipts/<manifest hex>.json`. Its fields are `version`, `source`, `manifest_digest`, `run_id`, `artifact_id`, `archive_digest`, and `metadata_digest`. Use string values and include the `sha256:` prefix for digests. Approval of a receipt establishes provenance. Release approval is still required.
3. Stage only the exact NAS ZIP as `archive.zip` and the original `qualification-metadata.json` at the root of an Actions artifact in a separate owner-controlled private repository. Use an owner-controlled transfer from the NAS and a private workflow that uploads both files. The public PlainNVR workflow has no access to the NAS. Set `PLAINNVR_RESTORE_REPOSITORY` and the fine-grained `PLAINNVR_RESTORE_READ_TOKEN` only in the version publication approval environment. Scope the token to read-only Actions access to the private repository.
4. Dispatch version publication with the same original inputs and the private transfer artifact ID. After publication approval, the job checks the transfer artifact's digest, verifies both files against the protected receipt, checks the original run using the preserved metadata, and validates every selected OCI blob. Missing receipts, changed bytes and wrong run, job or artifact identities fail closed. A new private transfer can be staged later using the same receipt and NAS bytes.

## Latest promotion

Review the immutable published version tag. Dispatch `promote-latest` separately with the same version, source and manifest, plus the current `latest` digest. Approve the promotion environment. The job requires the version tag to match the requested manifest and stops if `latest` changed since dispatch.

## Current security evidence

Store the owner-reviewed evidence record under `build/release/security-reviews/<Docker manifest digest without the sha256 prefix>.json`. Use the exact source SHA, release version, product, artifact digest(s), owner login, timezone-aware reviewed_at, evidence_ref, evidence_sha256, checks and findings. The record is reviewed as part of protected release history. The workflow rejects records older than seven days, duplicate advisory IDs, missing product coverage, changed artifact bytes, and confirmed applicable findings with no fix. Retain advisory IDs with their evidence even when fixed or shown inapplicable. For each genuinely unresolved advisory, retain status owner-accepted-unresolved only after explicit owner acceptance and include the accepted_by login and concrete mitigation. FFmpeg CVE-2025-25468 needs a disposition even when external attribution is inconclusive. Consult build/release/verify-security-review.py for the exact field names and supported checks.
