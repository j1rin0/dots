#!/usr/bin/env bash
# Christmas decorations across the dots — SUPER + H → Christmas decorations.
set -uo pipefail

export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-1}"
export HYPRLAND_INSTANCE_SIGNATURE="${HYPRLAND_INSTANCE_SIGNATURE:-$(ls -1 "$XDG_RUNTIME_DIR/hypr" 2>/dev/null | head -1)}"

state_dir="$HOME/.config/hypr/state"
mkdir -p "$state_dir"
file="$state_dir/xmas"

current=off
[[ -r $file ]] && current="$(cat "$file")"

case "${1:-toggle}" in
    on)   want=on ;;
    off)  want=off ;;
    *)    if [[ $current == on ]]; then want=off; else want=on; fi ;;
esac

printf '%s\n' "$want" >"$file"
"$HOME/.config/hypr/scripts/render-xmas.sh"
python3 "$HOME/.config/hypr/scripts/bar-apply.py" >/dev/null 2>&1 || true
hyprctl reload >/dev/null 2>&1 || true

if [[ $want == on ]]; then
    notify-send -i "preferences-desktop-theme" "Christmas mode" "Decorations on — bar, menus, borders and lock screen" 2>/dev/null || true
else
    notify-send -i "preferences-desktop-theme" "Christmas mode" "Decorations off" 2>/dev/null || true
fi
