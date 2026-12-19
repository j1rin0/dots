#!/usr/bin/env bash
# System settings menu — SUPER + SHIFT + S. Drawn by neonpanel menu.
set -uo pipefail

export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-1}"

scripts="$HOME/.config/hypr/scripts"
panel="$scripts/neonpanel.py"
state="$XDG_RUNTIME_DIR/hypr-settings.pid"
selfile="$XDG_RUNTIME_DIR/hypr-settings-sel"

if [[ -f $state ]]; then
    pid="$(cat "$state" 2>/dev/null || true)"
    if [[ -n ${pid:-} && $pid =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null; then
        kill "$pid" 2>/dev/null || true
        rm -f "$state"
        exit 0
    fi
    rm -f "$state"
fi

row() { printf '%s\t%s\t%s\t%s\t%s' "$@"; }
rows=(
    "$(row - SYSTEM '' '' '')"
    "$(row appearance 'Appearance' '' '󰏘' 'GTK theme, icons and cursor')"
    "$(row wallpaper 'Wallpaper' '' '󰸉' 'neon dusk gallery')"
    "$(row audio 'Audio' '' '󰕾' 'pavucontrol mixer')"
    "$(row network 'Network' '' '󰖩' 'iwctl in a terminal')"
    "$(row bluetooth 'Bluetooth' '' '󰂯' 'bluetoothctl in a terminal')"
    "$(row power 'Power' '' '󰐥' 'lock, suspend, reboot, shut down')"
    "$(row - NEON DUSK '' '' '')"
    "$(row customize 'Customize' '' '󰒓' 'bar, widgets, Christmas, animations')"
    "$(row config 'Hyprland config' '' '󰈙' 'edit hyprland.lua')"
)

[[ -x $panel ]] || exit 0

printf '%s\n' "${rows[@]}" |
    "$panel" --menu --title 'Settings' --icon '󰒔' \
             --subtitle 'neon dusk · system' >"$selfile" &
pid=$!
printf '%s\n' "$pid" >"$state"
wait "$pid" 2>/dev/null || true
rm -f "$state"
sel="$(cat "$selfile" 2>/dev/null || true)"
rm -f "$selfile"
[[ -z ${sel:-} ]] && exit 0

case "$sel" in
    appearance) cmd="nwg-look" ;;
    wallpaper)  cmd="$scripts/wallpaper-picker.sh" ;;
    audio)      cmd="pavucontrol" ;;
    network)    cmd="kitty -e iwctl" ;;
    bluetooth)  cmd="kitty -e bluetoothctl" ;;
    power)      cmd="$scripts/powermenu.sh" ;;
    customize)  cmd="$scripts/customize.sh" ;;
    config)     cmd="kitty -e vim $HOME/.config/hypr/hyprland.lua" ;;
    *)          exit 0 ;;
esac

setsid bash -c "$cmd" >/dev/null 2>&1 &
