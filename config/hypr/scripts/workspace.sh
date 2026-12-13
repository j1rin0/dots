#!/usr/bin/env bash
# Workspace switch — SUPER + 1…0 / SUPER + SHIFT + 1…0.
# Mirrors ilyamiro's fast path: dismiss any open panel, then switch.
set -uo pipefail

export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export HYPRLAND_INSTANCE_SIGNATURE="${HYPRLAND_INSTANCE_SIGNATURE:-$(ls -1 "$XDG_RUNTIME_DIR/hypr" 2>/dev/null | head -1)}"

target="${1:-1}"
move="${2:-}"

# Close a panel that may be covering the switch, and clear its toggle state.
pkill -x wofi 2>/dev/null || true
rm -f "$XDG_RUNTIME_DIR"/hypr-calendar.pid \
      "$XDG_RUNTIME_DIR"/hypr-sysinfo.pid \
      "$XDG_RUNTIME_DIR"/hypr-guide.pid \
      "$XDG_RUNTIME_DIR"/hypr-media.pid \
      "$XDG_RUNTIME_DIR"/hypr-clipboard.pid \
      "$XDG_RUNTIME_DIR"/hypr-settings.pid 2>/dev/null || true

# Hyprland 0.57 parses `hyprctl dispatch` as Lua, so send descriptors.
if [[ $move == move ]]; then
    hyprctl dispatch "hl.dsp.window.move({ workspace = $target })" >/dev/null 2>&1 || true
else
    hyprctl dispatch "hl.dsp.focus({ workspace = $target })" >/dev/null 2>&1 || true
fi
