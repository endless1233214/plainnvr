#!/bin/sh
set -eu

# The boot images are built from Debian's stable installer source and a
# matching security kernel. The caller supplies the four verified images.
boot=$(realpath -e "$1")
mirror=$2
abi=6.12.118+deb13-amd64
version=6.12.118-1
cache=cache/installer_debian-installer
mkdir -p "$cache" config/packages.binary

for path in cdrom/vmlinuz cdrom/initrd.gz cdrom/gtk/vmlinuz cdrom/gtk/initrd.gz; do
    test -s "$boot/$path"
    url="$mirror/dists/trixie/main/installer-amd64/current/images/$path"
    cp "$boot/$path" "$cache/$(printf '%s' "$url" | tr / _)"
done
cmp "$boot/cdrom/vmlinuz" "$boot/cdrom/gtk/vmlinuz"
file -b "$boot/cdrom/vmlinuz" | grep -F "version $abi "
for path in cdrom/initrd.gz cdrom/gtk/initrd.gz; do
    gzip -dc "$boot/$path" | cpio -it > "di-$(printf '%s' "$path" | tr / _).paths"
    actual=$(sed -n 's#^usr/lib/modules/\([^/]*\).*#\1#p' "di-$(printf '%s' "$path" | tr / _).paths" | sort -u)
    test "$actual" = "$abi"
done

# live-build's stable udeb source lacks trixie-security. Supplement the
# offline pool with Debian-authenticated kernel udebs at the tested ABI.
state=$(mktemp -d)
trap 'rm -rf -- "$state"' EXIT
mkdir -p "$state/lists/partial"
chmod 755 "$state"
cat > "$state/security.list" <<'EOF'
deb [signed-by=/usr/share/keyrings/debian-archive-keyring.gpg] http://deb.debian.org/debian-security trixie-security main/debian-installer
EOF
security_apt() {
    tool=$1
    shift
    "$tool" -o "Dir::Etc::sourcelist=$state/security.list" -o Dir::Etc::sourceparts=- \
        -o "Dir::State::lists=$state/lists" "$@"
}
security_apt apt-get update
modules=$(security_apt apt-cache pkgnames | grep -F -- "-$abi-di" | sort -u)
test -n "$modules"
(
    cd config/packages.binary
    for package in $modules; do
        security_apt apt-get download "$package=$version"
    done
    test -s "kernel-image-$abi-di"_*.udeb
    sha256sum -- ./*.udeb
)
