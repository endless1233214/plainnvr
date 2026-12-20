#!/bin/bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive LC_ALL=C TZ=UTC
# Invoke only in a fresh isolated scratch-backed Trixie builder capped at one CPU.
test "$(id -u)" = 0
grep -qx VERSION_CODENAME=trixie /etc/os-release
test "$(dpkg --print-architecture)" = amd64
test "$#" -eq 1
output=$1
[[ "$output" = /* && ! -e "$output" ]]
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
# Preserve source/build output for provenance even if post-build checks fail.
trap 'printf "Retained curl build scratch: %s\n" "$work" >&2' EXIT
mkdir -p "$work/lists/partial"
key=/usr/share/keyrings/debian-archive-keyring.pgp
cat > "$work/sources.list" <<EOF
deb [signed-by=$key] http://deb.debian.org/debian trixie main
deb-src [signed-by=$key] http://deb.debian.org/debian trixie main
deb [signed-by=$key] http://deb.debian.org/debian-security trixie-security main
deb-src [signed-by=$key] http://deb.debian.org/debian-security trixie-security main
EOF
apt() {
 apt-get -o "Dir::Etc::sourcelist=$work/sources.list" -o Dir::Etc::sourceparts=- -o "Dir::State::lists=$work/lists" "$@"
}
apt update
apt install -y --no-install-recommends build-essential dpkg-dev fakeroot ca-certificates patch python3
cd "$work"
if [ -d /inputs ]; then
 while read -r hash name; do cp "/inputs/$name" .; done < "$here/curl-source.lock"
else
 apt source --download-only 'curl=8.14.1-2+deb13u7'
fi
sha256sum -c "$here/curl-source.lock"
(cd "$here/curl-patches"; sha256sum -c SHA256SUMS)
dpkg-source -x curl_8.14.1-2+deb13u7.dsc source
(cd source; sha256sum -c "$here/curl-patches/preimages.sha256")
cp "$here/curl-patches/debian-u7-six-corrections.patch" source/debian/patches/plainnvr-six-corrections.patch
printf '%s\n' plainnvr-six-corrections.patch >> source/debian/patches/series
for patch in CVE-2026-92387.debian-context.patch CVE-2026-92389.vendor-production.patch; do
 cp "$here/curl-patches/$patch" "source/debian/patches/$patch"
 printf '%s\n' "$patch" >> source/debian/patches/series
done
dpkg-source --before-build source
(cd source; sha256sum -c "$here/curl-patches/postimages.sha256")
{
 printf 'curl (8.14.1-2+deb13u7+plainnvr2) trixie; urgency=medium\n\n'
 printf '  * Backport eight reviewed client configuration and protocol corrections.\n'
 printf '  * Preserve Debian package names, public ABI and enabled features.\n\n'
 printf ' -- PlainNVR Qualification <qualification@example.invalid>  Sun, 20 Dec 2026 12:00:00 +0000\n\n'
 cat source/debian/changelog
} > changelog
mv changelog source/debian/changelog
apt build-dep -y --no-install-recommends -Pnocheck ./source
# Retain Debian's two backend builds and packaging unchanged. Only the exact
# GnuTLS runtime package is proposed for OS use; other outputs are not cleared.
# Broad upstream security reproduction suites are outside this authorization.
(cd source; DEB_BUILD_PROFILES=nocheck DEB_BUILD_OPTIONS='nocheck parallel=1' dpkg-buildpackage -b -us -uc -Pnocheck)
mkdir "$output"
shopt -s nullglob
files=(*.deb *.buildinfo *.changes)
test "${#files[@]}" -ge 5
install -m0644 "${files[@]}" "$output/"
cp "$here/curl-source.lock" "$output/"
cp "$here/curl-patches/SHA256SUMS" "$output/patch-SHA256SUMS"
cp "$here/curl-patches/postimages.sha256" "$output/source-postimages.sha256"
cp source/debian/build-gnutls/config.log "$output/config-gnutls.log"
cp source/debian/build/config.log "$output/config-openssl.log"
dpkg-query -W > "$output/builder-packages.tsv"
(cd "$output"; sha256sum -- "${files[@]}" > SHA256SUMS)
