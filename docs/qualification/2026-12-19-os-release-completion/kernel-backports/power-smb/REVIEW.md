# Power-supply and SMB1 corrective backports

**Correction / superseded SMB evidence:** independent review identified that the
initial CVE-2026-99380 patch below does not rebase `buf` to `hdr.Protocol`.
The published December 10 submission has the same defect. The claim below that
the initial patch preserves Protocol-relative bounds and pointers is withdrawn.
Its successful object compilation proves compilation only. The original patches,
manifest and compile results are retained unchanged as superseded SMB evidence;
do not integrate the original 99380/99381 chain. Use `corrected-v2/` for the
explicitly local correction and regenerated dependent 99381 source identities.
The power-supply correction is unaffected. All findings remain open.

The frozen `fs/smb/common/smb2pdu.h` declares a four-byte `smb_buf_length` before
`Protocol`. The original validator returns `&hdr.Protocol + offset`, and its caller
passes the whole response buffer. V2 rebases `buf` to `&pSMBr->hdr.Protocol` before
both `end_buf - buf` and the returned pointer calculations. The byte-count endpoint
and numeric-before-pointer range checks are unchanged. This is a local adaptation,
not a claim that the published submission is correct or accepted upstream.

Three corrective patches are prepared against the exact frozen Debian 6.12.122-1
source. They preserve configured power-supply and SMB1 functionality. These are
review materials and compile fixtures, not integrated or release-qualified bytes.

## Provenance and compatibility

**CVE-2026-99380:** uses the exact
[December 10 6.1/6.6/6.12 submission](https://lore-kernel.gnuweeb.org/lkml/20261210220440.102109-1-aivanov%40corebit.ru/)
for upstream 83d0d5e0ca22233c75daf139ec0063b9d2ff1ac7. The extracted published
patch applied without code adaptation; the stored review patch regenerates only
context and metadata. Bounds and returned pointers remain relative to hdr.Protocol.
This matters because earlier upstream-shaped backports were
[dropped from stable queues](https://kernel.googlesource.com/pub/scm/linux/kernel/git/stable/stable-queue/+/fcf1d13a6ccdf2615194bce088220619013be426)
for mishandling the older four-byte transport prefix. The published submission
is not represented here as an accepted or released Debian patch.

**CVE-2026-99381:** starts with the released stable correction
[2cf23e25a9bd60d39608a369b917d79c19ad31cf](https://github.com/gregkh/linux/commit/2cf23e25a9bd60d39608a369b917d79c19ad31cf),
which carries upstream 531aa4239b0d80d7146b102b98f7aa7da989ccdd. Its response bound
uses the minimum received/calculated length after subtracting the Protocol offset,
preserving the older header layout. For 6.12, unavailable smb_EIO2 trace returns
become -EINVAL and the trace-header hunk is omitted, as the upstream backport note
instructs for older branches. The already-shipped FIND data-area prerequisite is
present. Apply this patch after 99380; the manifest records the intermediate
cifssmb.c identity. No malformed-response reproduction was performed.

**CVE-2026-99215:** ports the semaphore lifetime correction from
[5b4bd13e0552926648a46c2c9a12a24dfaee3715](https://github.com/torvalds/linux/commit/5b4bd13e0552926648a46c2c9a12a24dfaee3715).
The callback takes a read guard and checks removing under that guard; unregister
publishes removing under the write guard, waiting for an in-flight callback.
The semaphore is initialized before device_add. The local adaptation explicitly
includes rwsem.h and omits newer extension-API-only context/commentary.

An earlier [stable queue drop](https://kernel.googlesource.com/pub/scm/linux/kernel/git/stable/stable-queue/+/103f1022449ef53bdb19e4d32c7462c329a650ff)
warned that the fix was ineffective without routing supplier changes through
the guarded helper. Exact 6.12.122 source already calls
power_supply_external_power_changed from __power_supply_changed_work, satisfying
that prerequisite. No extension-API feature backport was introduced. This changes
struct power_supply layout and requires rebuilding the matching kernel and
affected modules together; it is not a standalone module replacement strategy.

## Completed checks

All three patches passed exact forward application to fresh source copies and
matched the manifest postimages. With one job, unchanged candidate configuration,
matching packaged headers and GCC 14, power_supply_core.o and cifssmb.o compiled
successfully. Original directory Kbuild rules retained built-in power-supply and
module CIFS compilation contexts. No warnings occurred in successful compiles.

The initial SMB attempt failed because the copied fixture lacked unchanged
fs/nls/nls_ucs2_utils.h. Copying the original fs/nls directory completed the fixture;
the same patched SMB source then compiled. Power compilation was not repeated.
Both initial and resumed logs are preserved. No full linking, modpost or runtime
behavior is claimed for these object checks.

| Object | SHA-256 |
| --- | --- |
| power_supply_core.o | `f4ab74bfb28804e0de4a2427b3f3585a6a2dc0a0adb494775e08984a994b15fb` |
| cifssmb.o | `745af309c22a707f308e518af3935c0738315b29b41a588d8e7a198e167ef79b` |

`manifest.json` records patch/source identities; `compile-results.json` binds
intake, scripts, logs and objects. Complete material is retained at
`D:/PlainNVR-024-release-completion-2026-12-19/kernel-source-check/backports-more/`.
Scratch remains under
`/mnt/plainnvr-chromium159-build/plainnvr-kernel-power-smb-components-20261220`.
Frozen source/header hashes were rechecked unchanged. No signing, key access,
installation, module loading, feature disabling, fault/race tests, production
operations or risk acceptance occurred.

Independent review must verify branch-specific SMB pointer/length bases, both
FIND paths, callback lifetime and initialization order. Consolidated kernel/module
build, functional qualification and a corrected vendor-signed package remain
distinct outstanding release dependencies. The individual security rows remain
open until the actual replacement candidate is qualified.
