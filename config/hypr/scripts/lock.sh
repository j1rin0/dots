#!/usr/bin/env bash
# Lock the session with falling snow behind hyprlock.
#
# hyprlock renders a transparent background (see hyprlock.conf) over the live
# compositor, and snowlock.py paints the wallpaper + snow fullscreen just
# underneath it. The snow window is killed as soon as hyprlock exits.
set -uo pipefail

snow="$HOME/.config/hypr/scripts/snowlock.py"
state="${XDG_RUNTIME_DIR:-/tmp}/hypr-snowlock.pid"
snow_mode=""
[[ -r "$HOME/.config/hypr/state/snow" && "$(cat "$HOME/.config/hypr/state/snow")" == off ]] && snow_mode="--static"

# Never stack lockers.
if pgrep -x hyprlock >/dev/null 2>&1; then
    exit 0
fi

# Clear a snow layer left over from a previous attempt.
if [[ -f $state ]]; then
    old="$(cat "$state" 2>/dev/null || true)"
    if [[ -n ${old:-} ]] && [[ $old =~ ^[0-9]+$ ]] && kill -0 "$old" 2>/dev/null; then
        kill "$old" 2>/dev/null || true
    fi
    rm -f "$state"
fi

"$snow" $snow_mode >/dev/null 2>&1 &
snow_pid=$!
printf '%s\n' "$snow_pid" >"$state"

cleanup() {
    kill "$snow_pid" 2>/dev/null || true
    wait "$snow_pid" 2>/dev/null || true
    rm -f "$state"
}
trap cleanup EXIT
trap 'exit 143' TERM INT

# Give the fullscreen window a moment to map so the desktop never flashes.
for _ in 1 2 3 4 5 6; do
    kill -0 "$snow_pid" 2>/dev/null || break
    sleep 0.06
done

hyprlock
exit $?
