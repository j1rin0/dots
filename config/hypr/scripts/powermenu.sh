#!/usr/bin/env bash
# Wofi power menu — SUPER + Escape.  Second press closes it.
set -uo pipefail

export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-1}"

state="$XDG_RUNTIME_DIR/hypr-power.pid"
selfile="$XDG_RUNTIME_DIR/hypr-power-sel"
if [[ -f $state ]]; then
    pid="$(cat "$state" 2>/dev/null || true)"
    if [[ -n ${pid:-} && $pid =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null; then
        kill "$pid" 2>/dev/null || true
        rm -f "$state"
        exit 0
    fi
    rm -f "$state"
fi

printf "󰌾  Lock\n󰍃  Logout\n󰤄  Suspend\n󰜉  Reboot\n⏻  Shutdown\n" |
    wofi --dmenu --prompt "Power" --width 260 --height 300 >"$selfile" &
pid=$!
printf '%s\n' "$pid" >"$state"
wait "$pid" 2>/dev/null || true
rm -f "$state"
chosen="$(cat "$selfile" 2>/dev/null || true)"
rm -f "$selfile"

case "$chosen" in
    *Lock*)     hyprlock ;;
    *Logout*)   hyprctl dispatch 'hl.dsp.exit()' ;;
    *Suspend*)  systemctl suspend ;;
    *Reboot*)   systemctl reboot ;;
    *Shutdown*) systemctl poweroff ;;
esac
