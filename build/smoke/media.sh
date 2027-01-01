#!/bin/bash
set -euo pipefail

image=${1:?Pass the image to test}
scratch=$(mktemp -d)
run_id=plainnvr-media-smoke-$$
net=$run_id-network
fixture=$run_id-fixture
nvr=$run_id-nvr

cleanup() {
  if [ "$1" != 0 ]; then
    docker logs "$nvr" >&2 || true
    docker logs "$fixture" >&2 || true
  fi
  docker rm -f -v "$nvr" "$fixture" >/dev/null 2>&1 || true
  docker network rm "$net" >/dev/null 2>&1 || true
  docker image rm "$run_id-fixture" >/dev/null 2>&1 || true
  rm -rf "$scratch"
}
trap 'cleanup "$?"' EXIT

cp build/go2rtc/{go.mod,go.sum} "$scratch/"
cp build/smoke/{go2rtc.yml,webrtc.go} "$scratch/"
architecture=$(docker image inspect --format '{{.Architecture}}' "$image")
case "$architecture" in
  amd64) go_image=$(sed -n 's/^ARG GO_IMAGE=//p' Dockerfile | tr -d '\r') ;;
  arm64) go_image=$(cat build/go-base-arm64.txt) ;;
  *) printf 'Unsupported native media-test architecture: %s\n' "$architecture" >&2; exit 2 ;;
esac
docker run --rm --user "$(id -u):$(id -g)" -e GOCACHE=/tmp/go-build -e GOPATH=/tmp/gopath \
  -e GOTOOLCHAIN=local -v "$scratch:/test" -w /test "$go_image" \
  sh -ec 'CGO_ENABLED=0 go build -mod=readonly -trimpath -o smoke-client webrtc.go'
docker run --rm --entrypoint cat "$image" /usr/local/bin/go2rtc > "$scratch/go2rtc"
chmod 755 "$scratch/go2rtc"
docker build --pull -t "$run_id-fixture" - <<'DOCKERFILE'
FROM alpine:3.24
RUN apk add --no-cache ffmpeg curl jq
DOCKERFILE

docker network create --internal "$net" >/dev/null
docker run -d --name "$fixture" --network "$net" --network-alias fixture \
  --mount "type=bind,src=$scratch,dst=/test,readonly" \
  "$run_id-fixture" /bin/sh -eu -c '
    /test/go2rtc -config /test/go2rtc.yml &
    sleep 2
    exec ffmpeg -hide_banner -loglevel warning -re \
      -f lavfi -i "testsrc2=size=320x180:rate=15" \
      -f lavfi -i "sine=frequency=440:sample_rate=48000" \
      -c:v libx264 -pix_fmt yuv420p -profile:v baseline -preset ultrafast \
      -tune zerolatency -g 15 -keyint_min 15 -sc_threshold 0 \
      -c:a libopus -f rtsp -rtsp_transport tcp rtsp://127.0.0.1:8554/fixture' >/dev/null

docker run -d --name "$nvr" --platform "linux/$architecture" --network "$net" --network-alias nvr \
  -e NVR_AUTH_USERNAME=smoke-admin -e NVR_AUTH_PASSWORD=disposable-ci-fixture-only \
  -e PYTHONUNBUFFERED=1 \
  "$image" >/dev/null
base=http://nvr:8787
f() { docker exec "$fixture" "$@"; }
for try in $(seq 1 30); do
  if f curl -fsS --max-time 2 "$base/api/health" 2>/dev/null | jq -e .ok >/dev/null; then break; fi
  if [ "$try" = 30 ]; then printf '%s\n' 'Container never became healthy' >&2; exit 1; fi
  sleep 1
done
docker exec -i "$nvr" python - < build/smoke/relay-isolation.py
n() { docker exec "$nvr" "$@"; }
for try in $(seq 1 12); do
  if n timeout 15 ffprobe -v error -rtsp_transport tcp -timeout 10000000 \
    -read_intervals '%+2' -count_packets -show_entries stream=codec_name,nb_read_packets \
    -of json rtsp://fixture:8554/fixture > "$scratch/rtsp-rtp-streams.json" &&
    jq -e '
      (.streams | any(.codec_name=="h264" and (.nb_read_packets|tonumber)>0)) and
      (.streams | any(.codec_name=="opus" and (.nb_read_packets|tonumber)>0))
    ' "$scratch/rtsp-rtp-streams.json" >/dev/null; then
    break
  fi
  if [ "$try" = 12 ]; then printf '%s\n' 'No H.264/Opus RTP from the disposable fixture' >&2; exit 1; fi
  sleep 1
