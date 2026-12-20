# Corrected SMB backport v2

The initial 99380 adaptation was defective: the archived stable submission and
our regenerated patch both used the transport-prefixed buffer as the SMB offset
base. The original source and `fs/smb/common/smb2pdu.h` require offsets relative
to `hdr.Protocol`. The initial claim that this had been handled was incorrect.
Initial patches, source identities, objects and logs remain preserved and are
superseded for SMB integration.

V2 adds an explicit Protocol rebase before calculating the available length and
returned pointers. Header-field reads continue using the unchanged `pSMBr` whole
response pointer. The dependent 99381 patch has unchanged functional edits but
is regenerated against the corrected intermediate source. `manifest.json`
records both exact preimages, postimages and patch hashes.

Both patches apply exactly to a fresh copy of frozen 6.12.122 source. The affected
CIFS object compiled with one job, original Kbuild rules, unchanged candidate
configuration and Module.symvers, matching packaged headers and GCC 14. Object
SHA-256: `9eacd95148588ac4cd7d86c1f40b298fe6597f316e133f82aeb505f8a678cce6`.
The unchanged power object was not rebuilt. Detailed evidence is in
`compile-results.json` and the local `backports-more-v2` evidence directory.

The parent agent independently reviewed the corrected source: whole-buffer
header access remains intact, all output offsets and lengths share the Protocol
base, and the subtraction checks precede pointer construction. This is an
independent technical agent review only, not maintainer acceptance, owner risk
acceptance, protected GitHub approval or release clearance. Compilation is not
proof of runtime correctness. Full build/link and applicable filesystem/upgrade
qualification remain pending against the eventual exact signed candidate.
