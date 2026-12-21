#!/usr/bin/env bash
# App launcher — SUPER + D. Drawn by neonpanel.py (Cairo/Pango) with real app
# icons and the animated search field; the same key closes it again.
set -uo pipefail

export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-1}"

scripts="$HOME/.config/hypr/scripts"
panel="$scripts/neonpanel.py"
state="$XDG_RUNTIME_DIR/hypr-launcher.pid"
selfile="$XDG_RUNTIME_DIR/hypr-launcher-sel"

if [[ -f $state ]]; then
    pid="$(cat "$state" 2>/dev/null || true)"
    if [[ -n ${pid:-} && $pid =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null; then
        kill "$pid" 2>/dev/null || true
        rm -f "$state"
        exit 0
    fi
    rm -f "$state"
fi

[[ -x $panel ]] || exit 0

rm -f "$selfile"
"$panel" --launcher >"$selfile" &
pid=$!
printf '%s\n' "$pid" >"$state"
wait "$pid" 2>/dev/null || true
rm -f "$state"
sel="$(cat "$selfile" 2>/dev/null || true)"
rm -f "$selfile"
[[ -z ${sel:-} ]] && exit 0

if [[ -f $sel ]]; then
    setsid gio launch "$sel" >/dev/null 2>&1 &
else
    setsid gtk-launch "${sel%.desktop}" >/dev/null 2>&1 &
fi
