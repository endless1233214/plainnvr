#!/bin/bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive LC_ALL=C TZ=UTC
test "$(id -u)" = 0
grep -qx VERSION_CODENAME=trixie /etc/os-release
test "$(dpkg --print-architecture)" = amd64
test "$#" -eq 1
output=$1
[[ "$output" = /* && ! -e "$output" ]]
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'status=$?; if [ "$status" = 0 ]; then rm -rf -- "$work"; else printf "Preserved failed-build scratch: %s\n" "$work" >&2; fi' EXIT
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
if [ -d /inputs ]; then cp /inputs/xz-utils_5.8.1* .; else apt source --download-only 'xz-utils=5.8.1-1+deb13u2'; fi
sha256sum -c "$here/xz-source.lock"
(cd "$here/xz-patches"; sha256sum -c SHA256SUMS)
dpkg-source -x xz-utils_5.8.1-1+deb13u2.dsc source
cp "$here/xz-patches/three-xz-corrections.patch" source/debian/patches/plainnvr-three-xz-corrections.patch
printf '%s\n' plainnvr-three-xz-corrections.patch >> source/debian/patches/series
dpkg-source --before-build source
(cd source; sha256sum -c "$here/xz-patches/postimages.sha256")
{
 printf 'xz-utils (5.8.1-1+deb13u2+plainnvr1) trixie; urgency=medium\n\n'
 printf '  * Backport upstream LZMA2, x86 BCJ and threaded encoder corrections.\n'
 printf '  * Preserve Debian ABI, packaging and existing security corrections.\n\n'
 printf ' -- PlainNVR Qualification <qualification@example.invalid>  Sun, 20 Dec 2026 12:00:00 +0000\n\n'
 cat source/debian/changelog
} > changelog
mv changelog source/debian/changelog
apt build-dep -y --no-install-recommends --arch-only ./source
# No malformed-input or security reproduction suite. Ordinary compatibility
# is qualified separately against the resulting exact runtime and udeb bytes.
(cd source; DEB_BUILD_OPTIONS='nocheck parallel=1' dpkg-buildpackage -B -us -uc)
mkdir "$output"
shopt -s nullglob
files=(*.deb *.udeb *.buildinfo *.changes)
test "${#files[@]}" -ge 6
install -m0644 "${files[@]}" "$output/"
cp "$here/xz-source.lock" "$output/"
cp "$here/xz-patches/SHA256SUMS" "$output/patch-SHA256SUMS"
cp "$here/xz-patches/postimages.sha256" "$output/source-postimages.sha256"
cp source/debian/normal-build/config.log "$output/"
dpkg-query -W > "$output/builder-packages.tsv"
(cd "$output"; sha256sum -- "${files[@]}" > SHA256SUMS)
