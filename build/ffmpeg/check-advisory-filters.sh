#!/bin/sh
set -eu
test "$#" -eq 1
config=$1
test -s "$config"
# FFmpeg's CLI selects hflip automatically. It is patched separately.
grep -qx '#define CONFIG_HFLIP_FILTER 1' "$config"
for name in TREMOLO DRAWGRAPH ADRAWGRAPH V360 LADSPA FLANGER VIBRATO \
    STEREO3D MCOMPAND DRAWVG VAGUEDENOISER SHOWFREQS HEADPHONE DRAWTEXT \
    QRENCODE QRENCODESRC AECHO SHOWVOLUME REMOVELOGO WAVEFORM SMARTBLUR \
    REMOVEGRAIN SWAPUV DCTDNOIZ HISTOGRAM THISTOGRAM MOVIE AMOVIE; do
    grep -qx "#define CONFIG_${name}_FILTER 0" "$config" || {
        echo "Advisory filter unexpectedly enabled: $name" >&2
        exit 1
    }
done
printf 'All other current FFmpeg advisory filters are disabled.\n'
