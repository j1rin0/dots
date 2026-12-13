#!/usr/bin/env bash
# Keybind cheat sheet — SUPER + H.  Second press closes it.
set -uo pipefail

export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-1}"

state="$XDG_RUNTIME_DIR/hypr-guide.pid"
if [[ -f $state ]]; then
    pid="$(cat "$state" 2>/dev/null || true)"
    if [[ -n ${pid:-} && $pid =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null; then
        kill "$pid" 2>/dev/null || true
        rm -f "$state"
        exit 0
    fi
    rm -f "$state"
fi

A="#ff5c9e"; C="#6ee7d8"; P="#c77dff"; M="#8e7aa6"; T="#f7edff"; G="#7ee787"; Y="#ffa657"

row() { printf '<span foreground="%s" weight="bold">%-24s</span><span foreground="%s">%s</span>\n' "$G" "$1" "$T" "$2"; }
hd()  { printf '<span foreground="%s" weight="bold">%s</span>\n' "$2" "$1"; }
sep() { printf '<span foreground="%s">────────────────────────────────────────────────────────────</span>\n' "$M"; }

{
    printf '<span foreground="%s" weight="bold">󰌌  KEYBINDS</span>   <span foreground="%s">hyprland · neon dusk</span>\n' "$A" "$M"
    sep
    hd "WINDOWS" "$C"
    row "Super + Return" "Terminal (kitty)"
    row "Super + F" "Firefox"
    row "Super + E" "Files (thunar)"
    row "Alt + F4 / Super + Q" "Close window"
    row "Super + Shift + F" "Toggle floating"
    row "Super + Alt + F" "Fullscreen"
    row "Super + arrows" "Focus window"
    row "Super + Ctrl + arrows" "Move window"
    row "Super + Shift + arrows" "Resize window"
    printf '\n'
    hd "PANELS" "$C"
    row "Super + D" "App launcher"
    row "Super + H" "This cheat sheet"
    row "Super + R" "Reload Hyprland + bar"
    row "Super + C" "Clipboard history"
    row "Super + P" "Now playing"
    row "Super + Shift + S" "Settings"
    row "Super + Shift + T" "Focus timer"
    row "Super + S" "Calendar"
    row "Super + W" "Wallpaper gallery"
    row "Super + N" "Network details"
    row "Super + B" "Battery details"
    row "Super + V" "Audio details"
    printf '\n'
    hd "SYSTEM" "$C"
    row "Super + L" "Lock screen"
    row "Super + Space" "Play / pause"
    row "Super + Tab" "Focus next monitor"
    row "Print / Shift + Print" "Area screenshot"
    row "Super + Print / +Shift" "Full screenshot"
    row "Super + Escape" "Power menu"
    row "Super + Shift + Q" "Exit Hyprland"
    printf '\n'
    hd "WORKSPACES" "$C"
    row "Super + 1…0" "Switch workspace"
    row "Super + Shift + 1…0" "Send window to workspace"
} | wofi --dmenu \
        --conf "$HOME/.config/wofi/info.conf" \
        --style "$HOME/.config/wofi/info.css" \
        --cache-file /dev/null \
        --allow-markup >/dev/null &

pid=$!
echo "$pid" >"$state"
wait "$pid" 2>/dev/null || true
rm -f "$state"
