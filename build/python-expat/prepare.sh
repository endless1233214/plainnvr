#!/bin/sh
# Prepare the signed standalone Expat source for a system-Expat CPython build.
set -eu
test "$#" -eq 4 || { echo "Usage: $0 EXPAT_TAR_XZ SIGNATURE TRUSTED_PUBLIC_KEY NEW_OUTPUT_DIR" >&2; exit 2; }
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
for file in "$1" "$2" "$3"; do
    test -f "$file"
done
archive=$(realpath "$1")
signature=$(realpath "$2")
public_key=$(realpath "$3")
output=$4
test ! -e "$output"
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
printf "%s  %s\n" 61e7614b602201c28a189dafee78f5bceaee192bbde46a930752ff09cf5542fa "$archive" | sha256sum -c -
mkdir -m 700 "$scratch/keyring"
export GNUPGHOME=$scratch/keyring
gpg --batch --import "$public_key"
gpg --batch --status-fd 1 --verify "$signature" "$archive" > "$scratch/signature.log"
grep -F '[GNUPG:] VALIDSIG CB8DE70A90CFBF6C3BF5CC5696262ACFFBD3AEC6 ' "$scratch/signature.log"
mkdir "$scratch/expat"
tar -xf "$archive" -C "$scratch/expat" --strip-components=1
while read -r hash commit advisory; do
    patch_file="$here/patches/$advisory.patch"
    printf "%s  %s\n" "$hash" "$patch_file" | sha256sum -c -
    (cd "$scratch"; patch --batch --forward --fuzz=0 -p1 < "$patch_file")
done < "$here/patches.lock"
mkdir "$output"
cp -Rp "$scratch/expat/." "$output/"
cp "$scratch/signature.log" "$output/plainnvr-upstream-signature.log"
cp "$here/patches.lock" "$output/plainnvr-patches.lock"
