#!/usr/bin/env bash
# Tokyo Night wallpaper gallery — bound to SUPER + W.
set -euo pipefail

DIR="$HOME/.config/hypr/wallpapers"
CONF="$HOME/.config/hypr/hyprpaper.conf"
THUMB_DIR="${XDG_CACHE_HOME:-$HOME/.cache}/hypr-wallpapers"

# Palette derived from the active wallpaper (theme.py writes palette.env).
PINK="#ff5c9e"; ORCHID="#c77dff"; BASE="#17111f"; BASE_TOP="#22192e"
TEXT="#f7edff"; MUTED="#8e7aa6"
[[ -r "$HOME/.config/hypr/state/palette.env" ]] && . "$HOME/.config/hypr/state/palette.env"

export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
if [[ -z ${HYPRLAND_INSTANCE_SIGNATURE:-} ]]; then
    HYPRLAND_INSTANCE_SIGNATURE="$(ls -1 "$XDG_RUNTIME_DIR/hypr" 2>/dev/null | head -1 || true)"
    [[ -n $HYPRLAND_INSTANCE_SIGNATURE ]] && export HYPRLAND_INSTANCE_SIGNATURE
fi
export WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-1}"

# Second SUPER + W closes the gallery.
state="$XDG_RUNTIME_DIR/hypr-wallpaper.pid"
selfile="$XDG_RUNTIME_DIR/hypr-wallpaper-sel"
if [[ -f $state ]]; then
    pid="$(cat "$state" 2>/dev/null || true)"
    if [[ -n ${pid:-} && $pid =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null; then
        kill "$pid" 2>/dev/null || true
        rm -f "$state"
        exit 0
    fi
    rm -f "$state"
fi
rm -f "$selfile"
trap 'rm -f "$state" "$selfile"' EXIT

MAGICK="$(command -v magick || command -v convert || true)"
[[ -n $MAGICK ]] || MAGICK=/usr/sbin/magick
[[ -x $MAGICK ]] || MAGICK=""

notify() {
    command -v notify-send >/dev/null && notify-send -i "$1" "Wallpaper" "$2" || true
}

if ! command -v hyprctl >/dev/null; then
    notify dialog-information "hyprctl not found"
    exit 1
fi

mapfile -t files < <(find "$DIR" -maxdepth 1 -type f \
    \( -iname '*.png' -o -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.webp' \) | sort)

if (( ${#files[@]} == 0 )); then
    notify dialog-information "No wallpapers in $DIR"
    exit 1
fi

mkdir -p "$THUMB_DIR" 2>/dev/null || THUMB_DIR=""

pretty() {
    basename "$1" | sed -E 's/\.[^.]+$//; s/^[0-9]+[-_]//; s/[-_]+/ /g' \
        | awk '{ for (i = 1; i <= NF; i++) $i = toupper(substr($i, 1, 1)) substr($i, 2) } 1'
}

thumb_for() {
    local src=$1 name thumb
    name="$(basename "${src%.*}")"
    thumb="$THUMB_DIR/$name.jpg"
    if [[ -n $MAGICK && -n $THUMB_DIR ]]; then
        if [[ ! -f $thumb || $src -nt $thumb ]]; then
            "$MAGICK" "$src" -auto-orient -resize '440x248^' -gravity center \
                -extent 440x248 -depth 8 -strip -quality 88 "$thumb" 2>/dev/null || thumb=$src
        fi
    else
        thumb=$src
    fi
    printf '%s\n' "$thumb"
}

tile() {
    local name=$1 title=$2 subtitle=$3
    local path="$THUMB_DIR/$name.jpg"
    # Random/Close tiles follow the palette, so refresh them on every open.
    if [[ $name != random && $name != close && -f $path ]]; then
        printf '%s\n' "$path"
        return
    fi
    [[ -z $MAGICK || -z $THUMB_DIR ]] && return
    local font
    font="$(fc-match -f '%{file}' 'NotoSans-Bold' 2>/dev/null | head -1)"
    local colors="$PINK-$ORCHID"
    [[ $name == close ]] && colors="$BASE_TOP-$BASE"
    "$MAGICK" -size 440x248 "gradient:$colors" -gravity center \
        -font "$font" -pointsize 38 -fill "${4:-$BASE}" -annotate +0-12 "$title" \
        -pointsize 16 -fill "${5:-$BASE}" -annotate +0+34 "$subtitle" \
        -depth 8 -strip "$path" 2>/dev/null || return
    printf '%s\n' "$path"
}

current="$(hyprctl hyprpaper listactive 2>/dev/null | sed -n 's/^[^:]*: //p' | head -1 || true)"

entries=()
labels=()
sources=()

for f in "${files[@]}"; do
    label="$(pretty "$f")"
    marker=""
    [[ $f == "$current" ]] && marker="● "
    display="${marker}$label"
    labels+=("$display")
    sources+=("$f")
    thumb="$(thumb_for "$f")"
    entries+=("img:${thumb}:text:${display}")
done

random_tile="$(tile random 'RANDOM' 'surprise me' "$BASE" "$BASE" || true)"
if [[ -n $random_tile ]]; then
    entries+=("img:${random_tile}:text:Random")
else
    entries+=("Random")
fi
labels+=("Random")
sources+=("__random__")

close_tile="$(tile close 'CLOSE' 'esc' "$TEXT" "$MUTED" || true)"
if [[ -n $close_tile ]]; then
    entries+=("img:${close_tile}:text:Close")
else
    entries+=("Close")
fi
labels+=("Close")
sources+=("__close__")

printf '%s\n' "${entries[@]}" |
    wofi --conf "$HOME/.config/wofi/wallpaper.conf" \
         --style "$HOME/.config/wofi/wallpaper.css" \
         --dmenu --prompt 'Wallpaper' >"$selfile" &
pid=$!
printf '%s\n' "$pid" >"$state"
wait "$pid" 2>/dev/null || true
rm -f "$state"
choice="$(cat "$selfile" 2>/dev/null || true)"
rm -f "$selfile"
[[ -n $choice ]] || exit 0

# wofi can return either the bare label or the full image escape line.
if [[ $choice == *":text:"* ]]; then
    choice="${choice##*:text:}"
fi

pick=""
for i in "${!labels[@]}"; do
    if [[ ${labels[i]} == "$choice" ]]; then
        pick="${sources[i]}"
        break
    fi
done
[[ -n $pick ]] || exit 0
[[ $pick == "__close__" ]] && exit 0
if [[ $pick == "__random__" ]]; then
    pick="${files[RANDOM % ${#files[@]}]}"
fi

# Persist the choice for the next hyprpaper start. Use the wildcard monitor so
# the saved wallpaper also works on VM outputs and external monitors.
escaped_pick="${pick//&/\\&}"
if [[ -f $CONF ]]; then
    if grep -qE '^[[:space:]]*path[[:space:]]*=' "$CONF"; then
        sed -i "s|^[[:space:]]*path[[:space:]]*=.*|    path = $escaped_pick|" "$CONF"
    else
        sed -i "\$i\\    path = $escaped_pick" "$CONF"
    fi
    if grep -qE '^[[:space:]]*monitor[[:space:]]*=' "$CONF"; then
        sed -i -E 's|^([[:space:]]*monitor[[:space:]]*=).*|\1 *|' "$CONF"
    else
        sed -i "\$i\\    monitor = *" "$CONF"
    fi
else
    mkdir -p "$(dirname "$CONF")"
    cat >"$CONF" <<EOF
# Hyprpaper 0.8+ config (special \`wallpaper\` block keyed by monitor)
splash = 0
splash_offset = 20
splash_opacity = 0.8
ipc = 1

wallpaper {
    monitor = *
    path = $pick
    fit_mode = cover
}
EOF
fi

monitor="$(hyprctl monitors -j 2>/dev/null | jq -r 'first(.[] | select(.focused) | .name) // empty' 2>/dev/null || true)"
if [[ -z $monitor ]]; then
    monitor="$(hyprctl monitors -j 2>/dev/null | jq -r '.[0].name // empty' 2>/dev/null || true)"
fi

apply_wallpaper() {
    if [[ -n $monitor ]] && hyprctl hyprpaper wallpaper "$monitor,$pick" >/dev/null 2>&1; then
        return 0
    fi
    hyprctl hyprpaper wallpaper ",$pick" >/dev/null 2>&1 || true
    hyprctl hyprpaper listactive 2>/dev/null | grep -Fq -- "$pick"
}

applied=0
if apply_wallpaper; then
    applied=1
fi
if (( ! applied )); then
    # hyprpaper may be missing, stale or still holding a per-monitor config
    # from an older install: restart it so the wildcard config takes effect.
    pkill -x hyprpaper >/dev/null 2>&1 || true
    for _ in $(seq 1 20); do
        pgrep -x hyprpaper >/dev/null 2>&1 || break
        sleep 0.05
    done
    setsid hyprpaper >/dev/null 2>&1 </dev/null &
    for _ in $(seq 1 40); do
        hyprctl hyprpaper listactive >/dev/null 2>&1 && break
        sleep 0.1
    done
    if apply_wallpaper; then
        applied=1
    fi
fi
(( applied )) && sleep 0.15

# Re-derive the Neon Dusk palette from the chosen wallpaper and reload the UI.
"$HOME/.config/hypr/scripts/theme.py" "$pick" --quiet >/dev/null 2>&1 || true

thumb="$(thumb_for "$pick")"
if (( applied )); then
    notify "$thumb" "$(pretty "$pick")"
else
    notify dialog-information "$(pretty "$pick") selected (hyprpaper is not running)"
fi
