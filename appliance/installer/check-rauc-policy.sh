#!/bin/sh
set -eu
test "$#" -eq 1
root=$1
policy="$root/usr/share/dbus-1/system.d/de.pengutronix.rauc.conf"
printf '%s  %s\n' \
    5ff7c39eefb2107e752513c4e361abc0dcd28d70673c8b379134a8fd4d4769f4 \
    "$policy" | sha256sum -c -
if [ -d "$root/etc/dbus-1/system.d" ] &&
   grep -R -l -F 'de.pengutronix.rauc' "$root/etc/dbus-1/system.d" >/dev/null; then
    echo 'Unexpected local RAUC D-Bus policy override.' >&2
    exit 1
fi
