#!/bin/bash
set -euo pipefail
auth_dir="$(mktemp -d)"
auth="$auth_dir/auth.json"
trap 'rm -f -- "$auth"; rmdir -- "$auth_dir"' EXIT
printf '%s' "$GH_TOKEN" | skopeo login --authfile "$auth" --username "$OWNER" --password-stdin ghcr.io
unset GH_TOKEN
inspect() { skopeo inspect --authfile "$auth" --raw "docker://$IMAGE:$1"; }
inspect_digest() { inspect "$1" | sha256sum | awk '{print "sha256:" $1}'; }
case "$OPERATION" in
    publish-version)
        if inspect "$VERSION" > remote-manifest.json 2> registry-error.txt; then
            test "$(sha256sum remote-manifest.json | awk '{print "sha256:" $1}')" = "$MANIFEST_DIGEST"
            echo 'The immutable version already matches the approved manifest.'
            exit 0
        else
            if ! grep -Eiq 'manifest unknown|name unknown' registry-error.txt; then
                cat registry-error.txt >&2; exit 1
            fi
        fi
        skopeo copy --dest-authfile "$auth" --preserve-digests oci:qualified-oci:qualified "docker://$IMAGE:$VERSION"
        test "$(inspect_digest "$VERSION")" = "$MANIFEST_DIGEST"
        ;;
    promote-latest)
        test "$(inspect_digest "$VERSION")" = "$MANIFEST_DIGEST"
        current=$(inspect_digest latest)
        if [[ "$current" = "$MANIFEST_DIGEST" ]]; then
            echo 'Latest already matches the approved manifest.'
            exit 0
        fi
        test "$current" = "$PREVIOUS_LATEST"
        skopeo copy --authfile "$auth" --preserve-digests "docker://$IMAGE@$MANIFEST_DIGEST" "docker://$IMAGE:latest"
        test "$(inspect_digest latest)" = "$MANIFEST_DIGEST"
        ;;
    *) exit 2 ;;
esac