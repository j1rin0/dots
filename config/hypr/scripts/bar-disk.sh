#!/usr/bin/env bash
# Optional bar widget: root filesystem usage.
set -uo pipefail

pct="$(df -B1 --output=pcent / 2>/dev/null | tail -1 | tr -dc '0-9')"
[[ -z ${pct:-} ]] && pct=0

ROSE="#ff6b81"; YELLOW="#ffe08a"; LIME="#7ee787"
[[ -r "$HOME/.config/hypr/state/palette.env" ]] && . "$HOME/.config/hypr/state/palette.env"

if (( pct >= 85 )); then color="$ROSE"
elif (( pct >= 60 )); then color="$YELLOW"
else color="$LIME"; fi

printf '<span foreground="%s">󰋊</span>  %s%%' "$color" "$pct"
