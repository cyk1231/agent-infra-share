#!/bin/sh
# Install as /usr/bin/wake-pc. Configuration: /etc/wol.conf (root-writable only).
set -eu
PATH=/usr/sbin:/usr/bin:/sbin:/bin
export PATH

[ -r /etc/wol.conf ] || { echo "Missing /etc/wol.conf" >&2; exit 1; }
. /etc/wol.conf
: "${TARGET_MAC:?Set TARGET_MAC in /etc/wol.conf}"
: "${WOL_IFACE:?Set WOL_IFACE in /etc/wol.conf}"
printf '%s\n' "$TARGET_MAC" | grep -Eq '^([[:xdigit:]]{2}:){5}[[:xdigit:]]{2}$' || {
    echo "Invalid TARGET_MAC" >&2; exit 1;
}
command -v etherwake >/dev/null 2>&1 || { echo "Install etherwake first" >&2; exit 1; }
ip link show dev "$WOL_IFACE" >/dev/null 2>&1 || { echo "No such interface: $WOL_IFACE" >&2; exit 1; }

for attempt in 1 2 3; do
    etherwake -b -i "$WOL_IFACE" "$TARGET_MAC"
    [ "$attempt" -eq 3 ] || sleep 1
done
logger -t wake-pc "Sent 3 WOL frames via $WOL_IFACE to $TARGET_MAC"
printf 'Sent 3 WOL frames to %s. This confirms sending, not that the PC has started.\n' "$TARGET_MAC"
