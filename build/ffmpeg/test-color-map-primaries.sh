#!/bin/sh
set -eu

if [ "$#" -ne 1 ]; then
    echo "Usage: $0 /absolute/patched-ffmpeg" >&2
    exit 2
fi

ffmpeg=$1
root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
fixture="$root/fixtures/h264-primaries13.mkv"
printf '%s  %s\n' \
    202eb48acc4ff1a5818f7dd2f5b0b51f06c349f84196dd88fbc6118506221d0a \
    "$fixture" | sha256sum -c -
"$ffmpeg" -version | grep -q '^ffmpeg version 9\.0\.3 '

work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT HUP INT TERM
set +e
"$ffmpeg" -hide_banner -nostdin -loglevel error -filter_threads 1 \
    -i "$fixture" -vf scale=64:36:out_primaries=bt709,format=rgb24 \
    -frames:v 1 -f rawvideo -y /dev/null > "$work/invalid.log" 2>&1
status=$?
set -e
test "$status" -ne 0
test "$status" -ne 139
grep -Fq 'Failed initializing scaling graph (Invalid argument)' "$work/invalid.log"

"$ffmpeg" -hide_banner -nostdin -loglevel error -filter_threads 1 \
    -i "$fixture" -vf scale=64:36,format=rgb24 \
    -frames:v 1 -f rawvideo -y /dev/null > "$work/normal.log" 2>&1
printf 'Invalid primaries rejected; normal conversion passed.\n'
