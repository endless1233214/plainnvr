#!/bin/sh
set -eu

version='1:10.6p2-1~bpo13+1'
test "$#" -eq 1
destination=$(realpath -e "$1")
state=$(mktemp -d)
trap 'rm -rf -- "$state"' EXIT
chmod 755 "$state"
mkdir -p "$state/lists/partial"
cat > "$state/backports.list" <<'EOF'
deb [signed-by=/usr/share/keyrings/debian-archive-keyring.pgp] http://deb.debian.org/debian trixie-backports main/debian-installer
EOF
backports_apt() {
    apt-get -o "Dir::Etc::sourcelist=$state/backports.list" -o Dir::Etc::sourceparts=- \
        -o "Dir::State::lists=$state/lists" "$@"
}
backports_apt update
mkdir "$state/downloads"
chown _apt:root "$state/downloads"
cd "$state/downloads"
backports_apt download "openssh-client-udeb=$version" "openssh-server-udeb=$version"
for package in openssh-client-udeb openssh-server-udeb; do
    set -- "$package"_*.udeb
    test "$#" -eq 1
    test "$(dpkg-deb -f "$1" Version)" = "$version"
    test "$(dpkg-deb -f "$1" Architecture)" = amd64
    case "$package" in
        openssh-client-udeb) sha=67bc7d752d69616e9d10f93e1737e70474243be088863ac1d72e438a41c57200 ;;
        openssh-server-udeb) sha=140991afc134897e48d966b5cfcaf18c63caa01da00d30fa34ad8052eeed9168 ;;
    esac
    printf '%s  %s\n' "$sha" "$1" | sha256sum -c -
    install -m 0644 "$1" "$destination/"
done