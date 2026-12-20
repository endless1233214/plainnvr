# Live protected release-control readback

Read-only GitHub API inspection on 2026-12-20 found:

* Main ruleset **29248120** is active, targets `refs/heads/main`, has no bypass
  actors, blocks deletion/force pushes, permits normal merge commits and requires
  the `controls` status check.
* Its pull-request rule currently requires **zero approving reviews**. This does
  not satisfy the existing conditional GRUB checklist's requirement for at least
  one real approving reviewer distinct from the owner. Successful CI and agent
  technical review do not replace it.
* OS tag ruleset **29248137** is active for `refs/tags/os-v*`, with its existing
  creation/deletion/non-fast-forward controls and one existing bypass actor.
  No rule or actor was changed.
* PR #83 review history contains only two historical security-bot `COMMENTED`
  records, with no human `APPROVED` review. Neither is a conditional GRUB approval.

The raw ruleset readback is preserved as `live-rulesets.json`; a compact review
history is in `pr83-review-history.json`. These are observations, not decisions.

The narrowly required owner-controlled change before relying on conditional GRUB
decisions is to set main's existing pull-request parameter
`required_approving_review_count` from **0 to 1**, retaining the other controls and
empty bypass list. Then a real independent reviewer must approve the exact
security draft and PR head required by the verifier. No alternate identity,
self-approval, bot approval or control exception is proposed. The owner's later
individual artifact-bound risk decisions remain separate from reviewer approval.

No ruleset update, review request, merge, acceptance, protected attestation or
signing was performed. The exact successor does not yet exist, so there is no
new artifact-bound approval or evidence freshness claim. Existing seven-day
collection/review requirements remain in force.
