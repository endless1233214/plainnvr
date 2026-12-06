# Qualified Docker publication

Normal pushes, merges, pull requests and manual CI runs only build and test. Registry writes belong to the separate owner-dispatched release workflow.

## Repository settings

- Protect the default branch with reviewed PRs. Include both workflow files and `build/release/` in that protection.
- Create environments `plainnvr-docker-publish-version` and `plainnvr-docker-promote-latest`. Set the repository owner as sole required reviewer. Allow self-review for the owner dispatcher, disable administrator bypass, and select exactly the default branch with no tag rules.
- Confirm the default branch contains the build-only workflow before integrating a PR that advances `VERSION`. Restrict registry write access to the release workflow and approved administrators. The two operations are serialized.

## Version publication

Review the advisory status, source, qualification run and native artifact hashes. Dispatch `publish-version` with the exact version, source SHA, native PR run ID, original artifact ID, original ZIP digest and Linux/amd64 OCI manifest digest. Approve the publication environment only after reviewing the validation summary. The job verifies the artifact and copies the specific manifest with `skopeo --preserve-digests`. An existing version tag with a different digest blocks the operation.

The qualification ZIP is also preserved off Actions. The current automated path requires a live original Actions artifact. If it expires before approval, preserve the original run and ZIP hashes and review a trusted restore path for the identical ZIP before dispatch. The NAS copy retains all input bytes for that review.

## Latest promotion

Review the immutable version tag in the registry. Use a new dispatch with operation `promote-latest`, the same version, source and manifest, and the current `latest` digest. Approve the separate promotion environment. The job requires the immutable version to match the requested manifest and stops if `latest` changed since dispatch.