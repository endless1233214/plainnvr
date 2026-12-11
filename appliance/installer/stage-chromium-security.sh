#!/bin/sh
set -eu

# Fetch only the locked, Debian-signed Trixie security packages for the kiosk.
root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
state=$(mktemp -d)
trap 'rm -rf -- "$state"' EXIT
mkdir -p "$state/lists/partial" "$state/packages"
chmod 755 "$state"
cat > "$state/security.list" <<'EOF'
deb [signed-by=/usr/share/keyrings/debian-archive-keyring.pgp] https://security.debian.org/debian-security trixie-security main
EOF
security_apt() {
    tool=$1
    shift
    "$tool" -o "Dir::Etc::sourcelist=$state/security.list" -o Dir::Etc::sourceparts=- \
        -o "Dir::State::lists=$state/lists" "$@"
}
security_apt apt-get update
(
    cd "$state/packages"
    while read -r name version format hash; do
        test "$format" = deb
        security_apt apt-get download "$name=$version"
    done < "$root/chromium-security.lock"
)
sh "$root/security-packages.sh" "$root/chromium-security.lock" stage "$state/packages" deb config/packages.chroot
sh "$root/security-packages.sh" "$root/chromium-security.lock" stage "$state/packages" deb config/packages.binary
