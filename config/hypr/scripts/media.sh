#!/usr/bin/env bash
# Now-playing panel — SUPER + P (the "movies" slot in ilyamiro's dots).
set -uo pipefail

export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-1}"

state="$XDG_RUNTIME_DIR/hypr-media.pid"
if [[ -f $state ]]; then
    pid="$(cat "$state" 2>/dev/null || true)"
    if [[ -n ${pid:-} && $pid =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null; then
        kill "$pid" 2>/dev/null || true
        rm -f "$state"
        exit 0
    fi
    rm -f "$state"
fi

PINK="#ff5c9e"; MINT="#6ee7d8"; ORCHID="#c77dff"; MUTED="#8e7aa6"
TEXT="#f7edff"; LIME="#7ee787"; PEACH="#ffa657"
[[ -r "$HOME/.config/hypr/state/palette.env" ]] && . "$HOME/.config/hypr/state/palette.env"
A="$PINK"; C="$MINT"; P="$ORCHID"; M="$MUTED"; T="$TEXT"; G="$LIME"; Y="$PEACH"
row() { printf '<span foreground="%s" weight="bold">%-18s</span><span foreground="%s">%s</span>\n' "$G" "$1" "$T" "$2"; }
sep() { printf '<span foreground="%s">────────────────────────────────────────────────────────────</span>\n' "$M"; }

if ! command -v playerctl >/dev/null 2>&1; then
    body="<span foreground=\"$M\">playerctl is not installed</span>"
else
    status="$(playerctl status 2>/dev/null || true)"
    if [[ -z $status ]]; then
        body="$(printf '<span foreground="%s" weight="bold">󰝚  NO MEDIA</span>\n' "$A"
                printf '<span foreground="%s">Start a player, then press Super + P again.</span>\n' "$M")"
    else
        artist="$(playerctl metadata artist 2>/dev/null || true)"
        title="$(playerctl metadata title 2>/dev/null || true)"
        album="$(playerctl metadata album 2>/dev/null || true)"
        player="$(playerctl metadata --format '{{playerName}}' 2>/dev/null || true)"
        [[ -z $title ]] && title="Unknown track"
        body="$(printf '<span foreground="%s" weight="bold">󰎆  NOW PLAYING</span>   <span foreground="%s">%s</span>\n' "$A" "$M" "${player:-player}"
                sep
                printf '<span foreground="%s" weight="bold" size="large">%s</span>\n' "$T" "$title"
                [[ -n $artist ]] && printf '<span foreground="%s">%s</span>\n' "$P" "$artist"
                [[ -n $album ]] && printf '<span foreground="%s">%s</span>\n' "$M" "$album"
                printf '\n'
                row "Status" "$status"
                row "Super + Space" "Play / pause"
                row "Media keys" "Previous / next"
                printf '\n'
                printf '<span foreground="%s">Player: %s</span>\n' "$M" "${player:-unknown}")"
    fi
fi

printf '%s\n' "$body" | wofi --dmenu \
    --conf "$HOME/.config/wofi/info.conf" \
    --style "$HOME/.config/wofi/info.css" \
    --cache-file /dev/null \
    --allow-markup >/dev/null &

pid=$!
echo "$pid" >"$state"
wait "$pid" 2>/dev/null || true
rm -f "$state"
