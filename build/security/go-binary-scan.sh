#!/bin/bash
set -euo pipefail

directory=${1:?Pass a directory for the Go scan evidence}
shift
test "$#" -gt 0
result=0
for binary in "$@"; do
    name=${binary##*/}
    if [[ ! -s "$binary" ]] || ! go version -m "$binary" > "$directory/$name.buildinfo" ||
        ! grep -Eq '^[[:space:]]+path[[:space:]]+[^[:space:]]+' "$directory/$name.buildinfo"; then
        printf '**Incomplete Go inventory.** No Go build information for %s.\n' "$name"
        result=2
        continue
    fi
    sha256sum "$binary" >> "$directory/go-binary-SHA256SUMS"
    status=0
    govulncheck -mode binary -show verbose "$binary" > "$directory/$name.govulncheck.txt" 2>&1 || status=$?
    case "$status" in
        0) printf '\n### Go vulnerability database: %s passed\n\n' "$name" ;;
        3)
            printf '\n### Confirmed Go binary vulnerabilities: %s\n\n' "$name"
            if [[ "$result" == 0 ]]; then result=5; fi
            ;;
        *)
            printf '\n### Go advisory scan unavailable: %s\n\nCheck the scanner and Go database logs (exit %s).\n' "$name" "$status"
            if [[ "$result" != 2 ]]; then result=3; fi
            ;;
    esac
    printf '\n```text\n'
    cat "$directory/$name.govulncheck.txt"
    printf '\n```\n'
done
exit "$result"
