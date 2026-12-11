#!/bin/bash
set -euo pipefail
umask 077

: "${DOCKER_STAGE_READ_TOKEN:?Missing read-only private Docker stage token}"
: "${DOCKER_STAGE_REPO:?Missing private Docker stage repository}"
: "${DOCKER_STAGE_RELEASE_ID:?Missing private Docker stage release ID}"
: "${OWNER:?Missing repository owner}"
[[ "$DOCKER_STAGE_REPO" =~ ^[A-Za-z0-9-]+/[A-Za-z0-9_.-]+$ ]]
[[ "$DOCKER_STAGE_RELEASE_ID" =~ ^[1-9][0-9]*$ ]]
[[ "${DOCKER_STAGE_REPO,,}" != "${GITHUB_REPOSITORY,,}" ]]
[[ "$MANIFEST_DIGEST" =~ ^sha256:[a-f0-9]{64}$ ]]
[[ "$ARCHIVE_DIGEST" =~ ^sha256:[a-f0-9]{64}$ ]]
[[ "$LOCAL_EVIDENCE_ZIP_DIGEST" =~ ^sha256:[a-f0-9]{64}$ ]]

stage() { GH_TOKEN="$DOCKER_STAGE_READ_TOKEN" gh "$@"; }
stage api "repos/$DOCKER_STAGE_REPO" | jq -e --arg owner "$OWNER" --arg repo "$DOCKER_STAGE_REPO" '
  .private and .visibility == "private" and
  (.owner.login | ascii_downcase) == ($owner | ascii_downcase) and
  (.full_name | ascii_downcase) == ($repo | ascii_downcase)
' > /dev/null
tag=$(stage api "repos/$DOCKER_STAGE_REPO/releases/$DOCKER_STAGE_RELEASE_ID" |
  jq -er --arg id "$DOCKER_STAGE_RELEASE_ID" 'select(.draft and (.id | tostring) == $id) | .tag_name')
[[ "$tag" =~ ^[A-Za-z0-9][A-Za-z0-9_.-]*$ ]]

test "$#" -eq 1
test -d "$1" && test ! -e "$1/image.tar" && test ! -e "$1/evidence.zip"
image="docker-${MANIFEST_DIGEST#sha256:}-${ARCHIVE_DIGEST#sha256:}.tar"
evidence="docker-${MANIFEST_DIGEST#sha256:}-${LOCAL_EVIDENCE_ZIP_DIGEST#sha256:}.zip"
stage release download "$tag" --repo "$DOCKER_STAGE_REPO" --pattern "$image" --dir "$1"
stage release download "$tag" --repo "$DOCKER_STAGE_REPO" --pattern "$evidence" --dir "$1"
test "$(sha256sum "$1/$image" | cut -d ' ' -f 1)" = "${ARCHIVE_DIGEST#sha256:}"
test "$(sha256sum "$1/$evidence" | cut -d ' ' -f 1)" = "${LOCAL_EVIDENCE_ZIP_DIGEST#sha256:}"
mv -- "$1/$image" "$1/image.tar"
mv -- "$1/$evidence" "$1/evidence.zip"
