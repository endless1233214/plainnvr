#!/bin/sh
set -eu
lock=$1
shift
case "$1" in
    stage)
        source=$2
        mode=$3
        destination=$4
        mkdir -p "$destination"
        while read -r name version format hash; do
            [ "$format" = "$mode" ] || continue
            artifact="$source/${name}_${version#*:}_amd64.$format"
            printf "%s  %s\n" "$hash" "$artifact" | sha256sum -c -
            test "$(dpkg-deb -f "$artifact" Package)" = "$name"
            test "$(dpkg-deb -f "$artifact" Version)" = "$version"
            test "$(dpkg-deb -f "$artifact" Architecture)" = amd64
            install -m 0644 "$artifact" "$destination/"
        done < "$lock"
        ;;
    root)
        status_dir=$2
        while read -r name version format hash; do
            [ "$format" = deb ] || continue
            actual=$(dpkg-query --admindir="$status_dir" -W -f='${Status}\t${Version}' "$name")
            expected=$(printf "install ok installed\t%s" "$version")
            if [ "$actual" != "$expected" ]; then
                printf "Expected installed package %s %s, found %s\n" "$name" "$version" "$actual" >&2
                exit 1
            fi
            printf "%s %s\n" "$name" "$version"
        done < "$lock"
        ;;
    expat-runtime)
        package_version=$(awk '$1 == "libexpat1" && $3 == "deb" { print $2 }' "$lock")
        package_version=${package_version#*:}
        expected=${package_version%%-*}
        module_binary=$(python3 -I - "$expected" <<'PY'
import sys

import pyexpat

expected = sys.argv[1]
actual = ".".join(map(str, pyexpat.version_info))
if actual != expected:
    raise SystemExit(f"Expected Expat {expected}, found {actual}")
print(getattr(pyexpat, "__file__", sys.executable))
PY
        )
        library=$(ldd "$module_binary" | awk '$1 == "libexpat.so.1" && $2 == "=>" {print $3}')
        test -n "$library"
        resolved=$(realpath -e "$library")
        dpkg-query -S "$resolved" | grep -q '^libexpat1:'
        printf 'Debian pyexpat loaded Expat %s from %s\n' "$expected" "$resolved"
        sha256sum "$module_binary" "$resolved"
        ;;
    initrd-status)
        expected=$(awk '$1 == "libexpat1-udeb" { print $2 }' "$lock")
        awk -v version="$expected" '
            BEGIN { RS=""; FS="\n" }
            /^Package: libexpat1-udeb\n/ {
                for (line = 1; line <= NF; line++)
                    if ($line == "Version: " version) matches++
            }
            END { exit matches != 1 }
        ' "$2"
        ;;
    *) exit 2 ;;
esac
