#!/bin/sh
set -eu
umask 022

# Build on Debian 13 amd64. This produces native binaries, not a container.
repo_dir=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
version=$(tr -d '\r' < "$repo_dir/VERSION")
case "$version" in
    *[!0-9A-Za-z.+~-]*|'') echo "Invalid VERSION" >&2; exit 1 ;;
esac
if [ "$(uname -s)" != Linux ] || [ "$(uname -m)" != x86_64 ]; then
    echo "Build on Debian amd64." >&2
    exit 1
fi
if ! command -v dpkg-query >/dev/null || ! grep -q '^VERSION_CODENAME=trixie$' /etc/os-release; then
    echo "Build on Debian 13 (trixie)." >&2
    exit 1
fi
for tool in curl sha256sum tar xz patch go make pkg-config gcc nasm; do
    command -v "$tool" >/dev/null || { echo "Missing build tool: $tool" >&2; exit 1; }
done
pkg-config --exists openssl || { echo "Missing OpenSSL development headers." >&2; exit 1; }

output_dir=${1:-"$repo_dir/appliance/out/plainnvr-$version-amd64"}
case "$output_dir" in
    /*) ;;
    *) output_dir="$(pwd)/$output_dir" ;;
esac
if [ -e "$output_dir" ]; then
    echo "Output already exists: $output_dir" >&2
    exit 1
fi
mkdir -p "$(dirname "$output_dir")"
work_dir=$(mktemp -d)
trap 'rm -rf "$work_dir"' EXIT HUP INT TERM
stage="$work_dir/stage"
release="$stage/opt/plainnvr/current"
mkdir -p "$release/bin" "$release/ffmpeg" "$release/app" "$release/static"

curl --fail --location --silent --show-error \
    https://codeload.github.com/AlexxIT/go2rtc/tar.gz/refs/tags/v1.9.14 \
    -o "$work_dir/go2rtc.tar.gz"
printf '%s  %s\n' \
    e3d59e553dfd0085889a2956281cfc0fd78bb7b4d6269d1c90c217d2ffcf2c7b \
    "$work_dir/go2rtc.tar.gz" | sha256sum -c -
mkdir "$work_dir/go2rtc"
tar -xzf "$work_dir/go2rtc.tar.gz" -C "$work_dir/go2rtc" --strip-components=1
cp "$repo_dir/build/go2rtc/go.mod" "$repo_dir/build/go2rtc/go.sum" "$work_dir/go2rtc/"
(
    cd "$work_dir/go2rtc"
    export GOTOOLCHAIN=go1.27.5
    go mod download
    go mod verify
    patch -p1 --batch --forward --fuzz=0 < "$repo_dir/build/go2rtc/rtsp-message-bounds.patch"
    patch -p1 --batch --forward --fuzz=0 < "$repo_dir/build/go2rtc/rtsp-regressions.patch"
    patch -p1 --batch --forward --fuzz=0 < "$repo_dir/build/go2rtc/mjpeg-fragment-bounds.patch"
    CGO_ENABLED=0 go test -mod=readonly ./pkg/tcp ./pkg/rtsp ./pkg/bubble ./pkg/multitrans ./internal/rtsp ./internal/webrtc ./internal/hls ./pkg/webrtc ./pkg/mjpeg
    CGO_ENABLED=0 go list -deps . > "$work_dir/go2rtc-deps.txt"
    if grep -q '^golang.org/x/crypto/openpgp$' "$work_dir/go2rtc-deps.txt"; then
        echo "Unexpected OpenPGP dependency" >&2
        exit 1
    fi
    CGO_ENABLED=0 go build -mod=readonly -trimpath -o "$release/bin/go2rtc" .
    mkdir -p "$release/licenses/go2rtc" "$release/share/plainnvr"
    go version -m "$release/bin/go2rtc" > "$release/share/plainnvr/go2rtc-dependencies.txt"
    grep -Eq ': go1\.27\.5$' "$release/share/plainnvr/go2rtc-dependencies.txt"
    for module in github.com/pion/webrtc/v4 github.com/pion/rtp github.com/expr-lang/expr; do
        expected=$(awk -v name="$module" '$1 == name { print $2 }' "$repo_dir/build/go2rtc/go.mod" | tr -d '\r')
        test -n "$expected"
        awk -v name="$module" -v version="$expected" '
            $1 == "dep" && $2 == name && $3 == version { found = 1 }
            END { exit !found }
        ' "$release/share/plainnvr/go2rtc-dependencies.txt"
    done
    sh "$repo_dir/build/go2rtc/write-provenance.sh" "$release/bin/go2rtc" "$repo_dir/build/go2rtc/rtsp-message-bounds.patch" "$repo_dir/build/go2rtc/mjpeg-fragment-bounds.patch" "$repo_dir/build/go2rtc/rtsp-regressions.patch" \
        > "$release/share/plainnvr/go2rtc-build.txt"
    cp LICENSE "$release/licenses/go2rtc/LICENSE"
    cp "$(go env GOROOT)/LICENSE" "$release/licenses/go2rtc/GO-LICENSE"
    go list -m -f '{{if .Dir}}{{.Path}} {{.Version}} {{.Dir}}{{end}}' all |
    while read -r module module_version directory; do
        [ -n "$directory" ] || continue
        target="$release/licenses/go2rtc/$module@$module_version"
        mkdir -p "$target"
        find "$directory" -maxdepth 1 -type f \
            \( -iname 'license*' -o -iname 'copying*' -o -iname 'notice*' \) \
            -exec cp '{}' "$target/" \;
    done
)

# The local Tapo control API invokes this native helper. Keep it in the
# appliance runtime rather than relying on the Docker image's /usr/local/bin.
(
    cd "$repo_dir/build/tapoctl"
    export GOTOOLCHAIN=go1.27.5
    go test ./...
    CGO_ENABLED=0 go build -mod=readonly -trimpath -buildvcs=false \
        -o "$release/bin/plainnvr-tapoctl" .
)

curl --fail --location --silent --show-error \
    https://ffmpeg.org/releases/ffmpeg-9.0.3.tar.xz \
    -o "$work_dir/ffmpeg.tar.xz"
printf '%s  %s\n' \
    ca9648b3add91f598ae8fecdddc18d8e58adc210efff22fd14a3ed39664aa7da \
    "$work_dir/ffmpeg.tar.xz" | sha256sum -c -
mkdir "$work_dir/ffmpeg"
tar -xJf "$work_dir/ffmpeg.tar.xz" -C "$work_dir/ffmpeg" --strip-components=1
(
    cd "$work_dir/ffmpeg"
    patch -p1 < "$repo_dir/build/ffmpeg/mov-seek-bounds.patch"
    sh "$repo_dir/build/ffmpeg/test-mov-seek-bounds.sh"
    patch -p1 --batch --forward --fuzz=0 < "$repo_dir/build/ffmpeg/color-map-primaries-validation.patch"
    # Upstream 24f8e5d: ffmpeg_select enables hflip even with --disable-everything.
    patch -p1 --batch --forward --fuzz=0 < "$repo_dir/build/ffmpeg/hflip-odd-bayer.patch"
    FFMPEG_PREFIX=/opt/plainnvr/current/ffmpeg \
        FFMPEG_DESTDIR="$stage" \
        sh "$repo_dir/build/ffmpeg/configure.sh"
    sh "$repo_dir/build/ffmpeg/test-color-map-primaries.sh" \
        "$release/ffmpeg/bin/ffmpeg"
    sh "$repo_dir/build/ffmpeg/check-advisory-filters.sh" config_components.h
    mkdir -p "$release/licenses/ffmpeg" "$release/share/plainnvr"
    cp COPYING.LGPLv3 "$release/licenses/ffmpeg/"
    cp config_components.h "$release/share/plainnvr/ffmpeg-config-components.h"
)

# Ship the exact upstream sources, locks and local patch used for the bundled
# media programs, together with build instructions and their license notices.
mkdir -p "$release/share/plainnvr/sources"
cp "$work_dir/go2rtc.tar.gz" "$work_dir/ffmpeg.tar.xz" "$release/share/plainnvr/sources/"
cp -R "$repo_dir/build" "$release/share/plainnvr/sources/"
cp "$work_dir/go2rtc-deps.txt" "$release/share/plainnvr/go2rtc-compiled-packages.txt"
cp "$repo_dir/appliance/debian/build-runtime.sh" "$release/share/plainnvr/sources/"
cp -R "$repo_dir/app/." "$release/app/"
cp -R "$repo_dir/static/." "$release/static/"
cp -R "$repo_dir/appliance/kiosk" "$release/kiosk"
chmod 0755 "$release/kiosk/start.sh"
printf '%s\n' "$version" > "$release/VERSION"
mkdir -p "$output_dir"
cp -R "$release/." "$output_dir/"
printf 'Native PlainNVR runtime: %s\n' "$output_dir"
