#!/bin/bash
set -euo pipefail
# Use the clean factory root from build-iso.sh, never an installed appliance.
script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
qualification=false
if [ "${1:-}" = "--qualification" ]; then
  qualification=true
  shift
fi
if [ "$#" != 4 ]; then
  echo "Usage: $0 [--qualification] factory-root signing-cert signing-key new-output-directory" >&2
  exit 1
fi
root=$(realpath -e "$1")
python3 "$script_dir/../debian/check-no-cores.py" "$root"
cert=$(realpath -e "$2")
key=$(realpath -e "$3")
out=$(realpath -m "$4")
test ! -e "$out"
test -f "$root/usr/lib/plainnvr/update/VERSION"
test -x "$root/usr/lib/plainnvr/update/boot.py"
test -x "$root/usr/lib/plainnvr/update/hook.py"
test ! -e "$root/etc/plainnvr/setup-complete"
test ! -e "$root/etc/plainnvr/runtime.env"
test ! -e "$root/etc/plainnvr/ab.json"
test ! -e "$root/etc/plainnvr/authorized_keys"
test ! -e "$root/etc/plainnvr/smb.credentials"
test ! -e "$root/var/lib/plainnvr/nvr.sqlite3"
test -z "$(find "$root/etc/ssh" -name 'ssh_host_*key' -print -quit)"
test ! -s "$root/etc/machine-id"
grep -Fx 'plainnvr:x:50000:50000::/var/lib/plainnvr:/usr/sbin/nologin' "$root/etc/passwd"
grep -Fx 'plainnvr:x:50000:' "$root/etc/group"
factory_cert="$root/usr/lib/plainnvr/update/release.pem"
if "$qualification"; then
  cmp "$script_dir/release.pem" "$factory_cert"
  fingerprint() { openssl x509 -in "$1" -outform DER | sha256sum; }
  test "$(fingerprint "$cert")" != "$(fingerprint "$factory_cert")"
  bundle_suffix=.CI-TEST
else
  cmp "$cert" "$factory_cert"
  bundle_suffix=
fi
version=$(cat "$root/usr/lib/plainnvr/update/VERSION")
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
security="$root/usr/lib/plainnvr/installer"
sh "$security/security-packages.sh" "$security/security-packages.lock" root "$root/var/lib/dpkg"
sh "$security/security-packages.sh" "$security/chromium-security.lock" root "$root/var/lib/dpkg"
sh "$security/check-rauc-policy.sh" "$root"
mkdir -p "$out/content" "$out/security-inventory"
chroot "$root" sh /usr/lib/plainnvr/installer/security-packages.sh \
    /usr/lib/plainnvr/installer/security-packages.lock expat-runtime > "$out/security-inventory/rauc-python-expat.txt"
chroot "$root" sh /usr/lib/plainnvr/installer/security-packages.sh \
    /usr/lib/plainnvr/installer/security-packages.lock python-http-runtime > "$out/security-inventory/rauc-python-http.txt"
cp "$root/usr/lib/plainnvr/update/"{hook,common,slots,identity}.py "$out/content/"
chmod 755 "$out/content/hook.py"
tar --numeric-owner --acls --xattrs --one-file-system -C "$root" \
  --exclude='./dev/*' --exclude='./proc/*' --exclude='./sys/*' --exclude='./run/*' \
  --exclude='./tmp/*' --exclude='./var/tmp/*' --exclude='./persist/*' \
  --exclude='./var/lib/plainnvr/*' --exclude='./var/lib/plainnvr-setup/*' \
  --exclude='./var/lib/plainnvr-control/*' --exclude='./var/log/*' \
  --exclude='./var/lib/systemd/coredump/*' \
  --exclude='./var/cache/apt/archives/*' --exclude='./var/lib/apt/lists/*' \
  -czf "$out/content/rootfs.tar.gz" .
tar -xOzf "$out/content/rootfs.tar.gz" ./var/lib/dpkg/status > "$out/security-inventory/status"
tar -xOzf "$out/content/rootfs.tar.gz" ./usr/share/dbus-1/system.d/de.pengutronix.rauc.conf |
  cmp - "$root/usr/share/dbus-1/system.d/de.pengutronix.rauc.conf"
sh "$security/security-packages.sh" "$security/security-packages.lock" root "$out/security-inventory" > "$out/security-inventory/rauc-security-packages.txt"
sh "$security/security-packages.sh" "$security/chromium-security.lock" root "$out/security-inventory" > "$out/security-inventory/rauc-chromium-packages.txt"
sh "$security/check-kernel-packages.sh" "$out/security-inventory" > "$out/security-inventory/rauc-kernel-packages.txt"
tar -tzf "$out/content/rootfs.tar.gz" > "$out/security-inventory/rauc-rootfs-members.txt"
if grep -E '^\./var/lib/systemd/coredump/.+' "$out/security-inventory/rauc-rootfs-members.txt"; then
  echo 'Collected diagnostics found in RAUC payload.' >&2
  exit 1
fi
. "$security/kernel-lock.conf"
grep -Fx "./boot/vmlinuz-$kernel_abi" "$out/security-inventory/rauc-rootfs-members.txt"
cat > "$out/content/manifest.raucm" <<EOF
[update]
compatible=plainnvr-os-amd64-ab-v1
version=$version
description=PlainNVR OS $version
[bundle]
format=verity
[hooks]
filename=hook.py
hooks=install-check
[image.rootfs]
filename=rootfs.tar.gz
hooks=post-install
[meta.plainnvr]
state-schema=1
EOF
bundle="plainnvr-os-$version-amd64$bundle_suffix.raucb"
rauc bundle --cert="$cert" --key="$key" --signing-keyring="$cert" \
  "$out/content" "$out/$bundle"
rauc --keyring="$cert" info --output-format=json "$out/$bundle" > "$out/bundle-info.json"
(cd "$out"; sha256sum "$bundle" > SHA256SUMS)
