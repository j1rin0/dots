#!/usr/bin/env bash
# Clipboard history picker — SUPER + C.
set -uo pipefail

export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-1}"

state="$XDG_RUNTIME_DIR/hypr-clipboard.pid"
if [[ -f $state ]]; then
    pid="$(cat "$state" 2>/dev/null || true)"
    if [[ -n ${pid:-} && $pid =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null; then
        kill "$pid" 2>/dev/null || true
        rm -f "$state"
        exit 0
    fi
    rm -f "$state"
fi

notify() { command -v notify-send >/dev/null && notify-send -i edit-paste "Clipboard" "$1" || true; }

command -v cliphist >/dev/null || { notify "cliphist not installed"; exit 1; }
command -v wofi     >/dev/null || { notify "wofi not installed"; exit 1; }

if [[ $(cliphist list 2>/dev/null | wc -l) -eq 0 ]]; then
    notify "Nothing in history yet"
    exit 0
fi

cliphist list | wofi --dmenu \
    --conf "$HOME/.config/wofi/menu.conf" \
    --style "$HOME/.config/wofi/style.css" \
    --cache-file /dev/null \
    --prompt "Clipboard" >"$XDG_RUNTIME_DIR/hypr-clip-sel" &

pid=$!
echo "$pid" >"$state"
wait "$pid" 2>/dev/null || true
rm -f "$state"

sel="$(cat "$XDG_RUNTIME_DIR/hypr-clip-sel" 2>/dev/null || true)"
rm -f "$XDG_RUNTIME_DIR/hypr-clip-sel"
[[ -z $sel ]] && exit 0

printf '%s' "$sel" | cliphist decode | wl-copy
notify "Copied to clipboard"
