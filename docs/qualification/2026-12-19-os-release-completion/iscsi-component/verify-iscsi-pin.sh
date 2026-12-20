#!/bin/bash
set -euo pipefail
repo=/mnt/c/Users/Zack/.codex/worktrees/plainnvr-os-maintenance/plainnvr
base=/mnt/d/PlainNVR-024-release-completion-2026-12-19
work=$(mktemp -d /mnt/plainnvr-chromium159-build/iscsi-pin-check.XXXXXXXX)
awk '$1 == "open-iscsi-udeb"' "$repo/appliance/installer/security-packages.lock" > "$work/lock"
test "$(wc -l < "$work/lock")" = 1
mkdir -p "$work/binary/pool" "$work/binary/pool-udeb"
sh "$repo/appliance/installer/security-packages.sh" "$work/lock" stage /mnt/plainnvr-chromium159-build/iscsi-maintenance/work/output udeb "$work/binary/pool-udeb"
sh "$repo/appliance/installer/security-packages.sh" "$work/lock" offline "$work/binary"
python3 -m unittest discover -s "$repo/appliance/tests" -p test_security_packages.py -v
printf 'Exact iSCSI-only stage/offline gate passed; full successor pool remains pending.\n'
