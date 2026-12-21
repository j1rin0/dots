#!/usr/bin/env bash
# Animated "what changed" welcome screen.
#   welcome.sh --auto    show once per version (Hyprland autostart)
#   welcome.sh --force   replay it now (customize menu)
set -uo pipefail

export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-1}"

scripts="$HOME/.config/hypr/scripts"
RELEASE_VERSION="2.2"
RELEASE_NAME="Blue Christmas"
RELEASE_TAB="Blue Christmas · v2.2"
[[ -r $scripts/release.conf ]] && source "$scripts/release.conf"
state_dir="$HOME/.config/hypr/state"
state="$state_dir/welcome"
pidfile="$XDG_RUNTIME_DIR/hypr-welcome.pid"
version="$RELEASE_VERSION"

force=0
case "${1:-}" in
    --force|force) force=1 ;;
esac

mkdir -p "$state_dir"

# Clicking the menu entry again while it is open closes it.
if [[ -f $pidfile ]]; then
    pid="$(cat "$pidfile" 2>/dev/null || true)"
    if [[ -n ${pid:-} && $pid =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null; then
        kill "$pid" 2>/dev/null || true
        rm -f "$pidfile"
        exit 0
    fi
    rm -f "$pidfile"
fi

if (( force == 0 )) && [[ -r $state && "$(cat "$state" 2>/dev/null)" == "$version" ]]; then
    exit 0
fi

[[ -x $scripts/welcome.py ]] || exit 0

python3 "$scripts/welcome.py" --version "$version" --name "$RELEASE_NAME" &
pid=$!
printf '%s\n' "$pid" >"$pidfile"
wait "$pid" 2>/dev/null
rc=$?
rm -f "$pidfile"

# A clean close (key, click or the countdown) marks this version as seen; an
# interrupted run will simply show again next login.
if (( rc == 0 )); then
    printf '%s\n' "$version" >"$state"
fi
