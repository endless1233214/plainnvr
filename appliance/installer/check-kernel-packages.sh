#!/bin/sh
set -eu
status=$1
. "$(dirname -- "$0")/kernel-lock.conf"
for package in linux-image-amd64 linux-headers-amd64 "linux-image-$kernel_abi" \
    "linux-headers-$kernel_abi" "linux-headers-${kernel_abi%-amd64}-common"; do
    actual=$(dpkg-query --admindir="$status" -W -f='${Status}\t${Version}' "$package")
    expected=$(printf "install ok installed\t%s" "$kernel_version")
    if [ "$actual" != "$expected" ]; then
        printf "Kernel package %s: expected %s, found %s\n" "$package" "$kernel_version" "$actual" >&2
        exit 1
    fi
    printf "%s %s\n" "$package" "$kernel_version"
done
