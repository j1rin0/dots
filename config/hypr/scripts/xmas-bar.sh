#!/usr/bin/env bash
# Bar garland for Christmas mode (SUPER + H → Christmas decorations).
# Prints nothing when the mode is off, so the module can stay configured.
set -uo pipefail

state="$HOME/.config/hypr/state/xmas"
[[ -r $state && "$(cat "$state")" == on ]] || exit 0

side=${1:-left}
bulbs=("#ff6b81" "#7ee787" "#ffe08a" "#ff5c9e" "#6ee7d8")
out=""
for i in 0 1 2 3 4; do
    out+="<span foreground='${bulbs[$i]}'>●</span>"
    (( i < 4 )) && out+=" "
done

if [[ $side == right ]]; then
    printf '%s <span foreground="#ff6b81">✧</span>' "$out"
else
    printf '<span foreground="#7ee787">✧</span> %s' "$out"
fi
