#!/usr/bin/env bash
# Power menu — SUPER + Escape. Drawn by the cairo neonpanel; second press closes it.
set -uo pipefail

export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-1}"

scripts="$HOME/.config/hypr/scripts"
panel="$scripts/neonpanel.py"
state="$XDG_RUNTIME_DIR/hypr-power.pid"
selfile="$XDG_RUNTIME_DIR/hypr-power-sel"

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

row() { printf '%s\t%s\t%s\t%s\t%s' "$@"; }
rows=(
    "$(row - SESSION '' '' '')"
    "$(row lock 'Lock screen' 'super + l' '󰌾' 'falling snow over a blurred wallpaper')"
    "$(row logout 'Log out' '' '󰍃' 'end this hyprland session')"
    "$(row suspend 'Suspend' '' '󰤄' 'sleep to ram')"
    "$(row reboot 'Reboot' '' '󰜉' 'restart the machine')"
    "$(row shutdown 'Shut down' '' '⏻' 'power off the machine')"
)

printf '%s\n' "${rows[@]}" |
    "$panel" --menu --title 'Power' --icon '󰐥' \
             --subtitle 'neon dusk · session' --width 520 >"$selfile" &
pid=$!
printf '%s\n' "$pid" >"$state"
wait "$pid" 2>/dev/null || true
rm -f "$state"
sel="$(cat "$selfile" 2>/dev/null || true)"
rm -f "$selfile"
[[ -z ${sel:-} ]] && exit 0

case "$sel" in
    lock)     setsid "$scripts/lock.sh" >/dev/null 2>&1 & ;;
    logout)   hyprctl dispatch 'hl.dsp.exit()' ;;
    suspend)  systemctl suspend ;;
    reboot)   systemctl reboot ;;
    shutdown) systemctl poweroff ;;
esac
