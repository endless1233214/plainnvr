#!/bin/bash
set -euo pipefail
cd /qa
printf '%s\n' 'XZ_ORDINARY_QUALIFICATION_START'
dpkg -i /packages/liblzma5_5.8.1-1+deb13u2+plainnvr1_amd64.deb /packages/xz-utils_5.8.1-1+deb13u2+plainnvr1_amd64.deb
test -z "$(dpkg --audit)"
dpkg-query -W -f='${Package} ${Version} ${Architecture}\n' liblzma5 xz-utils
ldd ./ordinary-api
./ordinary-api
LD_LIBRARY_PATH=/qa/udeb/usr/lib/x86_64-linux-gnu ./ordinary-api
for i in $(seq 1 200);do printf 'PlainNVR normal camera configuration and recording metadata line %s\n' "$i";done > payload.txt
cp /usr/bin/true payload.bin
for payload in payload.txt payload.bin;do
 xz --threads=1 --check=crc64 --stdout "$payload" > "$payload.new.xz"
 LD_LIBRARY_PATH=/qa/old ./old/xz --decompress --stdout "$payload.new.xz" > decoded
 cmp "$payload" decoded
 LD_LIBRARY_PATH=/qa/old ./old/xz --threads=1 --stdout "$payload" > "$payload.old.xz"
 xz --decompress --stdout "$payload.old.xz" > decoded
 cmp "$payload" decoded
 printf 'PASS bidirectional old/new XZ interoperability %s\n' "$payload"
done
xz --threads=1 --x86 --lzma2 --stdout payload.bin > native-bcj.xz
xz --decompress --stdout native-bcj.xz > decoded
cmp payload.bin decoded
LD_LIBRARY_PATH=/qa/old ./old/xz --decompress --stdout native-bcj.xz > decoded
cmp payload.bin decoded
printf '%s\n' 'PASS ordinary native executable BCJ roundtrip with new and old decoders'
xz --format=lzma --stdout payload.txt > ordinary.lzma
xz --decompress --stdout ordinary.lzma > decoded
cmp payload.txt decoded
printf '%s\n' 'PASS ordinary LZMA-alone roundtrip'
mkdir -p fixture/DEBIAN fixture/usr/share/plainnvr-fixture
printf 'Package: plainnvr-xz-fixture\nVersion: 1.0\nArchitecture: all\nMaintainer: Fixture <fixture@example.invalid>\nDescription: Ordinary package interoperability fixture\n' > fixture/DEBIAN/control
cp payload.txt fixture/usr/share/plainnvr-fixture/content.txt
dpkg-deb -Zxz --threads-max=1 --build fixture fixture.deb
dpkg-deb -x fixture.deb extracted
cmp payload.txt extracted/usr/share/plainnvr-fixture/content.txt
printf '%s\n' 'PASS installed dpkg-deb ordinary XZ archive create/extract'
sha256sum /usr/lib/x86_64-linux-gnu/liblzma.so.5.8.1 /usr/bin/xz /qa/udeb/usr/lib/x86_64-linux-gnu/liblzma.so.5.8.1 ./ordinary-api ./ordinary-api.c > runtime-SHA256SUMS
cat runtime-SHA256SUMS
printf '%s\n' 'XZ_ORDINARY_QUALIFICATION_PASS'
