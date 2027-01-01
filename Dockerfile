# Build media dependencies from pinned source with an auditable dependency lock.
ARG PYTHON_IMAGE=docker.io/library/python:3.14.11-alpine3.24@sha256:b8f5174b16f934d2047c97e786a23feea51dd7e91b157ed72338bc3d0a26aee5
ARG GO_IMAGE=docker.io/library/golang:1.27.5-alpine3.24@sha256:36cfc34f83827376c65008785f9be4be7928cfc9ac6c211f891b5380c15e4f5c
FROM ${GO_IMAGE} AS go-build
ENV GOTOOLCHAIN=local
RUN test "$(go env GOVERSION)" = go1.27.5

FROM go-build AS tapoctl-build
WORKDIR /src
COPY build/tapoctl/ ./
RUN go test ./... \
    && go list -deps . > /compiled-packages.txt \
    && CGO_ENABLED=0 go build -mod=readonly -trimpath -o /plainnvr-tapoctl .

FROM go-build AS go2rtc-build
RUN apk add --no-cache curl patch \
    && curl --fail --location --retry 5 --retry-delay 2 --retry-all-errors \
      --output /tmp/go2rtc.tar.gz \
      https://codeload.github.com/AlexxIT/go2rtc/tar.gz/refs/tags/v1.9.14 \
    && echo "e3d59e553dfd0085889a2956281cfc0fd78bb7b4d6269d1c90c217d2ffcf2c7b  /tmp/go2rtc.tar.gz" | sha256sum -c - \
    && mkdir /src && tar -xzf /tmp/go2rtc.tar.gz -C /src --strip-components=1
WORKDIR /src
COPY build/go2rtc/go.mod build/go2rtc/go.sum ./
COPY build/go2rtc/rtsp-message-bounds.patch /rtsp-message-bounds.patch
COPY build/go2rtc/rtsp-regressions.patch /rtsp-regressions.patch
COPY build/go2rtc/mjpeg-fragment-bounds.patch /mjpeg-fragment-bounds.patch
COPY build/go2rtc/write-provenance.sh /write-go2rtc-provenance.sh
COPY build/go2rtc/expr-budget-regression_test.go /src/plainnvr_expr_budget_test.go
RUN patch -p1 --batch --forward --fuzz=0 < /rtsp-message-bounds.patch \
    && patch -p1 --batch --forward --fuzz=0 < /rtsp-regressions.patch \
    && patch -p1 --batch --forward --fuzz=0 < /mjpeg-fragment-bounds.patch
RUN go mod download && go mod verify \
    && go test -mod=readonly ./internal/webrtc ./internal/hls ./internal/rtsp ./pkg/webrtc ./pkg/rtsp ./pkg/tcp ./pkg/bubble ./pkg/multitrans ./pkg/mjpeg \
    && CGO_ENABLED=0 go test -mod=readonly -run '^TestPlainNVRExpr' . \
    && go list -deps . > /compiled-packages.txt \
    && ! grep -q '^golang.org/x/crypto/openpgp' /compiled-packages.txt \
    && CGO_ENABLED=0 go build -mod=readonly -trimpath -o /go2rtc . \
    && sh /write-go2rtc-provenance.sh /go2rtc /rtsp-message-bounds.patch /mjpeg-fragment-bounds.patch /rtsp-regressions.patch > /go2rtc-build.txt
COPY build/go2rtc/collect-licenses.sh /collect-licenses.sh
RUN sh /collect-licenses.sh

FROM alpine:3.24 AS ffmpeg-build
RUN apk add --no-cache build-base curl nasm pkgconf openssl-dev \
    && curl --fail --location --retry 5 --retry-delay 2 --retry-all-errors \
      --output /tmp/ffmpeg.tar.xz \
      https://ffmpeg.org/releases/ffmpeg-9.0.3.tar.xz \
    && echo "ca9648b3add91f598ae8fecdddc18d8e58adc210efff22fd14a3ed39664aa7da  /tmp/ffmpeg.tar.xz" | sha256sum -c - \
    && mkdir /src && tar -xJf /tmp/ffmpeg.tar.xz -C /src --strip-components=1
