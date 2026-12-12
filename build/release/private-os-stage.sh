#!/bin/bash
set -euo pipefail
umask 077
export LC_ALL=C

# This token lives only in the stage's approved environment or on the isolated VM host.
: "${OS_STAGE_TOKEN:?Missing private staging credential}"
: "${OWNER:?Missing repository owner}"
[[ "${OS_STAGE_REPO:-}" =~ ^[A-Za-z0-9-]+/[A-Za-z0-9_.-]+$ ]]
[[ "${OS_STAGE_RELEASE_ID:-}" =~ ^[1-9][0-9]*$ ]]
[[ "${OS_STAGE_REPO,,}" != "${GITHUB_REPOSITORY,,}" ]]
vault() { GH_TOKEN="$OS_STAGE_TOKEN" gh "$@"; }
vault api "repos/$OS_STAGE_REPO" | jq -e --arg owner "$OWNER" --arg repo "$OS_STAGE_REPO" '
    .private and .visibility == "private" and
    (.owner.login | ascii_downcase) == ($owner | ascii_downcase) and
    (.full_name | ascii_downcase) == ($repo | ascii_downcase)
' >/dev/null
tag=$(vault api "repos/$OS_STAGE_REPO/releases/$OS_STAGE_RELEASE_ID" |
    jq -er --arg id "$OS_STAGE_RELEASE_ID" 'select(.draft == false and .prerelease == true and .published_at != null and (.id | tostring) == $id) | .tag_name')
[[ "$tag" =~ ^[A-Za-z0-9][A-Za-z0-9_.-]*$ ]]
case "$1" in
    check) exit 0 ;;
    put)
        [[ "$GITHUB_RUN_ID" =~ ^[1-9][0-9]*$ ]]
        scratch=$(mktemp -d)
        trap 'rm -rf -- "$scratch"' EXIT
        (cd official && zip -0 -q "$scratch/archive.zip" -- *)
        digest=$(sha256sum "$scratch/archive.zip" | cut -d ' ' -f 1)
        prefix="$GITHUB_RUN_ID-$digest.part-"
        split -b 512M -d -a 4 "$scratch/archive.zip" "$scratch/$prefix"
        # The default upload refuses overwrites. The verified private staging prerelease is the only destination.
        vault release upload "$tag" "$scratch/$prefix"* --repo "$OS_STAGE_REPO" >/dev/null
        {
            printf 'Private signing run ID `%s`\n\n' "$GITHUB_RUN_ID"
            printf 'Private archive SHA-256 `%s`\n\n' "$digest"
            cat official/SHA256SUMS
        } >> "$GITHUB_STEP_SUMMARY"
        ;;
    get)
        [[ "$ARTIFACT_ID" =~ ^[1-9][0-9]*$ && "$ARCHIVE_SHA256" =~ ^[a-f0-9]{64}$ ]]
        test ! -e "$2"
        scratch=$(mktemp -d)
        trap 'rm -rf -- "$scratch"' EXIT
        prefix="$ARTIFACT_ID-$ARCHIVE_SHA256.part-"
        vault release download "$tag" --repo "$OS_STAGE_REPO" --pattern "$prefix*" --dir "$scratch"
        parts=("$scratch/$prefix"*)
        for n in "${!parts[@]}"; do
            printf -v suffix '%04d' "$n"
            test "${parts[$n]}" = "$scratch/$prefix$suffix"
        done
        cat "${parts[@]}" > "$scratch/archive.zip"
        printf '%s  %s\n' "$ARCHIVE_SHA256" "$scratch/archive.zip" | sha256sum --check
        mv -- "$scratch/archive.zip" "$2"
        ;;
    *) exit 2 ;;
esac
