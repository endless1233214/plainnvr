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
trap 'rm -rf -- "$work"' EXIT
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
# Reuse previously authenticated inputs when mounted; the same lock is mandatory.
if [ -d /inputs ]; then cp /inputs/alsa-lib_1.2.14* .; else apt source --download-only 'alsa-lib=1.2.14-1+deb13u1'; fi
sha256sum -c "$here/alsa-source.lock"
(cd "$here/alsa-patches"; sha256sum -c SHA256SUMS)
dpkg-source -x alsa-lib_1.2.14-1+deb13u1.dsc source
for name in CVE-2026-56109.patch CVE-2026-90781.patch debian-trixie-pcm-correction.patch; do
 cp "$here/alsa-patches/$name" "source/debian/patches/plainnvr-$name"
 printf '%s\n' "plainnvr-$name" >> source/debian/patches/series
done
dpkg-source --before-build source
(cd source; sha256sum -c "$here/alsa-patches/postimages.sha256")
{
 printf 'alsa-lib (1.2.14-1+deb13u1+plainnvr1) trixie; urgency=medium\n\n'
 printf '  * Backport configuration, control-name and PCM binding corrections.\n'
 printf '  * Preserve sparse PCM mappings and existing Debian ABI/features.\n\n'
 printf ' -- PlainNVR Qualification <qualification@example.invalid>  Sun, 20 Dec 2026 06:00:00 +0000\n\n'
 cat source/debian/changelog
} > changelog
mv changelog source/debian/changelog
apt build-dep -y --no-install-recommends ./source
jobs=${PLAINNVR_BUILD_JOBS:-1}
[[ "$jobs" =~ ^[1-9][0-9]*$ ]]
(cd source; DEB_BUILD_OPTIONS="parallel=$jobs" dpkg-buildpackage -b -us -uc)
mkdir "$output"
shopt -s nullglob
files=(*.deb *.udeb *.buildinfo *.changes)
test "${#files[@]}" -ge 6
install -m0644 "${files[@]}" "$output/"
cp "$here/alsa-source.lock" "$output/"
cp "$here/alsa-patches/SHA256SUMS" "$output/patch-SHA256SUMS"
cp "$here/alsa-patches/postimages.sha256" "$output/source-postimages.sha256"
dpkg-query -W > "$output/builder-packages.tsv"
(cd "$output"; sha256sum -- "${files[@]}" > SHA256SUMS)
