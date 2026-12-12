#!/bin/bash
set -euo pipefail
umask 077

cert=appliance/update/release.pem
bundle="plainnvr-os-$VERSION-amd64.raucb"
test_bundle="plainnvr-os-$VERSION-amd64.CI-TEST.raucb"
trusted_fingerprint=ebb2381b0c898c6c15ad70fc882366616cc13b00142814ed21ad67cbf48b591c

# Bind verification to the certificate already trusted by published OS installs.
test "$(openssl x509 -in "$cert" -outform der | sha256sum | cut -d ' ' -f 1)" = "$trusted_fingerprint"

read_archive() {
    [[ "$ARTIFACT_ID" =~ ^[0-9]+$ ]]
    [[ "$ARCHIVE_SHA256" =~ ^[0-9a-f]{64}$ && "$ISO_SHA256" =~ ^[0-9a-f]{64}$ && "$BUNDLE_SHA256" =~ ^[0-9a-f]{64}$ ]]
    local api="repos/$GITHUB_REPOSITORY/actions/artifacts/$ARTIFACT_ID"
    if [[ "$1" == "$test_bundle" ]]; then
        test ! -e input.zip
        gh api "$api/zip" > input.zip
    fi
    printf '%s  %s\n' "$ARCHIVE_SHA256" input.zip | sha256sum --check
    mkdir verified
    # Extract just the expected root-level files. The input ZIP controls
    # neither filesystem paths nor executable permissions.
    unzip -p input.zip source-commit.txt > verified/source-commit.txt
    test "$(cat verified/source-commit.txt)" = "$SOURCE"
    unzip -p input.zip "$ISO" > "verified/$ISO"
    unzip -p input.zip "$1" > "verified/$1"
    if [[ "$1" == "$test_bundle" ]]; then
        unzip -p input.zip ci-test-public.pem > verified/test.pem
    fi
    printf '%s  %s\n' "$ISO_SHA256" "verified/$ISO" "$BUNDLE_SHA256" "verified/$1" | sha256sum --check
    rm input.zip
}

verify_bundle() {
    rauc info --keyring="$1" --output-format=json "$2" > "$3"
    jq -e --arg version "$VERSION" '
        .compatible == "plainnvr-os-amd64-ab-v1" and .version == $version
        and (.images | length == 1)
        and .images[0].rootfs.filename == "rootfs.tar.gz"
    ' "$3" > /dev/null
}

case "$1" in
    candidate|qualification-sign)
        read_archive "$test_bundle"
        # A successful qualification run may test an archive from a separate
        # build run. The owner verifies the link between those runs and hashes.
        verify_bundle verified/test.pem "verified/$test_bundle" verified/test-info.json
        rauc extract --keyring=verified/test.pem "verified/$test_bundle" verified/test-content
        # The candidate root must carry the established official trust root,
        # even though the disposable VM initially enrolls a test signer.
        tar -xOzf verified/test-content/rootfs.tar.gz ./usr/lib/plainnvr/update/release.pem | cmp - "$cert"
        ;;
    qualification-publish)
        read_archive "$bundle"
        verify_bundle "$cert" "verified/$bundle" verified/official-info.json
        rauc extract --keyring="$cert" "verified/$bundle" verified/official-content
        tar -xOzf verified/official-content/rootfs.tar.gz ./usr/lib/plainnvr/update/release.pem | cmp - "$cert"
        ;;
    sign)
        test -n "$APPROVED_SIGNING_KEY"
        key=$(mktemp "$RUNNER_TEMP/plainnvr-release-key.XXXXXX")
        trap 'shred -u -- "$key"' EXIT
        printf '%s\n' "$APPROVED_SIGNING_KEY" > "$key"
        unset APPROVED_SIGNING_KEY
        mkdir official
        rauc resign --keyring=verified/test.pem --signing-keyring="$cert" --cert="$cert" --key="$key" \
            "verified/$test_bundle" "official/$bundle"
        shred -u -- "$key"
        trap - EXIT
        verify_bundle "$cert" "official/$bundle" official/bundle-info.json
        rauc extract --keyring="$cert" "official/$bundle" verified/official-content
        diff -qr verified/test-content verified/official-content
        mv "verified/$ISO" official/
        printf '%s\n' "$SOURCE" > official/source-commit.txt
        (cd official && sha256sum "$bundle" "$ISO" > SHA256SUMS)
        ;;
    publish)
        read_archive "$bundle"
        verify_bundle "$cert" "verified/$bundle" verified/bundle-info.json
        tag="os-v$VERSION"
        # Check the already approved source tag, never create or modify it.
        commit=$(git ls-remote origin "refs/tags/$tag" "refs/tags/$tag^{}" | sort -k2 | tail -n1 | cut -f1)
        test "$commit" = "$SOURCE"
        (cd verified && sha256sum "$bundle" "$ISO" > SHA256SUMS && sha256sum "$ISO" > "$ISO.sha256.txt")
        cat > release-notes.md <<EOF
HEAVY BETA — TESTING ONLY. Back up first. Bugs, data loss and reinstalls are possible.

This signed A/B update is for PlainNVR OS installations using the two-slot layout.

Final artifact testing: $GITHUB_SERVER_URL/$GITHUB_REPOSITORY/actions/runs/$QUALIFICATION_RUN
EOF
        gh release create "$tag" "verified/$bundle" "verified/$ISO" "verified/$ISO.sha256.txt" \
            verified/SHA256SUMS --verify-tag --prerelease --title "PlainNVR OS $VERSION (heavy beta)" \
            --notes-file release-notes.md
        ;;
    *) exit 2 ;;
esac
