#!/bin/bash
set -euo pipefail

image=${1:?Pass the image to inspect}
archive=${2:?Pass the saved image archive}
architecture=${3:-amd64}
case "$architecture" in amd64|arm64) ;; *) echo "Unsupported architecture: $architecture" >&2; exit 2 ;; esac
case "$architecture" in
  amd64) python_lock=build/python-base.txt; python_review=build/python-security-review.json ;;
  arm64) python_lock=build/python-base-arm64.txt; python_review=build/python-security-review.arm64.json ;;
esac
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT

image_id=$(docker image inspect --format '{{.Id}}' "$image")
layers=$(docker image inspect --format '{{json .RootFS.Layers}}' "$image")
revision=$(docker image inspect --format '{{ index .Config.Labels "org.opencontainers.image.revision" }}' "$image")
test "$revision" = "$(git rev-parse HEAD)"
python3 - "$archive" "$image_id" "$revision" "$layers" "$architecture" <<'PY'
import hashlib
import json
import sys
import tarfile

with tarfile.open(sys.argv[1], "r:") as archive:
    image_id, revision, layers, architecture = sys.argv[2:]
    diff_ids = json.loads(layers)

    def read_digest(digest):
        algorithm, value = digest.split(":", 1)
        assert algorithm == "sha256"
        raw = archive.extractfile(f"blobs/sha256/{value}").read()
        assert hashlib.sha256(raw).hexdigest() == value
        return json.loads(raw)

    index = json.load(archive.extractfile("index.json"))
    manifests = set()
    descriptors = list(index["manifests"])
    while descriptors:
        digest = descriptors.pop()["digest"]
        manifest = read_digest(digest)
        if "manifests" in manifest:
            descriptors.extend(manifest["manifests"])
            continue
        config_digest = manifest["config"]["digest"]
        metadata = read_digest(config_digest)
        if (metadata.get("os"), metadata.get("architecture")) != ("linux", architecture):
            continue
        if metadata["rootfs"]["diff_ids"] != diff_ids:
            continue
        if metadata["config"]["Labels"]["org.opencontainers.image.revision"] != revision:
            continue
        manifests.add((digest, config_digest))
    assert len(manifests) == 1, f"Expected one linux/{architecture} manifest for the tested image {image_id}"
    print(f"Commit {revision}")
    print(f"Loaded Docker image ID {image_id}")
    [(digest, config_digest)] = manifests
    print(f"Linux/{architecture} image manifest {digest}")
    print(f"Image config {config_digest}")
PY

tree_manifest='import hashlib,pathlib; roots=(pathlib.Path("app"),pathlib.Path("static")); files=sorted(p for root in roots for p in root.rglob("*") if p.is_file()); [print(hashlib.sha256(p.read_bytes()).hexdigest(), p.as_posix()) for p in files]'
python3 -c "$tree_manifest" > "$scratch/source-tree.sha256"
docker run --rm --entrypoint python "$image" -c "$tree_manifest" > "$scratch/image-tree.sha256"
cmp "$scratch/source-tree.sha256" "$scratch/image-tree.sha256"
echo 'Image UI and backend bytes match the exact source tree.'

GOBIN="$scratch" GOTOOLCHAIN=go1.27.5 go install golang.org/x/vuln/cmd/govulncheck@v1.10.0
scan_status=0
for binary in go2rtc plainnvr-tapoctl; do
  docker run --rm --entrypoint cat "$image" "/usr/local/bin/$binary" > "$scratch/$binary"
  go version -m "$scratch/$binary" | tee "$scratch/$binary.buildinfo"
  grep -E ':[[:space:]]+go1\.27\.5$' "$scratch/$binary.buildinfo"
  sha256sum "$scratch/$binary"
  if ! "$scratch/govulncheck" -mode binary -show verbose "$scratch/$binary"; then
    scan_status=1
  fi
done
for module in github.com/gorilla/websocket github.com/pion/dtls/v3 \
    github.com/pion/interceptor github.com/pion/rtp github.com/pion/webrtc/v4 \
    github.com/expr-lang/expr github.com/eclipse/paho.mqtt.golang golang.org/x/net golang.org/x/crypto; do
  expected=$(awk -v name="$module" '$1 == name {print $2}' build/go2rtc/go.mod)
  test -n "$expected"
  awk -v name="$module" -v version="$expected" '
    $1 == "dep" && $2 == name && $3 == version { matched = 1 }
    END { exit !matched }
  ' "$scratch/go2rtc.buildinfo"