WORKDIR /src
COPY build/ffmpeg/configure.sh /configure.sh
COPY build/ffmpeg/mov-seek-bounds.patch /mov-seek-bounds.patch
COPY build/ffmpeg/test-mov-seek-bounds.sh /test-mov-seek-bounds.sh
COPY build/ffmpeg/color-map-primaries-validation.patch /color-map-primaries-validation.patch
COPY build/ffmpeg/hflip-odd-bayer.patch /hflip-odd-bayer.patch
COPY build/ffmpeg/check-advisory-filters.sh /check-advisory-filters.sh
COPY build/ffmpeg/test-color-map-primaries.sh build/ffmpeg/test-hflip-odd-bayer.c /build/ffmpeg/
COPY build/ffmpeg/fixtures/h264-primaries13.mkv /build/ffmpeg/fixtures/
RUN sed -i 's/\r$//' /configure.sh /test-mov-seek-bounds.sh \
      /check-advisory-filters.sh /build/ffmpeg/test-color-map-primaries.sh \
    && patch -p1 --batch --forward --fuzz=0 < /mov-seek-bounds.patch \
    && sh /test-mov-seek-bounds.sh \
    && patch -p1 --batch --forward --fuzz=0 < /color-map-primaries-validation.patch \
    && patch -p1 --batch --forward --fuzz=0 < /hflip-odd-bayer.patch
RUN sh /configure.sh \
    && sh /check-advisory-filters.sh config_components.h \
    && sh /build/ffmpeg/test-color-map-primaries.sh /opt/ffmpeg/bin/ffmpeg
RUN apk add --no-cache zlib-dev bzip2-dev xz-dev \
    && cc -I/opt/ffmpeg/include /build/ffmpeg/test-hflip-odd-bayer.c \
      -Wl,--start-group /opt/ffmpeg/lib/*.a -Wl,--end-group \
      -lm -pthread -lssl -lcrypto -lz -lbz2 -llzma -o /tmp/test-hflip-odd-bayer \
    && /tmp/test-hflip-odd-bayer

FROM ${PYTHON_IMAGE} AS python-expat-build
RUN apk add --no-cache bash build-base curl gnupg linux-headers pkgconf
COPY build/python-expat/*.sh build/expat-security/patches.lock /build/python-expat/
COPY build/expat-security/patches/ /build/python-expat/patches/
RUN sh /build/python-expat/build-extension.sh

FROM ${PYTHON_IMAGE} AS python-http-build
RUN apk add --no-cache patch
COPY build/python-http/ /build/
RUN sh /build/apply.sh

FROM ${PYTHON_IMAGE} AS python-runtime
COPY --from=python-expat-build /runtime/ /
COPY --from=python-http-build /runtime/ /

FROM python-runtime
RUN apk add --no-cache 'busybox>=1.37.0-r35' 'busybox-binsh>=1.37.0-r35' 'ssl_client>=1.37.0-r35' 'libssl3>=3.5.10-r0' 'libcrypto3>=3.5.10-r0' 'zlib>=1.4-r0' 'sqlite-libs>=3.54.1-r2' ca-certificates tzdata \
    && python -m pip uninstall -y pip
COPY --from=go2rtc-build /go2rtc /usr/local/bin/go2rtc
COPY --from=go2rtc-build /go2rtc-build.txt /usr/share/plainnvr/go2rtc-build.txt
COPY --from=tapoctl-build /plainnvr-tapoctl /usr/local/bin/plainnvr-tapoctl
COPY --from=ffmpeg-build /opt/ffmpeg/bin /usr/local/bin/
COPY --from=ffmpeg-build /src/COPYING.LGPLv3 /usr/share/licenses/ffmpeg/COPYING.LGPLv3
COPY --from=go2rtc-build /licenses /usr/share/licenses/go2rtc/
COPY --from=go2rtc-build /compiled-packages.txt /usr/share/plainnvr/go2rtc-compiled-packages.txt
COPY --from=tapoctl-build /compiled-packages.txt /usr/share/plainnvr/tapoctl-compiled-packages.txt
COPY --from=ffmpeg-build /src/config_components.h /usr/share/plainnvr/ffmpeg-config-components.h
COPY build/ffmpeg/configure.sh /usr/share/plainnvr/ffmpeg-configure.sh

WORKDIR /app

COPY app /app/app
COPY static /app/static
RUN chmod -R a+rX /app/app /app/static \
    && mkdir -p /data /recordings && chown 568:568 /data /recordings

ENV NVR_HOST=0.0.0.0 \
    NVR_PORT=8787 \
    NVR_DATA_DIR=/data \
    NVR_RECORDINGS_DIR=/recordings \
    NVR_STATIC_DIR=/app/static

EXPOSE 8787 8554 8555/tcp 8555/udp

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import os, urllib.request; port = os.environ.get('NVR_PORT', '8787'); urllib.request.urlopen(f'http://127.0.0.1:{port}/api/health', timeout=3).read()" || exit 1

USER 568:568

CMD ["python", "/app/app/server.py"]
