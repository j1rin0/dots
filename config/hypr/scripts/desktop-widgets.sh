#!/usr/bin/env bash
# Desktop widgets (clock, calendar, system) — SUPER + H → Modules.
# Lives on the desktop layer, separate from the Waybar strip.
set -uo pipefail

export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-1}"

scripts="$HOME/.config/hypr/scripts"
state_file="$HOME/.config/hypr/state/desktop"
pidfile="$XDG_RUNTIME_DIR/hypr-desktopwidgets.pid"

stop_widgets() {
    if [[ -f $pidfile ]]; then
        pid="$(cat "$pidfile" 2>/dev/null || true)"
        if [[ -n ${pid:-} && $pid =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null; then
            kill "$pid" 2>/dev/null || true
            for _ in $(seq 1 20); do
                kill -0 "$pid" 2>/dev/null || break
                sleep 0.03
            done
            kill -9 "$pid" 2>/dev/null || true
        fi
        rm -f "$pidfile"
    fi
}

if [[ ${1:-reload} == stop ]]; then
    stop_widgets
    exit 0
fi

stop_widgets

ids="$(grep -E '^(clock|calendar|system)$' "$state_file" 2>/dev/null |
    awk '!seen[$0]++' | tr '\n' ' ')"
[[ -z ${ids// /} ]] && exit 0
[[ -r $scripts/desktopwidgets.py ]] || exit 0

setsid python3 "$scripts/desktopwidgets.py" --widgets "$ids" \
    >/dev/null 2>&1 </dev/null &
pid=$!
printf '%s\n' "$pid" >"$pidfile"
