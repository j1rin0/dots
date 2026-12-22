#!/usr/bin/env bash
# Download and run the latest Neon Dusk installer in a visible terminal.
# Used by the update reminder's "Update now" action and Customize -> About.
set -uo pipefail

export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"

# When launched from a systemd user service the compositor variables may be
# missing; recover the first Wayland socket in the runtime directory.
if [[ -z ${WAYLAND_DISPLAY:-} ]]; then
    for sock in "$XDG_RUNTIME_DIR"/wayland-*; do
        [[ -S $sock ]] || continue
        WAYLAND_DISPLAY="${sock##*/}"
        break
    done
    export WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-1}"
fi
if [[ -z ${DBUS_SESSION_BUS_ADDRESS:-} && -S "$XDG_RUNTIME_DIR/bus" ]]; then
    export DBUS_SESSION_BUS_ADDRESS="unix:path=$XDG_RUNTIME_DIR/bus"
fi

exec kitty --title "Neon Dusk update" sh -c '
    printf "\n  Neon Dusk update\n  ─────────────────\n\n"
    curl -fsSL https://raw.githubusercontent.com/j1rin0/dots/main/install.sh | bash
    rc=$?
    printf "\n"
    if [ "$rc" -eq 0 ]; then
        printf "  Update finished. Log out and back in to load the new version.\n\n"
    else
        printf "  Update failed (exit %s). Check the messages above.\n\n" "$rc"
    fi
    printf "  Press Enter to close... "
    read -r _
'