done
docker run --rm --entrypoint sh "$image" -ec '
  cat /etc/alpine-release /etc/apk/repositories
  test "$(wc -l </etc/apk/repositories)" -eq 2
  grep -Ex ".*/v3\.24/main" /etc/apk/repositories
  grep -Ex ".*/v3\.24/community" /etc/apk/repositories
  for entry in busybox=1.37.0-r35 busybox-binsh=1.37.0-r35 ssl_client=1.37.0-r35 libssl3=3.5.10-r0 libcrypto3=3.5.10-r0 zlib=1.4-r0 sqlite-libs=3.54.1-r2; do
    name=${entry%=*}
    minimum=${entry#*=}
    installed=$(apk info -v --exists "$name>=$minimum")
    printf "%s\n" "$installed" | grep -E "^$name-[0-9]"
  done
  ffmpeg -version
  ffprobe -version
'
docker run --rm --entrypoint sha256sum "$image" /usr/local/bin/ffmpeg /usr/local/bin/ffprobe
docker run --rm --entrypoint /bin/cat "$image" /usr/share/plainnvr/ffmpeg-config-components.h > "$scratch/ffmpeg-config-components.h"
sh build/ffmpeg/check-advisory-filters.sh "$scratch/ffmpeg-config-components.h"
docker run --rm --read-only --tmpfs /tmp:rw,nosuid,nodev --network none --cap-drop ALL --security-opt no-new-privileges \
  --mount "type=bind,source=$PWD/build/ffmpeg,target=/build/ffmpeg,readonly" \
  --entrypoint /bin/sh "$image" -c \
  'sh /build/ffmpeg/test-color-map-primaries.sh /usr/local/bin/ffmpeg'

docker run --rm -i --read-only --network none --cap-drop ALL --security-opt no-new-privileges \
  --mount "type=bind,source=$PWD/$python_review,target=/python-security-review.json,readonly" \
  --entrypoint /usr/local/bin/python "$image" -I -B - candidate "$(cat "$python_lock")" \
  < build/smoke/verify-python-security.py
docker run --rm --read-only --network none --cap-drop ALL --security-opt no-new-privileges \
  --entrypoint /bin/cat "$image" /usr/share/plainnvr/go2rtc-build.txt | tee "$scratch/go2rtc-build.txt"
printf 'binary_sha256=%s\n' "$(sha256sum "$scratch/go2rtc" | cut -d ' ' -f 1)" |
  grep -Fx -f - "$scratch/go2rtc-build.txt"
printf 'patch_sha256=%s\n' "$(sha256sum build/go2rtc/rtsp-message-bounds.patch | cut -d ' ' -f 1)" |
  grep -Fx -f - "$scratch/go2rtc-build.txt"
printf 'mjpeg_patch_sha256=%s\n' "$(sha256sum build/go2rtc/mjpeg-fragment-bounds.patch | cut -d ' ' -f 1)" |
  grep -Fx -f - "$scratch/go2rtc-build.txt"
printf 'regressions_patch_sha256=%s\n' "$(sha256sum build/go2rtc/rtsp-regressions.patch | cut -d ' ' -f 1)" |
  grep -Fx -f - "$scratch/go2rtc-build.txt"
for lock in go.mod go.sum; do
  key=${lock//./_}_sha256
  printf '%s=%s\n' "$key" "$(sha256sum "build/go2rtc/$lock" | cut -d ' ' -f 1)" |
    grep -Fx -f - "$scratch/go2rtc-build.txt"
done
docker run --rm --entrypoint /bin/cat "$image" /usr/share/plainnvr/python-http/provenance.txt |
  grep -Fx "patched_sha256=$(docker run --rm --entrypoint sha256sum "$image" /usr/local/lib/python3.14/http/client.py | cut -d ' ' -f 1)"
docker run --rm --read-only --network none --cap-drop ALL --security-opt no-new-privileges \
  --entrypoint /usr/local/bin/python "$image" -I -B /usr/share/plainnvr/python-http/test-client.py
docker run --rm --read-only --network none --cap-drop ALL --security-opt no-new-privileges \
  --entrypoint /bin/cat "$image" /usr/share/plainnvr/python-expat/plainnvr-patches.lock |
  cmp - build/python-expat/patches.lock
exit "$scan_status"
