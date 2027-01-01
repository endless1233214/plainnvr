#!/bin/sh
set -eu

# Called after applying the checked patch and compiling the go2rtc executable.
binary=$1
patch=$2
mjpeg_patch=$3
regressions_patch=$4
printf 'upstream_version=1.9.14\n'
printf 'source_sha256=e3d59e553dfd0085889a2956281cfc0fd78bb7b4d6269d1c90c217d2ffcf2c7b\n'
printf 'patch_sha256=%s\n' "$(sha256sum "$patch" | cut -d ' ' -f 1)"
printf 'mjpeg_patch_sha256=%s\n' "$(sha256sum "$mjpeg_patch" | cut -d ' ' -f 1)"
printf 'regressions_patch_sha256=%s\n' "$(sha256sum "$regressions_patch" | cut -d ' ' -f 1)"
printf 'binary_sha256=%s\n' "$(sha256sum "$binary" | cut -d ' ' -f 1)"
printf 'go_mod_sha256=%s\n' "$(sha256sum go.mod | cut -d ' ' -f 1)"
printf 'go_sum_sha256=%s\n' "$(sha256sum go.sum | cut -d ' ' -f 1)"
