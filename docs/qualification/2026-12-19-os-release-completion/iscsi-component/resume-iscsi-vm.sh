#!/bin/bash
set -euo pipefail
base=/mnt/d/PlainNVR-024-release-completion-2026-12-19
out="$base/iscsi-review/vm"
args=(-i /home/endless/.local/share/plainnvr-r24/vm-ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o HostKeyAlias='[127.0.0.1]:44926' -o "UserKnownHostsFile=$base/browser-vm/known-hosts")
remote=$(cat "$out/remote-directory.txt")
scp "${args[@]}" -P44929 "$base/iscsi-vm-inner.sh" plainnvr-admin@127.0.0.1:"$remote/"
ssh "${args[@]}" -p44929 plainnvr-admin@127.0.0.1 "sudo -n bash -s -- '$remote'" <<'QUALIFY'
set -euo pipefail
test "$(cat /sys/class/dmi/id/sys_vendor)" = QEMU
cd "$1"
test -f before.json
test ! -e /etc/iscsi
test ! -e /var/lib/iscsi
mkdir /etc/iscsi /var/lib/iscsi
trap 'rmdir /etc/iscsi /var/lib/iscsi' EXIT
cp ordinary.txt first-preflight.txt
unshare --mount --net --propagation private bash iscsi-vm-inner.sh "$PWD" > ordinary.txt 2>&1
dpkg-query -W > packages-after.txt
cmp packages-before.txt packages-after.txt
test "$(systemctl show plainnvr.service -p MainPID --value)" = "$(cat backend-pid-before.txt)"
python3 preserve.py after
chown plainnvr-admin:plainnvr-admin ./*.json ./*.txt
QUALIFY
scp "${args[@]}" -P44929 plainnvr-admin@127.0.0.1:"$remote/*.json" plainnvr-admin@127.0.0.1:"$remote/*.txt" "$out/"
