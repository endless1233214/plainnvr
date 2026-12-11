#!/usr/bin/env bash
set -euo pipefail
umask 077
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
release_script=$(realpath "$1")
cd "$work"
export VERSION=0.2.4 ISO=plainnvr-os-0.2.4-installer16-amd64.hybrid.iso
export ARTIFACT_ID=12 QUALIFICATION_RUN=41 GITHUB_REPOSITORY=offline/test GITHUB_SERVER_URL=https://example.invalid
export SOURCE=0123456789abcdef0123456789abcdef01234567
export RUNNER_TEMP="$work" PATH="$work/bin:$PATH"
mkdir -p bin payload factory/usr/lib/plainnvr/update archive
for cert in test official wrong; do
    openssl req -x509 -newkey rsa:2048 -sha256 -nodes -days 2 -subj "/CN=Disposable $cert/" \
        -keyout "$cert.key" -out "$cert.pem" >/dev/null 2>&1
done
official_fingerprint=$(openssl x509 -in official.pem -outform der | sha256sum | cut -d ' ' -f 1)
grep -q '^trusted_fingerprint=ebb2381b0c898c6c15ad70fc882366616cc13b00142814ed21ad67cbf48b591c$' "$release_script"
# Use the release implementation with an isolated, disposable trust anchor.
sed "s/^trusted_fingerprint=.*/trusted_fingerprint=$official_fingerprint/" "$release_script" > fixture.sh
cp official.pem factory/usr/lib/plainnvr/update/release.pem
head -c 65536 /dev/urandom > factory/data
tar -C factory -czf payload/rootfs.tar.gz .
cat > payload/manifest.raucm <<'EOF'
[update]
compatible=plainnvr-os-amd64-ab-v1
version=0.2.4
[bundle]
format=verity
[image.rootfs]
filename=rootfs.tar.gz
EOF
bundle="plainnvr-os-$VERSION-amd64.raucb"
test_bundle="plainnvr-os-$VERSION-amd64.CI-TEST.raucb"
rauc bundle --cert=test.pem --key=test.key --signing-keyring=test.pem payload "archive/$test_bundle"
printf '%s\n' 'disposable synthetic installer contents' > "archive/$ISO"
printf '%s\n' "$SOURCE" > archive/source-commit.txt
cp test.pem archive/ci-test-public.pem
(cd archive && zip -q "$work/candidate.zip" -- *)
cp -r archive invalid-archive
cp wrong.pem invalid-archive/ci-test-public.pem
(cd invalid-archive && zip -q "$work/invalid-certificate.zip" -- *)
cat > bin/gh <<'EOF'
#!/bin/bash
set -euo pipefail
case "$1 $2" in
    'api repos/offline/test/actions/artifacts/12/zip') cat "$FIXTURE_ARCHIVE" ;;
    'release create')
        test "$3" = os-v0.2.4
        test -s "$4" && test -s "$5"
        printf 'Would publish exact fixture bytes\n' > publication-stub
        ;;
    *) exit 90 ;;
esac
EOF
cat > bin/git <<'EOF'
#!/bin/bash
set -euo pipefail
test "$1 $2" = 'ls-remote origin'
printf '%s\trefs/tags/os-v0.2.4\n' "${TAG_COMMIT:-$SOURCE}"
EOF
chmod +x bin/gh bin/git
checksum() { sha256sum -- "$1" | cut -d ' ' -f 1; }
run_stage() {
    local directory=$1 stage=$2
    mkdir -p "$directory/appliance/update"
    cp "${TRUST_ROOT:-$work/official.pem}" "$directory/appliance/update/release.pem"
    if [[ "$stage" == publish ]]; then
        cp "$FIXTURE_ARCHIVE" "$directory/input.zip"
    fi
    (cd "$directory" && bash "${CONTROL:-$work/fixture.sh}" "$stage")
}
reject() {
    local name=$1 stage=$2
    if run_stage "$name" "$stage" > "$name.log" 2>&1; then
        echo "Unexpected success for $name" >&2
        exit 1
    fi
    test ! -e "$name/publication-stub"
    printf 'Rejected %s\n' "$name"
}
export FIXTURE_ARCHIVE="$work/candidate.zip"
export ARCHIVE_SHA256="$(checksum "$FIXTURE_ARCHIVE")" ISO_SHA256="$(checksum "archive/$ISO")"
export BUNDLE_SHA256="$(checksum "archive/$test_bundle")"
run_stage qualified candidate
APPROVED_SIGNING_KEY="$(cat official.key)" run_stage qualified sign
rauc info --keyring=official.pem "qualified/official/$bundle" >/dev/null
cmp "archive/$ISO" "qualified/official/$ISO"
(cd qualified/official && sha256sum -c SHA256SUMS && zip -q "$work/signed.zip" -- *)
ARCHIVE_SHA256=$(printf '%064d' 0) reject wrong-archive-hash candidate
ISO_SHA256=$(printf '%064d' 0) reject wrong-installer-hash candidate
BUNDLE_SHA256=$(printf '%064d' 0) reject wrong-bundle-hash candidate
SOURCE=$(printf '%040d' 0) reject wrong-source candidate
TRUST_ROOT="$work/wrong.pem" reject wrong-trust-anchor candidate
CONTROL="$release_script" reject disposable-anchor-against-production-pin candidate
FIXTURE_ARCHIVE="$work/invalid-certificate.zip" ARCHIVE_SHA256="$(checksum invalid-certificate.zip)" reject wrong-test-signing-certificate candidate
run_stage wrong-signing-key candidate
APPROVED_SIGNING_KEY="$(cat wrong.key)" reject wrong-signing-key sign
export FIXTURE_ARCHIVE="$work/signed.zip" ARCHIVE_SHA256="$(checksum signed.zip)"
export BUNDLE_SHA256="$(checksum "qualified/official/$bundle")"
TAG_COMMIT=$(printf '%040d' 0) reject wrong-release-tag publish
run_stage publication publish
grep -q '^Would publish exact fixture bytes$' publication/publication-stub
echo 'Candidate validation, disposable re-signing, exact payload comparison and stubbed publication passed.'