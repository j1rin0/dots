#!/usr/bin/env bash
# Workspace switch — SUPER + 1…0 / SUPER + SHIFT + 1…0.
# Mirrors ilyamiro's fast path: dismiss any open panel, then switch.
set -uo pipefail

export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export HYPRLAND_INSTANCE_SIGNATURE="${HYPRLAND_INSTANCE_SIGNATURE:-$(ls -1 "$XDG_RUNTIME_DIR/hypr" 2>/dev/null | head -1)}"

target="${1:-1}"
move="${2:-}"

# Close any panel that may be covering the switch, including the Cairo
# app launcher (SUPER + D), customize guide, power menu and detail panels.
pkill -x wofi 2>/dev/null || true
for name in launcher customize power widgets wallpaper sysinfo media \
            clipboard settings focus focusmenu guide calendar; do
    file="$XDG_RUNTIME_DIR/hypr-$name.pid"
    [[ -r $file ]] || continue
    pid="$(cat "$file" 2>/dev/null || true)"
    if [[ -n ${pid:-} && $pid =~ ^[0-9]+$ ]]; then
        kill "$pid" 2>/dev/null || true
    fi
    rm -f "$file"
done
rm -f "$XDG_RUNTIME_DIR"/hypr-launcher-sel \
      "$XDG_RUNTIME_DIR"/hypr-customize-sel 2>/dev/null || true

# Hyprland 0.57 parses `hyprctl dispatch` as Lua, so send descriptors.
if [[ $move == move ]]; then
    hyprctl dispatch "hl.dsp.window.move({ workspace = $target })" >/dev/null 2>&1 || true
else
    hyprctl dispatch "hl.dsp.focus({ workspace = $target })" >/dev/null 2>&1 || true
fi
