# Executed CI and alert reconciliation

For PR head `96d91faa7821c7466281d75e4ddac3417ed159b8`:

* [OS CI 50613863513](https://github.com/endless1233214/plainnvr/actions/runs/50613863513)
  passed appliance, core Python and frontend tests. The preceding run's frontend
  fixture failure was corrected by loading the actual PTZ controller dependency
  and providing the window event stub; the complete 22 Node tests then passed.
* [Release controls 50613863505](https://github.com/endless1233214/plainnvr/actions/runs/50613863505)
  passed. This validates controls; it is not a candidate attestation or approval.
* [Apple qualification 50613863492](https://github.com/endless1233214/plainnvr/actions/runs/50613863492)
  passed; exact source/evidence and scope limits are in `IPHONE-SIMULATOR.md`.
* [CodeQL 50613859865](https://github.com/endless1233214/plainnvr/actions/runs/50613859865)
  completed all seven language jobs successfully. Saved analyses bind the current
  head to zero reported results for each language. The fresh PR-ref open-alert
  query returned an empty array. This is scoped scanner evidence, not proof that
  all security findings are resolved.

The saved #24–#28 PR instances remain `fixed`. Their commit fields identify older
fix instances and must not be relabeled as current-head scan identities. Current
head analysis IDs are recorded separately. No alert was dismissed and default-
branch status is not substituted for PR status.

The automatically triggered shared image workflow's test job passed, but its
ARM64 job failed because the authenticated Alpine repository still offered
`sqlite-libs 3.54.1-r0`, below the enforced `>=3.54.1-r1` requirement. That existing
independent architecture blocker was not weakened or hidden, and no Docker release
work was started. [Run 50613863468](https://github.com/endless1233214/plainnvr/actions/runs/50613863468).

Later source changes need their affected checks and current-head analysis.
Nothing here extends seven-day evidence freshness, records owner acceptance,
substitutes for the distinct GRUB reviewer, or authorizes merging/release.
