#!/usr/bin/env bash
# System settings menu — SUPER + SHIFT + S.
set -uo pipefail

export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-1}"

state="$XDG_RUNTIME_DIR/hypr-settings.pid"
selfile="$XDG_RUNTIME_DIR/hypr-settings-sel"
if [[ -f $state ]]; then
    pid="$(cat "$state" 2>/dev/null || true)"
    if [[ -n ${pid:-} && $pid =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null; then
        kill "$pid" 2>/dev/null || true
        rm -f "$state"
        exit 0
    fi
    rm -f "$state"
fi

entries=(
    "  Appearance|nwg-look"
    "  Wallpaper|$HOME/.config/hypr/scripts/wallpaper-picker.sh"
    "  Audio|pavucontrol"
    "  Network|kitty -e iwctl"
    "  Bluetooth|kitty -e bluetoothctl"
    "  Power|$HOME/.config/hypr/scripts/powermenu.sh"
    "  Keybinds|$HOME/.config/hypr/scripts/guide.sh"
    "  Hyprland config|kitty -e vim $HOME/.config/hypr/hyprland.lua"
)

printf '%s\n' "${entries[@]}" | wofi --dmenu \
    --conf "$HOME/.config/wofi/menu.conf" \
    --style "$HOME/.config/wofi/style.css" \
    --cache-file /dev/null \
    --prompt "Settings" >"$selfile" &
pid=$!
printf '%s\n' "$pid" >"$state"
wait "$pid" 2>/dev/null || true
rm -f "$state"
sel="$(cat "$selfile" 2>/dev/null || true)"
rm -f "$selfile"

[[ -z ${sel:-} ]] && exit 0
cmd="${sel#*|}"
[[ -z $cmd ]] && exit 0

setsid bash -c "$cmd" >/dev/null 2>&1 &
