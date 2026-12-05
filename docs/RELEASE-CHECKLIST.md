# Docker release monitoring checklist

1. Record the published version, Linux/amd64 manifest digest and source commit in [the release manifest](../build/security/published-release.json). Verify the version tag and the selected platform resolve to the published digest. Use the immutable registry reference for every scan.
2. Create an FFmpeg review file for that digest. Record the version, configuration SHA-256 and advisory revisions from the exact image. Revalidate applicability before carrying a disposition to another digest. Record confirmed unresolved items until an explicit disposition supersedes them. Carry unresolved findings into the successor's review until its evidence resolves them.
3. Run the read-only workflow and review its job summary and attached evidence. Address inventory and feed failures separately from stale decisions, pending applicability and confirmed findings. The FFmpeg reporter fails when a new or revised HIGH, CRITICAL or unknown-severity match needs review, when evidence remains insufficient, or when it has a confirmed unresolved finding. The Go vulnerability database scan inspects the executable symbols in both bundled binaries and gates on findings independently of the Trivy severity filter.
4. Manually check [FFmpeg's upstream security list](https://ffmpeg.org/security.html) against the exact source and build profile at release review and during monitoring triage. Scheduled automation covers NVD version matches only. Upstream-only advisories and CVEs with missing or inaccurate CPE data may be missed.
5. After the owner approves the release, land the matching manifest and review as part of the publication checklist. Confirm the first scheduled scan reports the new digest. Track any still-supported earlier image separately if needed.

For the 0.1.8 transition, retain the 0.1.7 history and its confirmed GO-2026-6278 finding. After publication, set the manifest version, exact published Linux/amd64 digest, tested source commit, and new FFmpeg decision file together. Recheck the Go binary hashes against the qualified OCI artifact and retain any FFmpeg applicability review that remains open for the new build.

## Failure notifications

The failed step and run summary identify the failure category and review inputs. For scheduled notifications, the repository owner must be the schedule actor. On GitHub the user who last changes the cron or re-enables the schedule becomes the recipient. Enable Actions failure notifications in the owner's GitHub settings. To check the route independently, the owner can trigger the monitoring workflow manually while a review-required disposition is present and confirm that GitHub delivers the run link and that the summary identifies the advisory.

[GitHub workflow notification behavior](https://docs.github.com/en/actions/concepts/workflows-and-actions/notifications-for-workflow-runs)
