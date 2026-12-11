#!/usr/bin/env bash
# SUPER + S — toggle the Tokyo Night year calendar.
set -euo pipefail

state="${XDG_RUNTIME_DIR:-/tmp}/hypr-calendar.pid"

if [[ -f $state ]]; then
    pid="$(cat "$state" 2>/dev/null || true)"
    if [[ -n ${pid:-} && $pid =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null; then
        kill "$pid" 2>/dev/null || true
        # The pipeline PID can outlive wofi for a moment; make sure the popup
        # itself is gone so a third press opens a fresh calendar.
        for _ in 1 2 3 4 5 6 7 8 9 10; do
            pgrep -x wofi >/dev/null 2>&1 || break
            sleep 0.05
        done
        pgrep -x wofi >/dev/null 2>&1 && pkill -x wofi 2>/dev/null || true
        rm -f "$state"
        exit 0
    fi
    rm -f "$state"
fi

python3 "$HOME/.config/hypr/scripts/calendar-year.py" |
    wofi --conf "$HOME/.config/wofi/calendar.conf" \
         --style "$HOME/.config/wofi/calendar.css" \
         --dmenu --prompt 'Calendar' &
pid=$!
echo "$pid" >"$state"
wait "$pid" 2>/dev/null || true
rm -f "$state"
