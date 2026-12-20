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
apt install -y --no-install-recommends build-essential dpkg-dev fakeroot ca-certificates patch
cd "$work"
apt source --download-only 'libxml2=2.12.7+dfsg+really2.9.14-2.1+deb13u3'
sha256sum -c "$here/libxml-source.lock"
(cd "$here/libxml-patches"; sha256sum -c SHA256SUMS)
dpkg-source -x libxml2_2.12.7+dfsg+really2.9.14-2.1+deb13u3.dsc source
cp "$here/libxml-patches/debian-u3-seven-corrections.patch" source/debian/patches/plainnvr-seven-corrections.patch
printf '%s\n' plainnvr-seven-corrections.patch >> source/debian/patches/series
dpkg-source --before-build source
(cd source; sha256sum -c "$here/libxml-patches/postimages.sha256")
{
 printf 'libxml2 (2.12.7+dfsg+really2.9.14-2.1+deb13u3+plainnvr1) trixie; urgency=medium\n\n'
 printf '  * Backport reviewed entity, catalog, bounds and XInclude corrections.\n'
 printf '  * Retain Debian build features and package layout.\n\n'
 printf ' -- PlainNVR Qualification <qualification@example.invalid>  Sun, 20 Dec 2026 11:00:00 +0000\n\n'
 cat source/debian/changelog
} > changelog
mv changelog source/debian/changelog
apt build-dep -y --no-install-recommends ./source
jobs=${PLAINNVR_BUILD_JOBS:-1}
[[ "$jobs" =~ ^[1-9][0-9]*$ ]]
# Exact-package ordinary compatibility is qualified separately; do not run
# broad upstream vulnerability-reproduction fixtures during this build.
(cd source; DEB_BUILD_OPTIONS="nocheck parallel=$jobs" dpkg-buildpackage -b -us -uc)
mkdir "$output"
shopt -s nullglob
files=(*.deb *.udeb *.buildinfo *.changes)
test "${#files[@]}" -ge 4
install -m0644 "${files[@]}" "$output/"
cp "$here/libxml-source.lock" "$output/"
cp "$here/libxml-patches/SHA256SUMS" "$output/patch-SHA256SUMS"
cp "$here/libxml-patches/postimages.sha256" "$output/source-postimages.sha256"
dpkg-query -W > "$output/builder-packages.tsv"
(cd "$output"; sha256sum -- "${files[@]}" > SHA256SUMS)
