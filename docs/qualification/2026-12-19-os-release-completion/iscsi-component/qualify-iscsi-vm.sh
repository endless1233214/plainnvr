#!/bin/bash
set -euo pipefail
base=/mnt/d/PlainNVR-024-release-completion-2026-12-19
out="$base/iscsi-review/vm"
mkdir -p "$out" "$base/iscsi-review/target-fixture/lib"
args=(-i /home/endless/.local/share/plainnvr-r24/vm-ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o HostKeyAlias='[127.0.0.1]:44926' -o "UserKnownHostsFile=$base/browser-vm/known-hosts")
root=/mnt/plainnvr-chromium159-build/iscsi-maintenance/rootfs
cp "$root/usr/sbin/tgtd" "$root/usr/sbin/tgtadm" "$base/iscsi-review/target-fixture/"
for lib in libaio.so.1t64 libibverbs.so.1 librdmacm.so.1 libnl-route-3.so.200 libnl-3.so.200 libisns.so.0; do
 cp -L "$root/usr/lib/x86_64-linux-gnu/$lib" "$base/iscsi-review/target-fixture/lib/"
done
remote=$(ssh "${args[@]}" -p44929 plainnvr-admin@127.0.0.1 'test "$(cat /sys/class/dmi/id/sys_vendor)" = QEMU && mktemp -d /tmp/plainnvr-iscsi.XXXXXXXX')
printf '%s\n' "$remote" > "$out/remote-directory.txt"
scp "${args[@]}" -P44929 -r "$base/iscsi-review/target-fixture" "$base/python-vm/preserve.py" "$base/iscsi-vm-inner.sh" /mnt/plainnvr-chromium159-build/iscsi-maintenance/work/output/open-iscsi-udeb_2.1.11-1+deb13u2+plainnvr1_amd64.udeb plainnvr-admin@127.0.0.1:"$remote/"
ssh "${args[@]}" -p44929 plainnvr-admin@127.0.0.1 "sudo -n bash -s -- '$remote'" <<'QUALIFY'
set -euo pipefail
test "$(cat /sys/class/dmi/id/sys_vendor)" = QEMU
cd "$1"
printf '%s\n' 'cb88089f814a733cbdfca9f8f8e17c5b6dc11679affa860ab7929be1c3331584  open-iscsi-udeb_2.1.11-1+deb13u2+plainnvr1_amd64.udeb' | sha256sum -c -
python3 preserve.py before
dpkg-query -W > packages-before.txt
systemctl show plainnvr.service -p MainPID --value > backend-pid-before.txt
dpkg-deb -x open-iscsi-udeb_2.1.11-1+deb13u2+plainnvr1_amd64.udeb new
modprobe iscsi_tcp
unshare --mount --net --propagation private bash iscsi-vm-inner.sh "$PWD" > ordinary.txt 2>&1
dpkg-query -W > packages-after.txt
cmp packages-before.txt packages-after.txt
test "$(systemctl show plainnvr.service -p MainPID --value)" = "$(cat backend-pid-before.txt)"
python3 preserve.py after
chown plainnvr-admin:plainnvr-admin ./*.json ./*.txt
QUALIFY
scp "${args[@]}" -P44929 plainnvr-admin@127.0.0.1:"$remote/*.json" plainnvr-admin@127.0.0.1:"$remote/*.txt" "$out/"
