#!/bin/sh
# Build the exact CPython extension against the authenticated, patched Expat.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
work=/tmp/plainnvr-python-expat
mkdir "$work"
trap 'rm -rf -- "$work"' EXIT
cd "$work"
export CFLAGS='-O2 -g0'

test "$PYTHON_VERSION" = 3.14.11
python_sha256=700b6544c39dab58dcde2d9358e77a3408995aa1bf9fa6eb51105432fe4e6335
test "$PYTHON_SHA256" = "$python_sha256"
python_url=https://www.python.org/ftp/python/3.14.11/Python-3.14.11.tar.xz
curl -fsSL --retry 3 -o python.tar.xz "$python_url"
printf '%s  %s\n' "$python_sha256" python.tar.xz | sha256sum -c -

expat_url=https://github.com/libexpat/libexpat/releases/download/R_2_11_0/expat-2.11.0.tar.xz
curl -fsSL --retry 3 -o expat.tar.xz "$expat_url"
curl -fsSL --retry 3 -o expat.tar.xz.asc "$expat_url.asc"
curl -fsSL --retry 3 -o expat-key.asc \
    https://keys.openpgp.org/vks/v1/by-fingerprint/CB8DE70A90CFBF6C3BF5CC5696262ACFFBD3AEC6
sh "$here/prepare.sh" expat.tar.xz expat.tar.xz.asc expat-key.asc "$work/expat"

(
    cd expat
    ./configure --prefix="$work/expat-install" --disable-static --without-docbook --without-examples --without-xmlwf
    make -j4
    make check -j4
    make install
)

extension=$(python -I -c 'import pyexpat; print(pyexpat.__file__)')
suffix=$(python -I -c 'import sysconfig; print(sysconfig.get_config_var("EXT_SUFFIX"))')
libdir=/usr/local/lib/plainnvr-expat
mkdir python
tar -xf python.tar.xz -C python --strip-components=1
(
    cd python
    LIBEXPAT_CFLAGS="-I$work/expat-install/include" \
    LIBEXPAT_LDFLAGS="-L$work/expat-install/lib -Wl,-rpath,$libdir -lexpat" \
        ./configure --enable-shared --with-system-expat --without-ensurepip
    make -j4 "Modules/pyexpat$suffix"
    readelf -d "Modules/pyexpat$suffix" | grep -F 'Shared library: [libexpat.so.1]'
    install -D -m 0644 "Modules/pyexpat$suffix" "/runtime$extension"
)

mkdir -p "/runtime$libdir" /runtime/usr/share/plainnvr/python-expat
cp -P "$work/expat-install/lib/"libexpat.so.1* "/runtime$libdir/"
provenance=/runtime/usr/share/plainnvr/python-expat
cp expat/plainnvr-upstream-signature.log expat/plainnvr-patches.lock "$provenance/"
printf '%s  %s\n' "$python_sha256" Python-3.14.11.tar.xz > "$provenance/cpython-source.sha256"
