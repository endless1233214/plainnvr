#!/bin/sh
set -eu
test "$#" -eq 1
runtime=$(realpath -e "$1")
root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
test -s "$runtime/share/plainnvr/ffmpeg-config-components.h"
grep -qx '#define CONFIG_HFLIP_FILTER 1' "$runtime/share/plainnvr/ffmpeg-config-components.h"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT HUP INT TERM
cc -I"$runtime/ffmpeg/include" "$root/test-hflip-odd-bayer.c" \
    -Wl,--start-group "$runtime"/ffmpeg/lib/*.a -Wl,--end-group \
    -lm -pthread -lssl -lcrypto -lz -lbz2 -llzma -o "$work/test-hflip"
"$work/test-hflip"
printf 'Odd-width Bayer hflip preserved both pixels.\n'
