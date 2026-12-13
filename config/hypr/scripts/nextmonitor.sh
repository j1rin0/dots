#!/usr/bin/env bash
# Focus the next monitor — SUPER + TAB.
set -uo pipefail

export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export HYPRLAND_INSTANCE_SIGNATURE="${HYPRLAND_INSTANCE_SIGNATURE:-$(ls -1 "$XDG_RUNTIME_DIR/hypr" 2>/dev/null | head -1)}"

command -v hyprctl >/dev/null || exit 0
command -v jq     >/dev/null || exit 0

mapfile -t monitors < <(hyprctl monitors -j 2>/dev/null | jq -r '.[].name')
(( ${#monitors[@]} <= 1 )) && exit 0

current="$(hyprctl monitors -j 2>/dev/null | jq -r '.[] | select(.focused == true) | .name')"
next=""
for i in "${!monitors[@]}"; do
    if [[ ${monitors[$i]} == "$current" ]]; then
        next="${monitors[$(((i + 1) % ${#monitors[@]}))]}"
        break
    fi
done
[[ -z $next ]] && next="${monitors[0]}"

hyprctl dispatch "hl.dsp.focus({ monitor = \"$next\" })" >/dev/null 2>&1 || true
