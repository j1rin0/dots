#!/usr/bin/env bash
# Screenshot helper — full | area | window
set -euo pipefail

DIR="$HOME/Pictures/Screenshots"
mkdir -p "$DIR"
FILE="$DIR/$(date +%Y-%m-%d_%H-%M-%S).png"

case "${1:-full}" in
    full)
        grim "$FILE"
        ;;
    area)
        grim -g "$(slurp)" "$FILE"
        ;;
    window)
        geom=$(hyprctl activewindow -j \
            | jq -r '"\(.at[0]),\(.at[1]) \(.size[0])x\(.size[1])"')
        grim -g "$geom" "$FILE"
        ;;
    *)
        echo "usage: screenshot.sh [full|area|window]" >&2
        exit 1
        ;;
esac

wl-copy < "$FILE"
notify-send -i "$FILE" "Screenshot saved" "$(basename "$FILE")"
