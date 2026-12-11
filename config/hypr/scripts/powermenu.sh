#!/usr/bin/env bash
# Wofi power menu
chosen=$(printf "󰌾  Lock\n󰍃  Logout\n󰤄  Suspend\n󰜉  Reboot\n⏻  Shutdown" \
    | wofi --dmenu --prompt "Power" --width 260 --height 300)

case "$chosen" in
    *Lock*)     hyprlock ;;
    *Logout*)   hyprctl dispatch exit ;;
    *Suspend*)  systemctl suspend ;;
    *Reboot*)   systemctl reboot ;;
    *Shutdown*) systemctl poweroff ;;
esac
