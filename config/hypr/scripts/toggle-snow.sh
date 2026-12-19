#!/usr/bin/env bash
# Toggle the falling snow on the lock screen (the blurred backdrop stays).
set -uo pipefail

state_dir="$HOME/.config/hypr/state"
mkdir -p "$state_dir"
file="$state_dir/snow"

current=on
[[ -r $file ]] && current="$(cat "$file")"

if [[ $current == on ]]; then want=off; else want=on; fi
printf '%s\n' "$want" >"$file"

notify-send -i "weather-snow" "Lock screen" "Snow $want" 2>/dev/null || true
