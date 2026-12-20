#!/bin/bash
set -euo pipefail
base=/mnt/d/PlainNVR-024-release-completion-2026-12-19
out="$base/iscsi-review/vm"
args=(-i /home/endless/.local/share/plainnvr-r24/vm-ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o HostKeyAlias='[127.0.0.1]:44926' -o "UserKnownHostsFile=$base/browser-vm/known-hosts")
remote=$(cat "$out/remote-directory.txt")
ssh "${args[@]}" -p44929 plainnvr-admin@127.0.0.1 "sudo -n bash -s -- '$remote'" <<'QUALIFY'
set -euo pipefail
test "$(cat /sys/class/dmi/id/sys_vendor)" = QEMU
cd "$1"
grep -Fx 'PASS ordinary exact-udeb discovery, persistence, configuration readback; no login or block device.' ordinary.txt
test ! -e /etc/iscsi
test ! -e /var/lib/iscsi
test -z "$(pgrep -x iscsid || true)"
test -z "$(pgrep -x tgtd || true)"
dpkg-query -W > packages-after.txt
cmp packages-before.txt packages-after.txt
test "$(systemctl show plainnvr.service -p MainPID --value)" = "$(cat backend-pid-before.txt)"
python3 preserve.py after
systemctl is-active plainnvr.service plainnvr-kiosk@tty1.service
chown plainnvr-admin:plainnvr-admin ./*.json ./*.txt ./*.log
QUALIFY
scp "${args[@]}" -P44929 plainnvr-admin@127.0.0.1:"$remote/*.json" plainnvr-admin@127.0.0.1:"$remote/*.txt" plainnvr-admin@127.0.0.1:"$remote/*.log" "$out/"
