#!/usr/bin/env bash
# Optional bar graph widget: CPU (or RAM) sparkline of the last ~48 seconds.
set -uo pipefail

PINK="#ff5c9e"; ORCHID="#c77dff"; MUTED="#8e7aa6"
[[ -r "$HOME/.config/hypr/state/palette.env" ]] && . "$HOME/.config/hypr/state/palette.env"

metric=${1:-cpu}
case "$metric" in
    ram) icon="󰍛"; color="$ORCHID";;
    *)   icon="󰻠"; color="$PINK"; metric=cpu;;
esac

spark="$("$HOME/.config/hypr/scripts/sparkline.py" --metric "$metric" --width 16)"
[[ -z $spark ]] && spark="<span foreground=\"$MUTED\">collecting…</span>"
printf '<span foreground="%s">%s</span>  %s' "$color" "$icon" "$spark"
