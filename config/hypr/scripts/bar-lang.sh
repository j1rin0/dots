#!/usr/bin/env bash
# Active keyboard layout for the optional bar widget.
# hyprland/language can sit on "…" until Hyprland emits a layout event, so
# query the device list directly instead.
set -uo pipefail

export HYPRLAND_INSTANCE_SIGNATURE="${HYPRLAND_INSTANCE_SIGNATURE:-$(ls -1 "${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/hypr" 2>/dev/null | head -1)}"

hyprctl -j devices 2>/dev/null | python3 -c '
import json, sys

try:
    data = json.load(sys.stdin)
except Exception:
    print("??")
    raise SystemExit(0)

boards = data.get("keyboards") or []
main = next((board for board in boards if board.get("main")), boards[0] if boards else None)
if not main:
    print("--")
    raise SystemExit(0)

layout = (main.get("layout") or "").split(",")[0].strip()
print(layout.upper() if layout else "--")
'
