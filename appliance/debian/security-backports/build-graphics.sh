#!/bin/bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive LC_ALL=C TZ=UTC
export DEB_BUILD_OPTIONS=${DEB_BUILD_OPTIONS:-parallel=4}
test "$(id -u)" = 0
grep -qx VERSION_CODENAME=trixie /etc/os-release
test "$(dpkg --print-architecture)" = amd64
test "$#" -ge 2 || { echo 'Usage: build-graphics.sh /existing/output SPACE-SEPARATED-SOURCE-NAMES' >&2; exit 2; }
output=$(realpath -e "$1")
shift
here=$(cd "$(dirname "$0")" && pwd)
materials=${PLAINNVR_GRAPHICAL_SOURCE_DIR:-}
if [[ -n "$materials" ]]; then
    materials=$(realpath -e "$materials")
fi
lock=$here/graphical-sources.lock
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
chmod 755 "$scratch"
key=/usr/share/keyrings/debian-archive-keyring.pgp
: > /etc/apt/sources.list.d/debian.sources
cat > /etc/apt/sources.list <<EOF
deb [signed-by=$key] http://deb.debian.org/debian trixie main
deb [signed-by=$key] http://deb.debian.org/debian trixie-updates main
deb [signed-by=$key] http://deb.debian.org/debian-security trixie-security main
deb-src [signed-by=$key] http://deb.debian.org/debian forky main
EOF
apt-get update
apt-get install -y --no-install-recommends build-essential dpkg-dev ca-certificates fakeroot
for package; do
    version=$(awk -v source="$package" '$1 == source { print $2 }' "$lock" | sort -u)
    test -n "$version"
    build="$scratch/$package"
    result="$output/$package"
    mkdir "$build" "$result"
    (
        cd "$build"
        awk -v source="$package" '$1 == source { print $3 "  " $4 }' "$lock" > "$result/source-SHA256SUMS"
        if [[ -z "$materials" ]]; then
            apt-get source --download-only "$package=$version"
        else
            while read -r digest name; do
                cp -- "$materials/$package/$name" .
            done < "$result/source-SHA256SUMS"
        fi
        sha256sum -c "$result/source-SHA256SUMS"
        mkdir "$result/source-material"
        while read -r digest name; do
            cp -- "$name" "$result/source-material/"
        done < "$result/source-SHA256SUMS"
        dpkg-source -x ./*.dsc source
        cd source
        if [[ "$package" == xorg-server ]]; then
            # Forky renamed this binary development package. Stable Trixie
            # provides the same development interface as libselinux1-dev.
            grep -E '\blibselinux-dev\b' debian/control
            sed -Ei 's/\blibselinux-dev\b/libselinux1-dev/g' debian/control
            if [[ -f debian/control.in ]]; then
                sed -Ei 's/\blibselinux-dev\b/libselinux1-dev/g' debian/control.in
            fi
        fi
        if [[ "$package" == libx11 ]]; then
            # Trixie's older libxtrans headers retain these private XIM
            # transport exports. Keep the symbol check strict for all others.
            anchor='^ (optional)_XimXTransSetOption@Base '
            grep -q "$anchor" debian/libx11-6.symbols
            sed -i "/$anchor/r $here/libx11-trixie.symbols" debian/libx11-6.symbols
        fi
        {
            printf "%s (%s~bpo13+plainnvr1) trixie; urgency=high\n\n" "$package" "$version"
            printf "  * Rebuild the authenticated X.Org security release against Trixie.\n\n"
            printf " -- PlainNVR Qualification <qualification@example.invalid>  Mon, 07 Dec 2026 06:00:00 -0500\n\n"
            cat debian/changelog
        } > ../changelog
        mv ../changelog debian/changelog
        apt-get build-dep -y --no-install-recommends ./
        dpkg-checkbuilddeps
        dpkg-buildpackage -b -us -uc
        cd ..
        shopt -s nullglob
        files=(*.deb *.udeb *.buildinfo *.changes)
        test "${#files[@]}" -gt 0
        cp -- "${files[@]}" "$result/"
        (cd "$result"; sha256sum -- "${files[@]}" > SHA256SUMS)
    )
done
