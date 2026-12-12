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
    apt-get -o "Dir::Etc::sourcelist=$work/sources.list" -o Dir::Etc::sourceparts=- \
        -o "Dir::State::lists=$work/lists" "$@"
}
apt update
apt install -y --no-install-recommends build-essential dpkg-dev fakeroot ca-certificates patch
cd "$work"
apt source --download-only 'python3.13=3.13.5-2+deb13u5'
sha256sum -c "$here/python3.13-source.lock"
dpkg-source -x python3.13_3.13.5-2+deb13u5.dsc source

client=source/Lib/http/client.py
before=1b18fda95813e7296c92bab3f3c5fec6d59ccd8cd2323a35cfa8a1bc22f8ff8b
after=79217d4f16fef33de42d4dfa8131ab0f8c171e83acebbd08b80da7a6e7061b19
patch_file="$here/python-http-patches/debian-trixie-3.13.5.patch"
patch_hash=2df5e5f07af4f4cfa99b1dadef6ac16d05be5ae118e526c27ab00264e3eef288
upstream_hash=7718422ed32fb34411a5781329bc5d74532c284517d332ee29db2521fd79b9ed
printf '%s  %s\n' "$before" "$client" | sha256sum -c -
printf '%s  %s\n' "$patch_hash" "$patch_file" | sha256sum -c -
printf '%s  %s\n' "$upstream_hash" "$here/python-http-patches/upstream-python3.13.patch" | sha256sum -c -
(cd source; patch --batch --forward --fuzz=0 -p1 < "$patch_file")
printf '%s  %s\n' "$after" "$client" | sha256sum -c -

{
    printf 'python3.13 (3.13.5-2+deb13u5+plainnvr1) trixie; urgency=medium\n\n'
    printf '  * Reject conflicting HTTP response Content-Length values (CVE-2026-147483).\n\n'
    printf ' -- PlainNVR Qualification <qualification@example.invalid>  Sat, 12 Dec 2026 14:00:00 -0500\n\n'
    cat source/debian/changelog
} > changelog
mv changelog source/debian/changelog

apt build-dep -y --no-install-recommends ./source
# Run the upstream-framing regression against Debian's actual 3.13 interpreter
# using only the reviewed replacement stdlib file in this disposable builder.
installed_client=/usr/lib/python3.13/http/client.py
test -f "$installed_client"
cp "$installed_client" "$work/installed-client.py"
cp "$client" "$installed_client"
python3.13 -I "$here/python-http-patches/test-client.py"
mv "$work/installed-client.py" "$installed_client"

# Debian's nopgo option avoids its broad profile-training test suite for this
# narrowly patched standard-library package while retaining normal optimization.
(cd source; DEB_BUILD_OPTIONS='nocheck nopgo parallel=4' dpkg-buildpackage -b -us -uc)
mkdir "$output"
shopt -s nullglob
files=(python3.13_*.deb python3.13-minimal_*.deb libpython3.13-minimal_*.deb libpython3.13-stdlib_*.deb *.buildinfo *.changes)
test "${#files[@]}" -ge 6
install -m 0644 "${files[@]}" "$output/"
cp "$here/python3.13-source.lock" "$output/"
printf '%s  %s\n' "$patch_hash" "$patch_file" > "$output/patch-SHA256SUMS"
(cd "$output"; sha256sum -- "${files[@]}" > SHA256SUMS)
