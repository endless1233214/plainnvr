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
    offline)
        python3 -I - "$lock" "$2" <<'PY'
import hashlib
from pathlib import Path
import re
import subprocess
import sys

lock, binary = map(Path, sys.argv[1:])
pins = {}
for number, line in enumerate(lock.read_text().splitlines(), 1):
    if not line.strip() or line.lstrip().startswith('#'):
        continue
    fields = line.split()
    if len(fields) != 4:
        raise SystemExit(f'Malformed security lock row {number}')
    name, version, form, digest = fields
    if (form not in ('deb', 'udeb') or not re.fullmatch(r'[a-z0-9][a-z0-9+.-]+', name)
            or not re.fullmatch(r'[0-9a-f]{64}', digest) or (name, form) in pins):
        raise SystemExit(f'Invalid or duplicate security pin at row {number}')
    pins[name, form] = (version, digest)
if not pins:
    raise SystemExit('No security package pins to verify')

counts = dict.fromkeys(pins, 0)
names = {name for name, _ in pins}
for pool_name, expected_form in (('pool', 'deb'), ('pool-udeb', 'udeb')):
    pool = binary / pool_name
    if not pool.is_dir() or pool.is_symlink():
        raise SystemExit(f'Missing or non-regular offline pool: {pool}')
    for artifact in sorted(pool.rglob('*')):
        if artifact.is_symlink():
            raise SystemExit(f'Offline pool contains a symbolic link: {artifact}')
        if artifact.suffix not in ('.deb', '.udeb'):
            continue
        if artifact.is_symlink() or not artifact.is_file():
            raise SystemExit(f'Offline package must be a regular file: {artifact}')
        try:
            output = subprocess.check_output(
                ['dpkg-deb', '-f', str(artifact), 'Package', 'Version', 'Architecture'],
                text=True, stderr=subprocess.STDOUT)
            metadata = dict(line.split(': ', 1) for line in output.splitlines())
            name, version, architecture = (metadata[field] for field in ('Package', 'Version', 'Architecture'))
        except (subprocess.CalledProcessError, ValueError, KeyError) as exc:
            raise SystemExit(f'Cannot verify offline package metadata: {artifact}') from exc
        if name not in names:
            continue
        form = artifact.suffix[1:]
        key = name, form
        if form != expected_form or key not in pins:
            raise SystemExit(f'Pinned package is in the wrong pool or format: {artifact}')
        pinned_version, digest = pins[key]
        if version != pinned_version or architecture not in ('amd64', 'all'):
            raise SystemExit(f'Unexpected pinned package identity: {name} {version} {architecture} at {artifact}')
        expected_name = f'{name}_{version.split(":", 1)[-1]}_{architecture}.{form}'
        if artifact.name != expected_name:
            raise SystemExit(f'Pinned package filename does not match its metadata: {artifact}')
        # The immutable lock digest binds Architecture as well as Package/Version;
        # the existing four-column lock permits only amd64 or architecture-all.
        with artifact.open('rb') as package_file:
            actual_digest = hashlib.file_digest(package_file, 'sha256').hexdigest()
        if actual_digest != digest:
            raise SystemExit(f'Pinned package SHA-256 mismatch: {artifact}')
        counts[key] += 1
        if counts[key] > 1:
            raise SystemExit(f'Expected exactly one offline {name} {form}; duplicate: {artifact}')
        print(f'{name}\t{version}\t{architecture}\t{form}\t{digest}\t{artifact}')
for (name, form), count in counts.items():
    if count != 1:
        raise SystemExit(f'Expected exactly one offline {name} {form}; found {count}')
PY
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
        test "$expected_version" = '3.13.5-2+deb13u5+plainnvr2'
        python3 -I - <<'PY'
import hashlib
import http.client
import io
import sys
from pathlib import Path

assert sys.version_info[:3] == (3, 13, 5)
client = Path(http.client.__file__).resolve()
assert client == Path('/usr/lib/python3.13/http/client.py')
assert hashlib.sha256(client.read_bytes()).hexdigest() == 'a6ff99419192585edd6456089fe1719d53600d24350f50981bdb15fd389b503f'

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
                *:libc6-udeb|*:libzstd1-udeb|*:libexpat1-udeb|*:libasound2-udeb|*:liblzma5-udeb|*:busybox-udeb) ;;
                *:dbus-udeb|*:open-iscsi-udeb|text:libdbus-1-3-udeb)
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
