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
            prefix="$source/${name}_${version#*:}"
            artifact="${prefix}_amd64.$format"
            if [ ! -f "$artifact" ]; then
                artifact="${prefix}_all.$format"
            fi
            printf "%s  %s\n" "$hash" "$artifact" | sha256sum -c -
            test "$(dpkg-deb -f "$artifact" Package)" = "$name"
            test "$(dpkg-deb -f "$artifact" Version)" = "$version"
            case "$(dpkg-deb -f "$artifact" Architecture)" in
                amd64|all) ;;
                *) exit 1 ;;
            esac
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
    python-http-runtime)
        expected_version=$(awk '$1 == "libpython3.13-stdlib" && $3 == "deb" {print $2}' "$lock")
        test "$expected_version" = '3.13.5-2+deb13u5+plainnvr1'
        python3 -I - <<'PY'
import hashlib
import http.client
import io
import sys
from pathlib import Path

assert sys.version_info[:3] == (3, 13, 5)
client = Path(http.client.__file__).resolve()
assert client == Path('/usr/lib/python3.13/http/client.py')
assert hashlib.sha256(client.read_bytes()).hexdigest() == '79217d4f16fef33de42d4dfa8131ab0f8c171e83acebbd08b80da7a6e7061b19'

class Socket:
    def __init__(self, raw): self.raw = raw
    def makefile(self, mode):
        assert mode == 'rb'
        return io.BytesIO(self.raw)

def read(headers):
    response = http.client.HTTPResponse(Socket(b'HTTP/1.1 200 OK\r\n' + headers + b'\r\nabc'))
    response.begin()
    return response.read()

try:
    read(b'Content-Length: 3\r\nContent-Length: 4\r\n')
except http.client.HTTPException:
    pass
else:
    raise AssertionError('conflicting response lengths accepted')
assert read(b'Content-Length: 3\r\nContent-Length: 3\r\n') == b'abc'
print(f'Debian Python {sys.version.split()[0]} HTTP client SHA-256 {hashlib.sha256(client.read_bytes()).hexdigest()}')
PY
        ;;
    initrd-status)
        status=$2
        profile=$3
        case "$profile" in text|gtk) ;; *) exit 2 ;; esac
        while read -r name version format hash; do
            [ "$format" = udeb ] || continue
            case "$profile:$name" in
                *:libc6-udeb|*:libzstd1-udeb|*:libexpat1-udeb|*:libasound2-udeb) ;;
                *:dbus-udeb|text:libdbus-1-3-udeb)
                    # Optional components must match the pin whenever present.
                    grep -Fxq "Package: $name" "$status" || continue ;;
                gtk:*) ;;
                text:*) continue ;;
            esac
            if ! awk -v name="$name" -v version="$version" '
                BEGIN { RS=""; FS="\n" }
                $1 == "Package: " name {
                    for (line = 1; line <= NF; line++)
                        if ($line == "Version: " version) matches++
                }
                END { exit matches != 1 }
            ' "$status"; then
                printf 'Expected %s %s in %s initrd\n' "$name" "$version" "$profile" >&2
                exit 1
            fi
            printf '%s %s\n' "$name" "$version"
        done < "$lock"
        ;;
    *) exit 2 ;;
esac
