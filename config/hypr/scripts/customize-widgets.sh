#!/usr/bin/env bash
# Widget picker for the customize menu. Optional bar modules, off by default.
# Uses the animated neonpanel menu and re-opens after every toggle.
set -uo pipefail

export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-1}"

scripts="$HOME/.config/hypr/scripts"
panel="$scripts/neonpanel.py"
state="$XDG_RUNTIME_DIR/hypr-widgets.pid"

if [[ -f $state ]]; then
    pid="$(cat "$state" 2>/dev/null || true)"
    if [[ -n ${pid:-} && $pid =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null; then
        kill "$pid" 2>/dev/null || true
        rm -f "$state"
        exit 0
    fi
    rm -f "$state"
fi

dir="$HOME/.config/hypr/state"
mkdir -p "$dir"
file="$dir/widgets"
touch "$file"

[[ -x $panel ]] || exit 0

# id | label | icon | description
names=(
    "cpugraph|CPU history graph|󰻠|sparkline of the last two minutes"
    "ramgraph|RAM history graph|󰍛|memory use over the last two minutes"
    "netspeed|Network speed|󰖟|live download and upload rate"
    "disk|Disk usage|󰋊|root filesystem percentage"
    "language|Keyboard layout|󰌌|compact US layout indicator"
    "bluetooth|Bluetooth|󰂯|adapter status and connected devices"
    "tray|System tray|󰍹|status icons for running apps"
)

row() { printf '%s\t%s\t%s\t%s\t%s' "$@"; }

while true; do
    rows=()
    rows+=("$(row - 'BAR MODULES' '' '' '')")
    for item in "${names[@]}"; do
        IFS='|' read -r id label icon desc <<<"$item"
        if grep -qx "$id" "$file"; then mark="on"; else mark="off"; fi
        rows+=("$(row "$id" "$label" "$mark" "$icon" "$desc")")
    done
    rows+=("$(row - '' '' '' '')")
    rows+=("$(row close 'Done' '' '󰅖' 'back to the bar')")

    selfile="$XDG_RUNTIME_DIR/hypr-widgets-sel"
    printf '%s\n' "${rows[@]}" |
        "$panel" --menu --title 'Bar widgets' --icon '󰹍' \
                 --subtitle 'neon dusk · optional modules' >"$selfile" &
    pid=$!
    printf '%s\n' "$pid" >"$state"
    wait "$pid" 2>/dev/null || true
    rm -f "$state"
    sel="$(cat "$selfile" 2>/dev/null || true)"
    rm -f "$selfile"

    [[ -z ${sel:-} || $sel == close ]] && break

    known=0
    for item in "${names[@]}"; do
        [[ ${item%%|*} == "$sel" ]] && known=1 && break
    done
    [[ $known == 0 ]] && continue

    if grep -qx "$sel" "$file"; then
        grep -vx "$sel" "$file" >"$file.tmp" 2>/dev/null || true
        mv "$file.tmp" "$file"
    else
        printf '%s\n' "$sel" >>"$file"
    fi
    python3 "$scripts/bar-apply.py" >/dev/null 2>&1 || true
done
