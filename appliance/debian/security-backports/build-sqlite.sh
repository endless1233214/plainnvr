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
if [ -d /inputs ]; then cp /inputs/sqlite3_3.46.1* .; else apt source --download-only 'sqlite3=3.46.1-7+deb13u2'; fi
sha256sum -c "$here/sqlite-source.lock"
(cd "$here/sqlite-patches"; sha256sum -c SHA256SUMS)
dpkg-source -x sqlite3_3.46.1-7+deb13u2.dsc source
for name in debian-3.46-three-fts-findings.patch debian-3.46-cursor-correction.patch; do
 cp "$here/sqlite-patches/$name" "source/debian/patches/plainnvr-$name"
 printf '%s\n' "plainnvr-$name" >> source/debian/patches/series
done
dpkg-source --before-build source
(cd source; sha256sum -c "$here/sqlite-patches/postimages.sha256")
{
 printf 'sqlite3 (3.46.1-7+deb13u2+plainnvr1) trixie; urgency=medium\n\n'
 printf '  * Backport FTS buffer, state and auxiliary cursor corrections.\n'
 printf '  * Preserve Debian compile features and internal vocabulary cursor path.\n\n'
 printf ' -- PlainNVR Qualification <qualification@example.invalid>  Sun, 20 Dec 2026 07:00:00 +0000\n\n'
 cat source/debian/changelog
} > changelog
mv changelog source/debian/changelog
apt build-dep -y --no-install-recommends ./source
jobs=${PLAINNVR_BUILD_JOBS:-1}
[[ "$jobs" =~ ^[1-9][0-9]*$ ]]
# Broad upstream security-reproduction suites are outside this qualification.
# Ordinary valid-data compatibility fixtures run separately on exact packages.
(cd source; DEB_BUILD_OPTIONS="nocheck parallel=$jobs" dpkg-buildpackage -b -us -uc)
mkdir "$output"
shopt -s nullglob
files=(*.deb *.buildinfo *.changes)
test "${#files[@]}" -ge 4
install -m0644 "${files[@]}" "$output/"
cp "$here/sqlite-source.lock" "$output/"
cp "$here/sqlite-patches/SHA256SUMS" "$output/patch-SHA256SUMS"
cp "$here/sqlite-patches/postimages.sha256" "$output/source-postimages.sha256"
python3 "$here/sqlite-patches/check-generated.py" "$work/source" "$output"
cp source/config.log "$output/"
dpkg-query -W > "$output/builder-packages.tsv"
(cd "$output"; sha256sum -- "${files[@]}" > SHA256SUMS)
