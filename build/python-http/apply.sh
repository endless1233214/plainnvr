#!/bin/sh
set -eu

test "$PYTHON_VERSION" = 3.14.11
client=/usr/local/lib/python3.14/http/client.py
before=922e97c46c5aa11c8e740b04fa6067a70387e990515f2eede82f9ba4463b8efd
patch_hash=6caa75396bd99250d0e0f1f2359c6d3707ee37666f100988bd7234a4105d6c99
after=3b84db73b3554288c19dde9d73df2fb92803e68af6b4357e99c70ed4097aa44a

printf '%s  %s\n' "$before" "$client" | sha256sum -c -
printf '%s  %s\n' "$patch_hash" /build/client-3.14.11.patch | sha256sum -c -
patch -d /usr/local/lib/python3.14/http -p1 --batch --fuzz=0 -i /build/client-3.14.11.patch
printf '%s  %s\n' "$after" "$client" | sha256sum -c -
python -I /build/test-client.py

install -D -m 0644 "$client" "/runtime$client"
install -D -m 0644 /build/client-3.14.11.patch /runtime/usr/share/plainnvr/python-http/client-3.14.11.patch
install -D -m 0644 /build/test-client.py /runtime/usr/share/plainnvr/python-http/test-client.py
printf 'python_version=3.14.11\nupstream_3_14_commit=482f7470ec8d0fc17be8c6ca02449ef38912a63d\noriginal_sha256=%s\npatch_sha256=%s\npatched_sha256=%s\n' \
    "$before" "$patch_hash" "$after" > /runtime/usr/share/plainnvr/python-http/provenance.txt
