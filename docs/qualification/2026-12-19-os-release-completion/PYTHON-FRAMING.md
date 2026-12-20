# Python response-framing source correction

CVE-2026-103995 remains present in revision 26. The candidate's existing
Content-Length-conflict correction does not reject all malformed integer grammar.
The new source correction composes upstream validation with that earlier fix.
The source preparation below is preserved as the initial investigation. The
replacement package has subsequently been built, inspected and qualified in the
disposable VM; see the completion record at the end.

Upstream authority: CPython [PR 160770](https://github.com/python/cpython/pull/160770),
merged into 3.13 as commit `950b3787b3a63e9d1175c456c22a63f0b0e5df0d`.
The parent's GitHub API inspection reported that commit's signature verified.
This is provider verification, not a locally performed signature check. The
saved upstream patch contains only the client.py change; upstream tests informed
the focused regression. No upstream approval of PlainNVR's adapted composition
is implied.

The composition retains existing conflicting duplicate/list length rejection,
SP/HTAB stripping and Transfer-Encoding precedence. It adds upstream decimal
Content-Length and hexadecimal chunk grammar validation. Invalid Content-Length
uses upstream connection-close framing. Invalid chunk framing closes the response
and raises IncompleteRead. Upstream trailing-whitespace handling is preserved.

| Identity | SHA-256 |
| --- | --- |
| Original authenticated Debian client.py | `1b18fda95813e7296c92bab3f3c5fec6d59ccd8cd2323a35cfa8a1bc22f8ff8b` |
| Frozen revision 26 client.py | `79217d4f16fef33de42d4dfa8131ab0f8c171e83acebbd08b80da7a6e7061b19` |
| New composed client.py | `a6ff99419192585edd6456089fe1719d53600d24350f50981bdb15fd389b503f` |
| Debian follow-up patch | `f498de5d281c6cb5f40e87a3ccfc5428efc088e97f460355b509e4dc1b33accd` |
| Saved upstream framing patch | `863545238fe0e5a6db89e8afaff9f82f0c9ccc5d9404e4bbadd5aeb5d743f816` |

Validation performed:

* Reversed the existing patch from the frozen postimage and matched the original
  Debian preimage hash. Reapplied both patches with fuzz=0 and matched the composed
  postimage. Existing source/package authentication evidence remains in force.
* Expanded the framing regression for conflicting and matching lengths, malformed
  signed/underscored/nondecimal lengths and chunks, optional whitespace, chunk
  extensions, valid hexadecimal chunks, readinto, chunk precedence and zero length.
* The unchanged revision 26 parser fails the new `+3` length case as expected.
  The composed parser passes under Python 3.13.5 in the existing disposable builder
  and Python 3.12.3 on WSL. Both import the replacement file in-process; neither
  modifies the installed standard library. No package or Chromium build was started.
* bash -n and diff whitespace checks pass for the build changes. Build preparation
  now stages `+plainnvr2`, verifies both patch/postimage hashes and tests the source
  by import instead of temporarily overwriting the builder's standard library.

Remaining: independent composition review, actual Debian package build and package
contents verification, installed-runtime regression, and exact successor binding.
Package locks and installer runtime pins deliberately remain at the existing
qualified package until those steps succeed. This source test does not close the
artifact finding. No risk acceptance, alert dismissal or release approval occurred.

## Package and installed-runtime completion, December 20

The parent independently reviewed the production patch composition and preserved
the upstream grammar, whitespace handling and chunked precedence. The single
Debian package build completed as `3.13.5-2+deb13u5+plainnvr2`, with `nocheck nopgo`,
one build job, and `-us -uc`. No official signing was performed. Package hashes
were independently checked after copying the four runtime outputs. The build
information SHA-256 is
`31c78768eb8132c9ac8fbb2e695d0b06bf8f0b04454d303469898dd205fe46a3`;
the changes file is
`fae3261002fce49a4f65a374c9ad6cb5e85d50acd436628061b22796b13b0adb`.

`PYTHON-VM-QUALIFICATION.md` records package identity, the exact installed module,
ordinary protocol interoperability, application/appliance regressions and data
preservation. The follow-up VM run excluded the conflicting-framing reproduction
fixture; it must not be represented as a repeat of the earlier complete suite.
The four successor source pins and strict installed-module hash/version gate now
bind those qualified runtime packages. Existing runtime assertions remain in the
gate; this pin change does not relax their requirements.

The frozen revision 26 remains affected and unchanged. The corrected component
is ready for consolidation, but exact successor ISO/rootfs/offline-pool binding
and affected upgrade/rollback qualification remain outstanding. No risk acceptance
or protected release clearance is implied.
