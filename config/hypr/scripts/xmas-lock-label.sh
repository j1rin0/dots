#!/usr/bin/env bash
# Extra hyprlock label for Christmas mode. Prints nothing when the mode is off.
set -uo pipefail

state="$HOME/.config/hypr/state/xmas"
[[ -r $state && "$(cat "$state")" == on ]] && printf '✧  merry christmas  ✧'
exit 0
