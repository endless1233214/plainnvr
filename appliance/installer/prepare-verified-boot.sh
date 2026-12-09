#!/bin/sh
set -eu

# Run in a disposable Trixie amd64 builder with apt, dpkg-dev and build-essential.
root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
. "$root/kernel-lock.conf"
test "$(dpkg --print-architecture)" = amd64
grep -qx VERSION_CODENAME=trixie /etc/os-release
test "$#" -eq 2
packages=$(realpath -e "$2")
case "$1" in /*) ;; *) echo "Use an absolute output path." >&2; exit 2 ;; esac
test ! -e "$1"
output=$1

scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
chmod 755 "$scratch"
mkdir -p "$scratch/lists/partial"
cat > "$scratch/kernel-sources.list" <<'EOF'
deb [signed-by=/usr/share/keyrings/debian-archive-keyring.pgp] http://deb.debian.org/debian-security trixie-security main main/debian-installer
EOF
security_apt() {
    command=$1
    shift
    "$command" -o "Dir::Etc::sourcelist=$scratch/kernel-sources.list" -o Dir::Etc::sourceparts=- \
        -o "Dir::State::lists=$scratch/lists" "$@"
}
security_apt apt-get update
missing=0
modules=$(security_apt apt-cache pkgnames | sort -u | grep -F -- "-modules-$kernel_abi-di" || :)
for package in linux-image-amd64 linux-headers-amd64 "linux-image-$kernel_abi" \
               "linux-headers-$kernel_abi" "linux-headers-${kernel_abi%-amd64}-common" \
               "kernel-image-$kernel_abi-di" $modules; do
    if ! security_apt apt-cache show "$package=$kernel_version" 2>/dev/null | grep -qx "Version: $kernel_version"; then
        printf 'Authenticated Trixie security is missing %s=%s\n' "$package" "$kernel_version" >&2
        missing=1
    fi
done
if [ -z "$modules" ]; then
    printf 'Authenticated Trixie security is missing module udebs for %s at %s\n' "$kernel_abi" "$kernel_version" >&2
    missing=1
fi
test "$missing" -eq 0

# Usual signed stable, updates and security sources must include deb-src.
installer_version=20250803+deb13u8
apt-get update
apt-get build-dep -y --no-install-recommends "debian-installer=$installer_version"
apt-get install -y --no-install-recommends "linux-image-$kernel_abi=$kernel_version"
cd "$scratch"
apt-get source "debian-installer=$installer_version"
cd "debian-installer-$installer_version/build"
sh "$root/security-packages.sh" "$root/security-packages.lock" stage "$packages" udeb localudebs
# A custom list replaces the generated list, including its localudebs entry.
# Only the checksum-verified staging directory is trusted locally.
cat > sources.list.udeb.local <<EOF
deb [trusted=yes] copy:$(pwd)/ localudebs/
deb [signed-by=/usr/share/keyrings/debian-archive-keyring.pgp] http://deb.debian.org/debian trixie main/debian-installer
deb [signed-by=/usr/share/keyrings/debian-archive-keyring.pgp] http://deb.debian.org/debian-security trixie-security main/debian-installer
EOF
awk '$3 == "udeb" {
    printf "Package: %s\nPin: version %s\nPin-Priority: 1001\n\n", $1, $2
}' "$root/security-packages.lock" "$root/wifi-security.lock" > preferences.udeb.local
for image in isolinux gtk; do
    make "build_cdrom_$image" "LINUX_KERNEL_ABI=${kernel_abi%-amd64}"
done
cmp dest/cdrom/vmlinuz dest/cdrom/gtk/vmlinuz
for image in dest/cdrom/initrd.gz dest/cdrom/gtk/initrd.gz; do
    case "$image" in */gtk/*) profile=gtk ;; *) profile=text ;; esac
    gzip -dc "$image" | cpio -it > "$scratch/initrd.paths"
    actual=$(sed -n 's#^usr/lib/modules/\([^/]*\).*#\1#p' "$scratch/initrd.paths" | sort -u)
    test "$actual" = "$kernel_abi"
    gzip -dc "$image" | cpio -i --to-stdout var/lib/dpkg/status > "$scratch/initrd.status"
    sh "$root/security-packages.sh" "$root/security-packages.lock" initrd-status "$scratch/initrd.status" "$profile"
    # Both profiles include OpenSSL. The Wi-Fi udeb can be loaded by anna from
    # the sealed offline pool when a wireless adapter is selected.
    python3 "$root/check-wifi-installer.py" initrd "$profile" "$scratch/initrd.status"
done

mkdir "$output"
cp -R dest/cdrom "$output/"
(cd "$scratch"; sha256sum -- *.dsc *.tar.*) > "$output/source-SHA256SUMS"
(cd "$output"; sha256sum cdrom/vmlinuz cdrom/initrd.gz cdrom/gtk/vmlinuz cdrom/gtk/initrd.gz) > "$output/boot-SHA256SUMS"