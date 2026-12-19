#!/usr/bin/env bash
# Toggle Hyprland animations (the customize menu keeps the config readable).
set -uo pipefail

state_dir="$HOME/.config/hypr/state"
mkdir -p "$state_dir"
file="$state_dir/animations"

current=on
[[ -r $file ]] && current="$(cat "$file")"

if [[ $current == on ]]; then want=off; else want=on; fi
printf '%s\n' "$want" >"$file"

export HYPRLAND_INSTANCE_SIGNATURE="${HYPRLAND_INSTANCE_SIGNATURE:-$(ls -1 "${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/hypr" 2>/dev/null | head -1)}"
hyprctl reload >/dev/null 2>&1 || true

notify-send -i "preferences-desktop" "Hyprland" "Animations $want" 2>/dev/null || true
