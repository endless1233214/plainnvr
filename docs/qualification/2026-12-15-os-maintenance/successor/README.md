# OS successor preflight, 2026-12-17 UTC

Revision 24 remains frozen at 3c21c3d. Its ISO and RAUC root dpkg status files have identical SHA-256 efe5b382d932ad366b0af3b44e48ed45670e55f3f7275312872fb383434fcd15. No production inventory was taken. The proposed next build is OS 0.2.4 revision 25. Do not reuse the revision 24 artifact names.

## Source delta

Relative to 3c21c3d the runtime version advances from 0.1.10 to 0.1.11. The Tapo transport and tests change, the relay provenance writer and its caller now include the regression patch, and the MOV test uses guard pages. No app or static changes were found through ccd4aa5. Confirm the new release directory and both root images contain the redirect-safe helper. Retain the prior evidence for unchanged paths. The Docker review and attribution decision confer no OS authorization.

## Debian delta

Compared the preserved tracker snapshot to the [Debian tracker](https://security-tracker.debian.org/tracker/data/json) using the trixie source release records. For a resolved status with a nonzero fixed version, compared installed source versions using apt_pkg.version_compare. Kept open and undetermined statuses separate from below-fix matches. This is a screening queue, not a count of exploitable defects.

TSV columns are scope, source, observed source version, advisory, status, fixed version and urgency. The new and removed files show whole-row differences, including reclassification. The fixes file lists below-fix matches. The grub file repeats the same 18 open advisories across two scopes. No acceptance or GRUB fix is recorded.

* Root covers 626 installed packages. The Linux source inventory at 6.12.121-1 has 291 advisory matches below [6.12.122-1](https://security-tracker.debian.org/tracker/source-package/linux). Headers identify the source, while the signed AMD64 image is a separate package at the corresponding 6.12.121 ABI. Require a matching supported signed kernel and headers in the successor. Verify the candidate kernel, modules, initramfs and both boot slots. Do not infer per-feature exposure from header matches.
* Offline covers 447 package records mapped via Debian pool source directories, stripping binary-only rebuild suffixes. Check the installer udebs separately. dbus, glibc, libzstd and wpa account for 16 below-fix matches. Confirm an updated supported installer set or document path-specific exclusions. Do not replace installer components with unrelated runtime debs. GTK matches 108 of 175 records by exact package and binary version against that pool. Its 14 below-fix matches overlap the offline set. Resolve the other 67 and the text initrd separately.
* Reassess the five new Chromium matches against kiosk navigation, and SQLite CVE-2026-152923 across OS callers. The Docker application-path exclusion cannot establish OS-wide applicability. Continue non-GRUB triage including installer-only CodeQL findings.
* Keep Debian signed GRUB and the installed boot configuration unchanged. No mandatory Secure Boot change. Review each of the 18 advisories for each applicable artifact. Any conditional disposition requires separate owner authorization and the independent review enforced by the OS controls.

Before a consolidated build, confirm updated packages and the signed boot chain in a disposable VM. For changed bytes, test upgrade, configuration and recording preservation, interrupted recovery, failed trial and A/B rollback. No signing, installation on the owner's system or publication is authorized.
