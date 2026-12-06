#!/bin/bash
set -euo pipefail

lock=build/python-base.txt
if ! test -f "$lock"; then
  echo 'Qualification is waiting for the verified official Python 3.14.11 Alpine 3.24 image digest.' >&2
  exit 1
fi
read -r image < "$lock"
if ! [[ "$image" =~ ^docker\.io/library/python:3\.14\.11-alpine3\.24@sha256:[0-9a-f]{64}$ ]]; then
  echo "Expected the official Python 3.14.11 Alpine 3.24 image pinned by digest in $lock." >&2
  exit 1
fi
test "$(wc -l < "$lock")" -eq 1
docker pull --platform linux/amd64 "$image" >&2
docker run --rm -i --platform linux/amd64 --read-only --network none --cap-drop ALL \
  --security-opt no-new-privileges --entrypoint /usr/local/bin/python "$image" -I -B - \
  < build/smoke/verify-python-security.py >&2
printf '%s\n' "$image"
