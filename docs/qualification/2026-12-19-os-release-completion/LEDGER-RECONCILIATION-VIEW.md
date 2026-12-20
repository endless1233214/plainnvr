# Current ledger reconciliation view

`ledger-reconciliation-view.tsv` preserves each baseline package/advisory pair,
its original scope/classification, later row-level scope supplements and advisory
delta. No historical ledger, security decision or approval was overwritten.
`ledger-reconciliation-counts.json` binds input hashes and exact counts.

The expanded baseline has **1,284 distinct pairs**. The 32 delta rows add 28 new
pairs (14 Chromium, three shim, four SQLite, two sudo and five Vim), producing
**1,312 distinct pairs** in this mechanical view. The original 139 mandatory
baseline entries belong to a narrower earlier scope and are not the complete
expanded Debian review. The two row-level supplements cover 71 baseline pairs;
some still explicitly hold or exclude only some scopes.

| Preserved baseline screening category | Pairs |
| --- | ---: |
| Evidence hold | 713 |
| Hardware hold | 43 |
| Media hold | 42 |
| Affected hold | 14 |
| Excluded path | 181 |
| Conditional exclusion | 155 |
| Backport/version evidence | 118 |
| Updated package threshold | 18 |

The four hold categories total **812 baseline pairs**. This is an exact count of
the frozen screen, not a claim that 812 exploitable release blockers remain.
Equally, prepared component packages and partial-scope exclusions must not be
subtracted as whole-artifact clearances. Among those holds, the largest groups
are Linux363, curl39, BusyBox34, AMD microcode22, libxml2 18, NVIDIA15, Perl12,
glibc11, GRUB10 and open-iscsi10. All other source counts remain in the JSON.
No safe final cleared/unresolved release count exists until the successor bytes
and these scoped dispositions are joined and validated.

## Concrete work separation

* Chromium's18 corrected advisory entries have supported package/runtime evidence
  and successor source integration. They still need exact successor binding.
* Three ALSA corrections have actual package, ABI, ordinary VM/browser integration
  evidence; the separate absent topology component retains its scoped exclusion.
* Six Intel firmware findings now have a maintained package, ordinary interface
  checks and subsequent parent VM/source integration. This is successor preparation,
  not a repair of the frozen artifact or physical NPU qualification.
* Python framing has a reviewed source composition; follow the actual package build
  and resulting runtime evidence before changing the artifact disposition. ONVIF
  redirect protection is an application-path correction, not all Python consumers.
* SQLite's five combined corrections have independent semantic review, exact-package
  VM qualification and successor lock integration. Other SQLite advisories and
  exact successor binding remain separate.
* Both inspected kernel backports alternatives still lack required fixes. The
  authenticated Debian-signed 7.3.9 testing route has all nine earlier concrete
  corrections in exact source and a viable package dependency simulation; matching
  unsigned ZFS component compilation passed. Its separate 404-row view reports
  324 vendor-fixed and 80 vendor-open findings; seven additional source/config
  exclusions and one maintained corrective-source disposition leave 72 without a
  supported disposition. This is not blanket clearance. Maintenance
  policy, module trust, remaining findings and actual upgrade qualification remain.
* Two libxml2 rows now exclude the absent xmlcatalog utility and CPython SAX binding.
  The other sixteen native-library findings remain individually open.
* Exact initramfs package and generated-image evidence now excludes the historical
  temporary-file path individually. ACL/attr installer utilities, cracklib and
  os-prober retain distinct media/input reviews; root exclusions do not transfer.
* FFmpeg attribution and GRUB remain separate pending decisions/review. No decision,
  risk acceptance, cryptographic weakness investigation or protected approval is
  performed by this reconciliation.

Continue network/native-library consumer review, supported correction intake and
individual source/feature analysis. These tasks can proceed independently of the
kernel/signing dependency. Do not rebuild or rerun unaffected functional suites
to manufacture progress; changed runtime bytes require the affected exact-package
checks and then consolidated successor qualification.
