#!/bin/bash
set -euo pipefail

image=${1:?Pass the image to inspect}
archive=${2:?Pass the saved image archive}
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT

config=$(docker image inspect --format '{{.Id}}' "$image")
revision=$(docker image inspect --format '{{ index .Config.Labels "org.opencontainers.image.revision" }}' "$image")
test "$revision" = "$(git rev-parse HEAD)"
python3 - "$archive" "$config" "$revision" <<'PY'
import hashlib
import json
import sys
import tarfile

with tarfile.open(sys.argv[1], "r:") as archive:
    config, revision = sys.argv[2:]

    def read_digest(digest):
        algorithm, value = digest.split(":", 1)
        assert algorithm == "sha256"
        raw = archive.extractfile(f"blobs/sha256/{value}").read()
        assert hashlib.sha256(raw).hexdigest() == value
        return json.loads(raw)

    index = json.load(archive.extractfile("index.json"))
    manifests = []
    descriptors = list(index["manifests"])
    while descriptors:
        digest = descriptors.pop()["digest"]
        manifest = read_digest(digest)
        if "manifests" in manifest:
            descriptors.extend(manifest["manifests"])
            continue
        config_digest = manifest.get("config", {}).get("digest")
        if config not in (config_digest, digest):
            continue
        metadata = read_digest(config_digest)
        if (metadata["os"], metadata["architecture"]) == ("linux", "amd64"):
            assert metadata["config"]["Labels"]["org.opencontainers.image.revision"] == revision
            manifests.append((digest, config_digest))
    assert len(manifests) == 1, f"Expected one manifest for tested config {config}"
    print(f"Commit {revision}")
    digest, config_digest = manifests[0]
    print(f"Linux/amd64 image manifest {digest}")
    print(f"Image config {config_digest}")
PY

for binary in go2rtc plainnvr-tapoctl; do
  docker run --rm --entrypoint cat "$image" "/usr/local/bin/$binary" > "$scratch/$binary"
  go version -m "$scratch/$binary" | tee "$scratch/$binary.buildinfo"
  grep -F 'go1.27.4' "$scratch/$binary.buildinfo"
done
grep -Eq 'github\.com/pion/dtls/v3[[:space:]]+v3\.1\.14[[:space:]]' "$scratch/go2rtc.buildinfo"
grep -Eq 'golang\.org/x/net[[:space:]]+v0\.62\.0[[:space:]]' "$scratch/go2rtc.buildinfo"
grep -Eq 'golang\.org/x/crypto[[:space:]]+v0\.58\.1-0\.20261009181718-2f1f834330b2[[:space:]]' \"$scratch/go2rtc.buildinfo\"
docker run --rm --entrypoint sh "$image" -ec '
  cat /etc/alpine-release /etc/apk/repositories
  test "$(wc -l </etc/apk/repositories)" -eq 2
  grep -Ex ".*/v3\.24/main" /etc/apk/repositories
  grep -Ex ".*/v3\.24/community" /etc/apk/repositories
  for entry in busybox=1.37.0-r32 busybox-binsh=1.37.0-r32 ssl_client=1.37.0-r32 libssl3=3.5.10-r0 libcrypto3=3.5.10-r0 zlib=1.4-r0; do
    name=${entry%=*}
    minimum=${entry#*=}
    installed=$(apk info -v "$name")
    printf "%s\n" "$installed"
    test "$(apk version -t "${installed#"$name"-}" "$minimum")" != "<"
  done
  ffmpeg -version
  ffprobe -version
'
