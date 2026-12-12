#!/bin/bash
set -euo pipefail
repo_root=$(cd "$(dirname "$0")/../.." && pwd)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$work/bin" "$work/vault" "$work/out"
printf 'disposable OCI bytes\n' > "$work/image"
printf 'disposable evidence bytes\n' > "$work/evidence"
archive_hash=$(sha256sum "$work/image" | cut -d ' ' -f 1)
evidence_hash=$(sha256sum "$work/evidence" | cut -d ' ' -f 1)
manifest_hash=$(printf '%064d' 7)
cp "$work/image" "$work/vault/docker-$manifest_hash-$archive_hash.tar"
cp "$work/evidence" "$work/vault/docker-$manifest_hash-$evidence_hash.zip"
cat > "$work/bin/gh" <<'SH'
#!/bin/bash
set -euo pipefail
test "${GH_TOKEN:-}" = read-only-fixture
if [[ "$1" = api && "$2" = repos/owner/private-vault ]]; then
  printf '{"private":%s,"visibility":"%s","owner":{"login":"owner"},"full_name":"owner/private-vault"}\n' \
    "${FIXTURE_PRIVATE:-true}" "${FIXTURE_VISIBILITY:-private}"
elif [[ "$1" = api && "$2" = repos/owner/private-vault/releases/123 ]]; then
  printf '{"draft":true,"id":123,"tag_name":"fixture-draft"}\n'
elif [[ "$1" = release && "$2" = download ]]; then
  pattern=''; dir=''
  while (( $# )); do
    case "$1" in
      --pattern) pattern="$2"; shift 2 ;;
      --dir) dir="$2"; shift 2 ;;
      *) shift ;;
    esac
  done
  test -f "$FIXTURE_VAULT/$pattern"
  cp "$FIXTURE_VAULT/$pattern" "$dir/$pattern"
else
  exit 99
fi
SH
chmod +x "$work/bin/gh"
export PATH="$work/bin:$PATH" FIXTURE_VAULT="$work/vault"
export DOCKER_STAGE_READ_TOKEN=read-only-fixture DOCKER_STAGE_REPO=owner/private-vault
export DOCKER_STAGE_RELEASE_ID=123 OWNER=owner GITHUB_REPOSITORY=owner/plainnvr
export MANIFEST_DIGEST="sha256:$manifest_hash" ARCHIVE_DIGEST="sha256:$archive_hash"
export LOCAL_EVIDENCE_ZIP_DIGEST="sha256:$evidence_hash"
bash "$repo_root/build/release/private-docker-stage.sh" "$work/out"
cmp "$work/image" "$work/out/image.tar"
cmp "$work/evidence" "$work/out/evidence.zip"
mkdir "$work/denied"
DOCKER_STAGE_READ_TOKEN=wrong bash "$repo_root/build/release/private-docker-stage.sh" "$work/denied" >/dev/null 2>&1 && exit 1
FIXTURE_PRIVATE=false FIXTURE_VISIBILITY=public bash "$repo_root/build/release/private-docker-stage.sh" "$work/denied" >/dev/null 2>&1 && exit 1
printf 'altered\n' > "$work/vault/docker-$manifest_hash-$archive_hash.tar"
bash "$repo_root/build/release/private-docker-stage.sh" "$work/denied" >/dev/null 2>&1 && exit 1
printf 'Private Docker stage fixture passed read-only, private-vault and altered-byte checks.\n'
