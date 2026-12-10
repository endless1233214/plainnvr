#!/bin/sh
set -eu

# The boot images are built from Debian's stable installer source and a
# matching security kernel. The caller supplies the four verified images.
boot=$(realpath -e "$1")
mirror=$2
root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
. "$root/kernel-lock.conf"
cache=cache/installer_debian-installer
(
    cd "$boot"
    sha256sum -c boot-SHA256SUMS
)
mkdir -p "$cache" config/packages.binary

for path in cdrom/vmlinuz cdrom/initrd.gz cdrom/gtk/vmlinuz cdrom/gtk/initrd.gz; do
    test -s "$boot/$path"
    url="$mirror/dists/trixie/main/installer-amd64/current/images/$path"
    cp "$boot/$path" "$cache/$(printf '%s' "$url" | tr / _)"
done
cmp "$boot/cdrom/vmlinuz" "$boot/cdrom/gtk/vmlinuz"
file -b "$boot/cdrom/vmlinuz" | grep -F "version $kernel_abi "
for path in cdrom/initrd.gz cdrom/gtk/initrd.gz; do
    gzip -dc "$boot/$path" | cpio -it > "di-$(printf '%s' "$path" | tr / _).paths"
    actual=$(sed -n 's#^usr/lib/modules/\([^/]*\).*#\1#p' "di-$(printf '%s' "$path" | tr / _).paths" | sort -u)
    test "$actual" = "$kernel_abi"
done

# live-build's stable udeb source lacks trixie-security. Supplement the
# offline pool with Debian-authenticated kernel udebs at the tested ABI.
state=$(mktemp -d)
trap 'rm -rf -- "$state"' EXIT
mkdir -p "$state/lists/partial"
chmod 755 "$state"
cat > "$state/security.list" <<'EOF'
deb [signed-by=/usr/share/keyrings/debian-archive-keyring.pgp] http://deb.debian.org/debian-security trixie-security main/debian-installer
EOF
security_apt() {
    tool=$1
    shift
    "$tool" -o "Dir::Etc::sourcelist=$state/security.list" -o Dir::Etc::sourceparts=- \
        -o "Dir::State::lists=$state/lists" "$@"
}
security_apt apt-get update
# DSA-6690-1: authenticate the fixed wpa udeb and the matching OpenSSL udebs
# from the same Trixie security index used for the installer kernel.
mkdir "$state/wifi"
(
    cd "$state/wifi"
    while read -r name version format hash; do
        test "$format" = udeb
        security_apt apt-get download "$name=$version"
        set -- "${name}_"*_amd64.udeb
        test "$#" -eq 1
        test -f "$1"
        canonical="${name}_${version#*:}_amd64.udeb"
        if [ "$1" != "$canonical" ]; then mv -- "$1" "$canonical"; fi
    done < "$root/wifi-security.lock"
)
sh "$root/security-packages.sh" "$root/wifi-security.lock" stage "$state/wifi" udeb config/packages.binary
modules=$(security_apt apt-cache pkgnames | grep -F -- "-$kernel_abi-di" | sort -u)
test -n "$modules"
(
    cd config/packages.binary
    for package in $modules; do
        security_apt apt-get download "$package=$kernel_version"
    done
    test -s "kernel-image-$kernel_abi-di"_*.udeb
    sha256sum -- ./*.udeb
)