done
cat "$scratch/rtsp-rtp-streams.json"
printf '%s\n' 'Bundled ffprobe received ordinary H.264 and Opus RTP over RTSP/TCP'
n timeout 30 ffmpeg -hide_banner -loglevel error -xerror -rtsp_transport tcp -timeout 10000000 \
  -i rtsp://fixture:8554/fixture -map 0:v:0 -map 0:a:0 \
  -c:v rawvideo -c:a pcm_s16le -t 1 -f null -
printf '%s\n' 'Bundled FFmpeg decoded H.264 video and Opus audio from the normal RTSP fixture'

f ffmpeg -hide_banner -loglevel error -f lavfi -i 'sine=frequency=440:sample_rate=48000' \
  -t 2 -c:a aac -f adts /tmp/tone.adts
f cat /tmp/tone.adts | docker exec -i "$nvr" sh -c 'cat > /tmp/tone.adts'
n ffmpeg -hide_banner -loglevel error -xerror -i /tmp/tone.adts \
  -map 0:a:0 -c:a copy -bsf:a aac_adtstoasc /tmp/tone.mp4
n ffprobe -v error -select_streams a:0 -show_entries stream=codec_name \
  -of default=noprint_wrappers=1:nokey=1 /tmp/tone.mp4 | grep -x aac
n ffmpeg -hide_banner -loglevel error -xerror -ss 0.4 -i /tmp/tone.mp4 \
  -map 0:a:0 -c:a pcm_s16le -t 0.5 -f null -
printf '%s\n' 'Ordinary ADTS AAC remultiplexed to MP4, sought and decoded'

cookie=$(f curl -fsS -D - -o /dev/null -H 'Content-Type: application/json' \
  -d '{"username":"smoke-admin","password":"disposable-ci-fixture-only"}' \
  "$base/api/auth/login" | awk 'tolower($1)=="set-cookie:" {sub(/;.*/,"",$2); print $2; exit}')
test -n "$cookie"
camera=$(f curl -fsS -b "$cookie" -H "Origin: $base" -H 'Content-Type: application/json' \
  -d '{"name":"Generated bars and tone","rtsp_url":"rtsp://fixture:8554/fixture","record_audio":true,"enabled":true,"segment_seconds":10,"retention_days":1}' \
  "$base/api/cameras" | jq -er .id)

f /test/smoke-client "ws://nvr:8787/go2rtc/api/ws?src=plainnvr_$camera" "$cookie" "$base"
for try in $(seq 1 40); do
  segment=$(f curl -fsS -b "$cookie" "$base/api/segments?camera_id=$camera" | jq -r 'if (.segments|length) >= 2 then .segments[0].url else empty end')
  if [ -n "$segment" ] && f curl -fsS -b "$cookie" "$base$segment" -o /tmp/playback.mp4 && \
    f ffprobe -v error -show_entries stream=codec_name -of csv=p=0 /tmp/playback.mp4 | grep -q h264; then
    printf 'Authenticated recording playback URL %s\n' "$segment"
    f ffprobe -v error -show_entries format=duration:stream=codec_name -of json /tmp/playback.mp4
    f cat /tmp/playback.mp4 | docker exec -i "$nvr" sh -c 'cat > /tmp/recorded.mp4'
    n ffprobe -v error -show_entries stream=codec_name -of json /tmp/recorded.mp4 |
      jq -e '(.streams | any(.codec_name == "aac")) and (.streams | any(.codec_name == "h264"))' >/dev/null
    n ffmpeg -hide_banner -loglevel error -xerror -i /tmp/recorded.mp4 \
      -map 0:v:0 -map 0:a:0 -c:v rawvideo -c:a pcm_s16le -t 2 -f null -
    n ffmpeg -hide_banner -loglevel error -xerror -ss 4 -i /tmp/recorded.mp4 \
      -map 0:v:0 -map 0:a:0 -c:v rawvideo -c:a pcm_s16le -t 1 \
      -progress pipe:1 -f null - > "$scratch/seek-progress.txt"
    awk -F= '$1 == "out_time_us" && $2 > 500000 { ok=1 } END { exit !ok }' "$scratch/seek-progress.txt"
    printf '%s\n' 'Bundled FFmpeg played the recording and sought to four seconds with decoded output'
    f curl -fsS -b "$cookie" -H 'Range: bytes=0-63' -o /dev/null -w 'Playback range HTTP %{http_code}\n' "$base$segment" | grep '206'
    exit 0
  fi
  sleep 1
done
printf '%s\n' 'No finalized and decodable fixture recording' >&2
exit 1
