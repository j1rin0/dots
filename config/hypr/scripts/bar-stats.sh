#!/usr/bin/env bash
# Optional bar graph widget: CPU (or RAM) sparkline of the last ~48 seconds.
set -uo pipefail

metric=${1:-cpu}
case "$metric" in
    ram) icon="󰍛"; color="#c77dff";;
    *)   icon="󰻠"; color="#ff5c9e"; metric=cpu;;
esac

spark="$("$HOME/.config/hypr/scripts/sparkline.py" --metric "$metric" --width 16)"
[[ -z $spark ]] && spark='<span foreground="#8e7aa6">collecting…</span>'
printf '<span foreground="%s">%s</span>  %s' "$color" "$icon" "$spark"
