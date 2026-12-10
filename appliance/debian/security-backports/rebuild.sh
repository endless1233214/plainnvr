#!/bin/bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
test "$#" -eq 2 || { echo "Usage: $0 expat|xwayland /absolute/new-package-output" >&2; exit 2; }
grep -qx VERSION_CODENAME=trixie /etc/os-release
test "$(dpkg --print-architecture)" = amd64
kind=$1
output=$2
[[ "$output" = /* && ! -e "$output" ]]
root=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
[[ "$kind" = expat || "$kind" = xwayland ]]
apt-get update
apt-get install -y --no-install-recommends build-essential ca-certificates curl gnupg
case "$kind" in
    expat)
        baseline=expat=2.9.0-1~deb13u1
        packaging=expat_2.9.0-1~deb13u1.debian.tar.xz
        packaging_hash=0c1575a3dc3d039f9e6751821efcdfd5246e04c6af4939defa01226d94541fba
        version=2.11.0-0~plainnvr13.1
        changelog_entry="Review the official Expat point release and four upstream library fixes on Trixie."
        archive=expat-2.11.0.tar.xz
        upstream=https://github.com/libexpat/libexpat/releases/download/R_2_11_0
        upstream_hash=61e7614b602201c28a189dafee78f5bceaee192bbde46a930752ff09cf5542fa
        signature=$archive.asc
        signer=CB8DE70A90CFBF6C3BF5CC5696262ACFFBD3AEC6
        ;;
    xwayland)
        baseline=xwayland=2:24.1.6-1
        packaging=xwayland_24.1.6-1.debian.tar.xz
        packaging_hash=fcfc0c634b7aaaa059c2e9337da2330c6b5c20b084009494d144c34bac9715ef
        version=2:24.1.15-0~plainnvr13.1
        changelog_entry="Build the verified upstream 24.1 security point release with Trixie packaging."
        archive=xwayland-24.1.15.tar.xz
        upstream=https://xorg.freedesktop.org/archive/individual/xserver
        upstream_hash=7311b4bcda22cfc19cb99680eb1c35cfc1ea885981310639f0429fe2948c122e
        signature=$archive.sig
        signer=67DC86F2623FC5FD4BB5225D14706DBE1E4B4540
        ;;
esac
# apt deb-src must already be enabled on the signed Trixie sources.
apt-get source --download-only "$baseline"
apt-get build-dep -y --no-install-recommends "$baseline"
printf "%s  %s\n" "$packaging_hash" "$packaging" | sha256sum -c -
curl --fail --location --retry 3 -O "$upstream/$archive" -O "$upstream/$signature"
printf "%s  %s\n" "$upstream_hash" "$archive" | sha256sum -c -
mkdir source keyring
chmod 700 keyring
export GNUPGHOME=$work/keyring
tar -xf "$packaging" -C source
if [[ "$kind" = expat ]]; then
    curl --fail --location --retry 3 https://github.com/hartwork.gpg -o upstream-key.asc
else
    cp source/debian/upstream/signing-key.asc upstream-key.asc
fi
gpg --batch --import upstream-key.asc
gpg --batch --status-fd 1 --verify "$signature" "$archive" > signature.log
grep -F "[GNUPG:] VALIDSIG $signer " signature.log
if [[ "$kind" = expat ]]; then
    mkdir source/expat
    tar -xf "$archive" -C source/expat --strip-components=1
    while read -r hash commit id; do
        patch="$root/patches/$id.patch"
        printf "%s  %s\n" "$hash" "$patch" | sha256sum -c -
        (cd source; patch --batch --forward --fuzz=0 -p1 < "$patch")
    done < "$root/patches.lock"
else
    tar -xf "$archive" -C source --strip-components=1
fi
{
    printf "%s (%s) trixie; urgency=medium\n\n" "$kind" "$version"
    printf "  * %s\n\n" "$changelog_entry"
    printf " -- PlainNVR Qualification <qualification@example.invalid>  Sun, 06 Dec 2026 19:40:00 -0500\n\n"
    cat source/debian/changelog
} > changelog
mv changelog source/debian/changelog
(cd source; DEB_BUILD_OPTIONS=parallel=6 dpkg-buildpackage -b -us -uc)
if [[ "$kind" = expat ]]; then make -C source/build check; fi
mkdir "$output"
shopt -s nullglob
files=(*.deb *.udeb *.buildinfo *.changes)
test "${#files[@]}" -gt 0
install -m 0644 "${files[@]}" signature.log "$output/"
(cd "$output"; sha256sum -- "${files[@]}" > SHA256SUMS)