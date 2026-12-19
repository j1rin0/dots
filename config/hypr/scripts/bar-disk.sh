#!/usr/bin/env bash
# Optional bar widget: root filesystem usage.
set -uo pipefail

pct="$(df -B1 --output=pcent / 2>/dev/null | tail -1 | tr -dc '0-9')"
[[ -z ${pct:-} ]] && pct=0

if (( pct >= 85 )); then color="#ff6b81"
elif (( pct >= 60 )); then color="#ffe08a"
else color="#7ee787"; fi

printf '<span foreground="%s">󰋊</span>  %s%%' "$color" "$pct"
