#!/usr/bin/env bash
# Optional bar widget: live network throughput on the default interface.
set -uo pipefail

export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"

MUTED="#8e7aa6"; MINT="#6ee7d8"; ORCHID="#c77dff"
[[ -r "$HOME/.config/hypr/state/palette.env" ]] && . "$HOME/.config/hypr/state/palette.env"

iface="$(ip -o -4 route show default 2>/dev/null | awk '{print $5; exit}')"
if [[ -z ${iface:-} ]]; then
    printf '󰖪  <span foreground="%s">off</span>' "$MUTED"
    exit 0
fi

rx="$(cat "/sys/class/net/$iface/statistics/rx_bytes" 2>/dev/null || echo 0)"
tx="$(cat "/sys/class/net/$iface/statistics/tx_bytes" 2>/dev/null || echo 0)"
now="$(date +%s%N)"

state="$XDG_RUNTIME_DIR/hypr-netprev"
prev_rx=0 prev_tx=0 prev_ns=0
if [[ -r $state ]]; then
    read -r prev_rx prev_tx prev_ns <"$state" || true
fi
printf '%s %s %s\n' "$rx" "$tx" "$now" >"$state"

rate() { # bytes, nanoseconds -> compact "1.2M"
    awk -v b="$1" -v ns="$2" 'BEGIN {
        if (ns <= 0) { print "0"; exit }
        v = b * 1e9 / ns
        if (v >= 1048576) printf "%.1fM", v / 1048576
        else if (v >= 1024) printf "%.0fK", v / 1024
        else printf "%.0f", v
    }'
}

if (( prev_ns == 0 )); then
    printf '󰛴  <span foreground="%s">…</span>' "$MUTED"
    exit 0
fi

elapsed=$(( now - prev_ns ))
(( elapsed <= 0 )) && exit 0
drx=$(( rx - prev_rx ))
dtx=$(( tx - prev_tx ))
(( drx < 0 )) && drx=0
(( dtx < 0 )) && dtx=0

printf '↓ <span foreground="%s">%s</span>  ↑ <span foreground="%s">%s</span>' \
    "$MINT" "$(rate "$drx" "$elapsed")" "$ORCHID" "$(rate "$dtx" "$elapsed")"
