#!/bin/bash
set -euo pipefail
helper=$(realpath "$1")
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
mkdir bin official vault
printf 'disposable bytes\n' > official/fake.raucb
sha256sum official/fake.raucb > official/SHA256SUMS
cat > bin/gh <<'GH'
#!/bin/bash
set -euo pipefail
test "$GH_TOKEN" = fixture-token
case "$*" in
  'api repos/fixture/vault')
    if [[ "${TEST_PUBLIC:-}" == 1 ]]; then mode=false; visibility=public; else mode=true; visibility=private; fi
    printf '{"private":%s,"visibility":"%s","full_name":"fixture/vault","owner":{"login":"fixture"}}\n' "$mode" "$visibility"
    ;;
  'api repos/fixture/vault/releases/51') printf '%s\n' '{"id":51,"draft":true,"tag_name":"private-stage"}' ;;
  'release upload private-stage '*)
    shift 3
    while [[ "$1" != --repo ]]; do cp -- "$1" "$PWD/vault/"; shift; done
    test "$2" = fixture/vault
    ;;
  'release download private-stage '*)
    test "$4 $5 $6 $8" = '--repo fixture/vault --pattern --dir'
    for f in "$PWD"/vault/$7; do cp -- "$f" "$9/"; done
    ;;
  *) exit 98 ;;
esac
GH
chmod +x bin/gh
export PATH="$PWD/bin:$PATH" GITHUB_REPOSITORY=fixture/plainnvr OWNER=fixture
export OS_STAGE_REPO=fixture/vault OS_STAGE_RELEASE_ID=51 OS_STAGE_TOKEN=fixture-token GITHUB_RUN_ID=123
export GITHUB_STEP_SUMMARY="$PWD/summary"
if TEST_PUBLIC=1 bash "$helper" check; then exit 1; fi
bash "$helper" put
export ARTIFACT_ID=123 ARCHIVE_SHA256
ARCHIVE_SHA256=$(basename vault/*.part-0000 | cut -d - -f 2 | cut -d . -f 1)
bash "$helper" get signed.zip
unzip -p signed.zip fake.raucb | cmp - official/fake.raucb
printf 'changed\n' >> vault/*.part-0000
if bash "$helper" get bad.zip; then exit 1; fi
test ! -e bad.zip
echo 'Private staging round trip passed. Public repositories and changed bytes were rejected.'
