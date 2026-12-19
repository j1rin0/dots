#!/usr/bin/env bash
# Cycle bar height / position / opacity for the customize menu.
set -uo pipefail

state_dir="$HOME/.config/hypr/state"
mkdir -p "$state_dir"
file="$state_dir/bar.conf"

get() {
    [[ -r $file ]] || return 0
    awk -F= -v key="$1" '$1 == key { print $2; exit }' "$file"
}

height="$(get height)";   height="${height:-38}"
position="$(get position)"; position="${position:-top}"
opacity="$(get opacity)"; opacity="${opacity:-0.94}"

case "${1:-}" in
    height)
        case "$height" in
            38) height=44 ;;
            44) height=34 ;;
            *)  height=38 ;;
        esac
        ;;
    position)
        [[ $position == top ]] && position=bottom || position=top
        ;;
    opacity)
        case "$opacity" in
            0.94) opacity=0.82 ;;
            0.82) opacity=0.70 ;;
            *)    opacity=0.94 ;;
        esac
        ;;
    *)
        exit 0
        ;;
esac

printf 'height=%s\nposition=%s\nopacity=%s\n' "$height" "$position" "$opacity" >"$file"
python3 "$HOME/.config/hypr/scripts/bar-apply.py"
