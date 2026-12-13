#!/usr/bin/env bash
# Reload Hyprland and the bar — SUPER + R.
set -uo pipefail

export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export HYPRLAND_INSTANCE_SIGNATURE="${HYPRLAND_INSTANCE_SIGNATURE:-$(ls -1 "$XDG_RUNTIME_DIR/hypr" 2>/dev/null | head -1)}"

hyprctl reload >/dev/null 2>&1 || true
pkill -SIGUSR2 waybar 2>/dev/null || true

command -v notify-send >/dev/null && \
    notify-send -i view-refresh "Hyprland" "Config reloaded" 2>/dev/null || true
