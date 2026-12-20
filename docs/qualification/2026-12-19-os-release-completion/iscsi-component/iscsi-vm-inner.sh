#!/bin/bash
set -euo pipefail
cd "$1"
test "$(cat /sys/class/dmi/id/sys_vendor)" = QEMU
ip link set lo up
mkdir -p config database target-run
cp new/etc/iscsi/iscsid.conf config/iscsid.conf
printf 'InitiatorName=iqn.2026-12.invalid.example:plainnvr-fixture\n' > config/initiatorname.iscsi
# Empty mountpoints are created only for this disposable fixture and removed later.
test -d /etc/iscsi
test -d /var/lib/iscsi
mount --bind "$PWD/config" /etc/iscsi
mount --bind "$PWD/database" /var/lib/iscsi
export LD_LIBRARY_PATH="$PWD/new/usr/lib/x86_64-linux-gnu:$PWD/target-fixture/lib"
new/usr/sbin/iscsiadm --version
new/usr/sbin/iscsid --version
setsid target-fixture/tgtd --foreground --pid-file "$PWD/tgtd.pid" > tgtd.log 2>&1 &
target_pid=$!
setsid new/usr/sbin/iscsid --foreground --debug 0 > iscsid.log 2>&1 &
initiator_pid=$!
cleanup() {
 kill "$target_pid" "$initiator_pid" 2>/dev/null || true
 sleep 0.2
 kill -KILL "$target_pid" "$initiator_pid" 2>/dev/null || true
 wait "$target_pid" "$initiator_pid" 2>/dev/null || true
}
trap cleanup EXIT
for i in $(seq 1 30); do
 if target-fixture/tgtadm --lld iscsi --mode target --op show > /dev/null 2>&1; then break; fi
 sleep 0.2
done
target-fixture/tgtadm --lld iscsi --mode target --op new --tid 1 --targetname iqn.2026-12.invalid.example:plainnvr-discovery
target-fixture/tgtadm --lld iscsi --mode target --op bind --tid 1 --initiator-address 127.0.0.1
timeout 20 new/usr/sbin/iscsiadm -m discovery -t sendtargets -p 127.0.0.1:3260 > discovery.txt 2> discovery.stderr
grep -Fx '127.0.0.1:3260,1 iqn.2026-12.invalid.example:plainnvr-discovery' discovery.txt
new/usr/sbin/iscsiadm -m node > nodes.txt
grep -F 'iqn.2026-12.invalid.example:plainnvr-discovery' nodes.txt
new/usr/sbin/iscsiadm -m node -T iqn.2026-12.invalid.example:plainnvr-discovery -p 127.0.0.1:3260 --op update -n node.conn[0].timeo.noop_out_interval -v 7
new/usr/sbin/iscsiadm -m node -T iqn.2026-12.invalid.example:plainnvr-discovery -p 127.0.0.1:3260 --op show > node-config.txt
grep -Fx 'node.conn[0].timeo.noop_out_interval = 7' node-config.txt
target-fixture/tgtadm --lld iscsi --mode target --op delete --tid 1
printf 'PASS ordinary exact-udeb discovery, persistence, configuration readback; no login or block device.\n'
