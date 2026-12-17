# Preparing independent review as a sole maintainer

No owner decision or independent approval has been recorded. [The worksheet](decision-workbook.json) carries exposure hypotheses from [revision 25](../2026-12-17-os-revision25/GRUB-OWNER-DECISION-DRAFT.md). The original template is unbound. The [candidate worksheet](candidate-workbook.json) identifies the test artifact set and draft digest. Confirmations and decisions remain unset. Keep it outside the protected decisions directory.

## Independent routes

1. Arrange a standing peer review with another appliance or Debian maintainer who understands GRUB, UEFI, RAUC and media custody. Use their own established GitHub account. Rotate a second qualified peer for availability.
2. Commission a reviewer for each release, with a written scope, independence disclosure, reproducible evidence and a requirement to report failures. Payment must not depend on approval.
3. Arrange reciprocal review with another project. Reviewers must exercise independent judgment, have no authorship of the decision under review and owe no reciprocal approval. If no suitable human is available, hold affected releases and pursue a supported signed correction.

The repository is public. [GitHub permits read-access reviews](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests/about-pull-request-reviews). Start with public sanitized evidence and no privileged access. Verify that GitHub actually recorded an APPROVED review and that all branch protections independently pass. Do not grant access to secrets, signing hosts, production or release environments for this review. A comment, offline opinion, AI inspection, alternate owner login or bot cannot substitute for the independent human review. No reviewer was contacted.

## What to review

* Authenticate upstream and Debian status anew. Compare installer EFI binaries, generated installed loaders, embedded readers and boot configuration with the exact candidate. Distinguish unchanged ESP loaders during a root-only upgrade from unsigned fresh-install loaders. Do not change existing Secure Boot settings. Preserve the separate SPL/ZFS trust limitation.
* Verify the ten proposed conditional entries individually. For each, hold for a signed correction or consider a new explicit affected-and-unpatched decision with the exposure, controls, residual risk and reopening conditions in the worksheet. Confirm the eight proposed exclusions independently. Reopen any failed exclusion. A corrected or newly affected loader changes the decision set.
* For [CVE-2025-25468](https://github.com/CVEProject/cvelistV5/blob/main/cves/2025/25xxx/CVE-2025-25468.json), the CNA still names ticket 11415. The [cited IAMF change](https://github.com/FFmpeg/FFmpeg/commit/d5873be583ada9e1fb887e2fe8dcfd4b12e0efcd) addresses 11416. Hold for clarification or separately decide whether to allow uncertain attribution under the constrained profile. Confirm the replacement FFmpeg and ffprobe hashes, enabled demuxers, restricted input sources, monitoring and evidence digest. No inference of repair or transfer of Docker authorization.

## Exact sequence

Follow [the verifier](../../../build/release/verify-security-review.py). Freeze a small decision PR or a final implementation PR that includes a newly bound GRUB-OWNER-DECISION-DRAFT.md. Include every advisory, the full qualified source commit, installer digest and exact bundle digest in that file. Verify its SHA-256 from Git blob bytes. Ensure the file and review are visible in the verifier's first 100 results. Give the reviewer the final head and enough time to independently challenge the evidence before the approval window starts.

The reviewer login must differ from the owner, including case-insensitive comparison. Capture the PR URL, reviewed head, exact submitted timestamp, draft path and digest. Re-review after any head change. The live verifier requires a merged PR targeting protected main. Obtain separate merge authorization first. Place subsequent decisions on protected history separately to avoid changing the reviewed head. Revalidate current review state, including withdrawals and superseding reviews.

The independent review must precede or coincide with individual owner decisions and the complete OS security review. The verifier applies a seven-day freshness window. Bind each decision to exact evidence files and digests. Require a separate FFmpeg decision if still uncertain. Repeat the binding and review for the official envelope when its digest changes. Neither independent review nor owner risk decisions authorize signing, publication or deployment.

## Sustainable review cycle

Separate standing technical preparation from the short decision window. Maintain a public reproducibility packet per source and artifact set. Have a second person independently retrieve the exact bytes, verify digests and source ancestry, compare package and loader inventories, challenge exclusions and reproduce the highest-risk checks using disposable fixtures. Record divergent results. Do not start the decision window while the candidate is changing. Reserve a named backup reviewer before freezing. If a signer changes the envelope, bind the next review to the resulting bytes.

The distinct GitHub approval in this verifier is triggered by conditional GRUB treatment. The ordinary protected owner record still applies without conditional entries. A supported corrected loader and independently verified exclusions could eliminate the need for conditional treatment. A root-only delivery by itself cannot. For a future policy change only, an external assessor could sign a detached statement over the repository, reviewed commit, full artifact list, decision document digest, each advisory, expiry and nonce. That proposal would require independently enrolled reviewer keys, owner separation, revocation and replay checks, public audit history, negative CI tests and explicit approval before changing the verifier. It cannot satisfy today's GitHub approval requirement.
