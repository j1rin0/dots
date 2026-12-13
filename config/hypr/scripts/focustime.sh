#!/usr/bin/env bash
# Focus timer — SUPER + SHIFT + T.  Toggle to stop.
set -uo pipefail

export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-1}"

state="$XDG_RUNTIME_DIR/hypr-focus.pid"
menustate="$XDG_RUNTIME_DIR/hypr-focusmenu.pid"
selfile="$XDG_RUNTIME_DIR/hypr-focus-sel"
notify() { command -v notify-send >/dev/null && notify-send -i appointment-soon "Focus" "$1" || true; }

# Second SUPER + Shift + T while the duration menu is open closes it.
if [[ -f $menustate ]]; then
    pid="$(cat "$menustate" 2>/dev/null || true)"
    if [[ -n ${pid:-} && $pid =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null; then
        kill "$pid" 2>/dev/null || true
        rm -f "$menustate"
        exit 0
    fi
    rm -f "$menustate"
fi

if [[ -f $state ]]; then
    pid="$(cat "$state" 2>/dev/null || true)"
    if [[ -n ${pid:-} && $pid =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null; then
        kill -- -"$pid" 2>/dev/null || kill "$pid" 2>/dev/null || true
        rm -f "$state"
        notify "Session stopped"
        exit 0
    fi
    rm -f "$state"
fi

printf '25 minutes\n50 minutes\n90 minutes\n' | wofi --dmenu \
    --conf "$HOME/.config/wofi/menu.conf" \
    --style "$HOME/.config/wofi/style.css" \
    --cache-file /dev/null \
    --prompt "Focus timer" >"$selfile" &
pid=$!
printf '%s\n' "$pid" >"$menustate"
wait "$pid" 2>/dev/null || true
rm -f "$menustate"
choice="$(cat "$selfile" 2>/dev/null || true)"
rm -f "$selfile"

[[ -z ${choice:-} ]] && exit 0
mins="${choice%% *}"
[[ $mins =~ ^[0-9]+$ ]] || exit 1

setsid bash -c "
    sleep $((mins * 60))
    command -v notify-send >/dev/null && notify-send -u critical -i appointment-soon 'Focus complete' '${mins}-minute session finished'
    command -v paplay >/dev/null && paplay /usr/share/sounds/freedesktop/stereo/complete.oga 2>/dev/null || true
    [[ \$(cat '$state' 2>/dev/null) == \$\$ ]] && rm -f '$state'
" >/dev/null 2>&1 &

echo "$!" >"$state"
notify "${mins} minutes started — Super + Shift + T to stop"
