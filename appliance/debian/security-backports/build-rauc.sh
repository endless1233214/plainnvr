#!/bin/bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive LC_ALL=C TZ=UTC
DEB_BUILD_OPTIONS=${DEB_BUILD_OPTIONS:-parallel=4}
export DEB_BUILD_OPTIONS

test "$(id -u)" = 0
grep -qx VERSION_CODENAME=trixie /etc/os-release
test "$(dpkg --print-architecture)" = amd64
test "$#" -eq 1
output=$1
[[ "$output" = /* && ! -e "$output" ]]
here=${PLAINNVR_RAUC_RECIPE_DIR:-$(cd "$(dirname "$0")" && pwd)}
materials=${PLAINNVR_RAUC_SOURCE_DIR:-}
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
    apt-get -o "Dir::Etc::sourcelist=$work/sources.list" -o Dir::Etc::sourceparts=- \
        -o "Dir::State::lists=$work/lists" "$@"
}
apt update
apt install -y --no-install-recommends build-essential dpkg-dev fakeroot ca-certificates patch dosfstools
cd "$work"
if [[ -n "$materials" ]]; then
    materials=$(realpath -e "$materials")
    while read -r hash name; do cp -- "$materials/$name" .; done < "$here/rauc-source.lock"
else
    apt source --download-only 'rauc=1.13-3+deb13u1'
fi
sha256sum -c "$here/rauc-source.lock"
dpkg-source -x rauc_1.13-3+deb13u1.dsc source
patch_file="$here/rauc-patches/rauc-local-update-protocols.patch"
patch_hash=$(sha256sum "$patch_file" | cut -d' ' -f1)
(cd source; patch --batch --forward --fuzz=0 -p1 < "$patch_file")
{
    printf 'rauc (1.13-3+deb13u1+plainnvr1) trixie; urgency=medium\n\n'
    printf '  * Restrict bundle SFTP/SCP protocol access for PlainNVR OS.\n\n'
    printf ' -- PlainNVR Qualification <qualification@example.invalid>  Fri, 11 Dec 2026 09:00:00 -0500\n\n'
    cat source/debian/changelog
} > changelog
mv changelog source/debian/changelog
apt build-dep -y --no-install-recommends ./source
(cd source; dpkg-checkbuilddeps; dpkg-buildpackage -b -us -uc)
mkdir "$output"
shopt -s nullglob
files=(rauc_*.deb rauc-service_*.deb *.buildinfo *.changes)
test "${#files[@]}" -ge 4
install -m 0644 "${files[@]}" "$output/"
printf '%s  %s\n' "$patch_hash" "$patch_file" > "$output/patch-SHA256SUMS"
cp "$here/rauc-source.lock" "$output/"
(cd "$output"; sha256sum -- "${files[@]}" > SHA256SUMS)
