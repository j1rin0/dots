#!/usr/bin/env bash
# Toggle the wofi typing pop (systemd user unit).
set -uo pipefail

if systemctl --user is-enabled --quiet keysound.service 2>/dev/null; then
    systemctl --user disable --now keysound.service >/dev/null 2>&1 || true
    notify-send -i "audio-volume-muted" "Typing pop" "Off" 2>/dev/null || true
else
    systemctl --user enable --now keysound.service >/dev/null 2>&1 || true
    notify-send -i "audio-volume-high" "Typing pop" "On — plays only inside wofi menus" 2>/dev/null || true
fi
