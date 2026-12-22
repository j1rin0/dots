#!/usr/bin/env bash
# Customization menu — SUPER + H.
# Tabbed, ilyamiro-style guide drawn by the cairo neonpanel: Settings, System,
# Modules, Theme and About. Selecting a toggle applies it and reopens the menu.
set -uo pipefail

export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-1}"

scripts="$HOME/.config/hypr/scripts"
RELEASE_VERSION="2.2"
RELEASE_NAME="Blue Christmas"
RELEASE_TAB="Blue Christmas · v2.2"
[[ -r $scripts/release.conf ]] && source "$scripts/release.conf"
panel="$scripts/neonpanel.py"
state="$XDG_RUNTIME_DIR/hypr-customize.pid"

# Clicking SUPER + H again while the guide is open closes it.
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
widget_file="$dir/widgets"
desktop_file="$dir/desktop"
touch "$widget_file" "$desktop_file"

[[ -x $panel ]] || exit 0

get() { [[ -r "$dir/$1" ]] && cat "$dir/$1" || printf '%s' "$2"; }
bar_get() {
    [[ -r "$dir/bar.conf" ]] || { printf '%s' "$2"; return; }
    awk -F= -v key="$1" '$1 == key { print $2; exit }' "$dir/bar.conf"
}

human() {
    awk -v n="${1:-0}" 'BEGIN { split("B KiB MiB GiB TiB", u, " "); i = 1; while (n >= 1024 && i < 5) { n /= 1024; i++ } printf "%.1f %s", n, u[i] }'
}

uptime_human() {
    awk '{ s = int($1); printf "%dd %dh", s/86400, (s%86400)/3600 }' /proc/uptime
}

row() { printf '%s\t%s\t%s\t%s\t%s' "$@"; }

# id | label | icon | description
modules=(
    "cpugraph|CPU history graph|󰻠|sparkline of the last two minutes"
    "ramgraph|RAM history graph|󰍛|memory use over the last two minutes"
    "netspeed|Network speed|󰖟|live download and upload rate"
    "disk|Disk usage|󰋊|root filesystem percentage"
    "language|Keyboard layout|󰌌|compact US layout indicator"
    "bluetooth|Bluetooth|󰂯|adapter status and connected devices"
    "tray|System tray|󰍹|status icons for running apps"
)

desktop_widgets=(
    "clock|Clock card|󰥔|big gradient time with date and seconds · right edge of desktop"
    "calendar|Calendar card|󰃭|month grid with today highlighted"
    "system|System monitor|󰻠|live CPU, memory and disk bars"
)

# Wallpaper palette fallbacks (theme.py writes state/palette.env).
BASE="#17111f"; BASE_TOP="#22192e"; PINK="#ff5c9e"; ORCHID="#c77dff"
PEACH="#ffa657"; MINT="#6ee7d8"; LIME="#7ee787"; ROSE="#ff6b81"
TEXT="#f7edff"; MUTED="#8e7aa6"
THEME_TITLE="Neon Dusk"; THEME_SOURCE=""

toggle_module() {
    local id=$1
    if grep -qx "$id" "$widget_file"; then
        grep -vx "$id" "$widget_file" >"$widget_file.tmp" 2>/dev/null || true
        mv "$widget_file.tmp" "$widget_file"
    else
        printf '%s\n' "$id" >>"$widget_file"
    fi
    python3 "$scripts/bar-apply.py" >/dev/null 2>&1 || true
}

toggle_desktop() {
    local id=$1
    if grep -qx "$id" "$desktop_file"; then
        grep -vx "$id" "$desktop_file" >"$desktop_file.tmp" 2>/dev/null || true
        mv "$desktop_file.tmp" "$desktop_file"
    else
        printf '%s\n' "$id" >>"$desktop_file"
    fi
    "$scripts/desktop-widgets.sh" reload >/dev/null 2>&1 || true
}

# Every loop rebuilds the rows so toggles are reflected immediately.
start_tab=0
while true; do
    xmas="$(get xmas off)"
    animations="$(get animations on)"
    snow="$(get snow on)"
    height="$(bar_get height 38)";       height="${height:-38}"
    position="$(bar_get position top)";  position="${position:-top}"
    opacity="$(bar_get opacity 0.94)";   opacity="${opacity:-0.94}"
    opacity_pct="$(awk -v v="$opacity" 'BEGIN { printf "%d", v * 100 }')"
    if systemctl --user is-enabled --quiet keysound.service 2>/dev/null; then
        sound=on
    else
        sound=off
    fi
    widgets="$(grep -c . "$widget_file" 2>/dev/null || true)"
    [[ -z ${widgets:-} ]] && widgets=0
    desktop_count="$(grep -c . "$desktop_file" 2>/dev/null || true)"
    [[ -z ${desktop_count:-} ]] && desktop_count=0
    update_version=""
    update_name=""
    if [[ -r "$dir/update-available" ]]; then
        mapfile -t _update_info < "$dir/update-available"
        update_version="${_update_info[0]:-}"
        update_name="${_update_info[1]:-}"
    fi

    # System snapshot for the System tab.
    model="$(awk -F': ' '/model name/{print $2; exit}' /proc/cpuinfo | sed 's/ with Radeon.*//')"
    read -r _ mem_total mem_used _ _ _ mem_avail < <(free -b | awk 'NR==2')
    mem_pct=$(( mem_used * 100 / mem_total ))
    cpu_pct=0
    if [[ -r $XDG_RUNTIME_DIR/hypr-sysstat ]]; then
        cpu_pct="$(tail -1 "$XDG_RUNTIME_DIR/hypr-sysstat" 2>/dev/null | awk '{print $1}')"
    fi
    [[ ${cpu_pct:-} =~ ^[0-9]+$ ]] || cpu_pct=0
    iface="$(ip -o -4 route show default 2>/dev/null | awk '{print $5; exit}')"
    ssid=""
    if [[ -n ${iface:-} ]] && command -v nmcli >/dev/null 2>&1; then
        ssid="$(nmcli -t -f ACTIVE,SSID dev wifi 2>/dev/null | awk -F: '$1=="yes"{print $2; exit}')"
    fi
    net_desc="${iface:-no link}"
    [[ -n $ssid ]] && net_desc="$iface · $ssid"
    cap=0; bat_state="no battery"
    for p in /sys/class/power_supply/BAT*/; do
        if [[ -d $p ]]; then
            cap="$(cat "$p/capacity" 2>/dev/null || echo 0)"
            bat_state="$(cat "$p/status" 2>/dev/null || echo Unknown)"
        fi
    done
    read -r disk_total disk_used disk_avail disk_pct < <(df -B1 / | awk 'NR==2{gsub(/%/,"",$5); print $2, $3, $4, $5}')
    os_name="$(sed -n 's/^PRETTY_NAME="\(.*\)"/\1/p' /etc/os-release 2>/dev/null | head -1)"
    kernel="$(uname -r)"
    host="$(uname -n)"
    up="$(uptime_human)"
    tz="$(timedatectl show -p Timezone --value 2>/dev/null || echo local)"

    rows=()

    # ------------------------------------------------------------ settings ---
    rows+=("$(row '#TAB' 'Settings' '' '󰒓' '')")
    rows+=("$(row - 'APPEARANCE' '' '' '')")
    rows+=("$(row xmas   'Christmas decorations' "$xmas" '󰟶' 'santa hats, garlands and festive borders')")
    rows+=("$(row height 'Bar height' "${height}px" '󰁝' 'cycle 34, 38 and 44 pixels')")
    rows+=("$(row position 'Bar position' "$position" '󰓡' 'top or bottom of the screen')")
    rows+=("$(row opacity 'Bar opacity' "${opacity_pct}%" '󰃣' '70, 82 or 94 percent')")
    rows+=("$(row wallpaper 'Wallpaper gallery' '' '󰸉' 'sixteen neon dusk walls')")
    rows+=("$(row - 'EXPERIENCE' '' '' '')")
    rows+=("$(row anim  'Animations' "$animations" '󰔨' 'window slides, workspace eases, fades')")
    rows+=("$(row sound 'Typing pop sound' "$sound" '󰕾' 'only while a menu is open')")
    rows+=("$(row snow  'Lock-screen snow' "$snow" '󰔄' 'falling flakes instead of a static lock')")
    rows+=("$(row - 'MAINTENANCE' '' '' '')")
    rows+=("$(row reload 'Reload Hyprland + bar' '' '󰑓' 'apply config changes')")

    # -------------------------------------------------------------- system ---
    rows+=("$(row '#TAB' 'System' '' '󰌢' '')")
    rows+=("$(row - 'THIS MACHINE' '' '' '')")
    rows+=("$(row sys-cpu  'Processor' "${cpu_pct}%" '󰻠' "$model · click for the live chart")")
    rows+=("$(row sys-mem  'Memory' "${mem_pct}%" '󰍛' "$(human "$mem_used") of $(human "$mem_total") used · click for details")")
    rows+=("$(row sys-net  'Network' "${iface:-off}" '󰖩' "$net_desc · click for details")")
    rows+=("$(row sys-bat  'Battery' "${cap}%" '󰁹' "$bat_state · click for details")")
    rows+=("$(row sys-disk 'Disk' "${disk_pct}%" '󰋊' "$(human "$disk_avail") free of $(human "$disk_total") · click to copy")")
    rows+=("$(row - 'SESSION' '' '' '')")
    rows+=("$(row info-user   'User' "$USER" '󰀄' "$host · click to copy")")
    rows+=("$(row info-os     'System' '' '󰣇' "$os_name · click to copy")")
    rows+=("$(row info-kernel 'Kernel' "$kernel" '󰌽' 'linux · click to copy')")
    rows+=("$(row info-uptime 'Uptime' "$up" '󰥔' 'since last boot · click to copy')")
    rows+=("$(row sys-clock   'Local time' "$(date +%H:%M)" '󰃰' "$tz · click for date, week and uptime")")

    # ------------------------------------------------------------- modules ---
    rows+=("$(row '#TAB' 'Modules' '' '󰣆' '')")
    rows+=("$(row - 'BAR MODULES' '' '' '')")
    for item in "${modules[@]}"; do
        IFS='|' read -r id label icon desc <<<"$item"
        if grep -qx "$id" "$widget_file"; then mark="on"; else mark="off"; fi
        rows+=("$(row "mod-$id" "$label" "$mark" "$icon" "$desc")")
    done
    rows+=("$(row - 'LAYOUT' '' '' '')")
    rows+=("$(row modules-reset 'Reset bar widgets' "$widgets on" '󰑓' 'turn every optional module off')")
    rows+=("$(row - 'DESKTOP WIDGETS' '' '' '')")
    for item in "${desktop_widgets[@]}"; do
        IFS='|' read -r id label icon desc <<<"$item"
        if grep -qx "$id" "$desktop_file"; then mark="on"; else mark="off"; fi
        rows+=("$(row "desk-$id" "$label" "$mark" "$icon" "$desc")")
    done
    rows+=("$(row desktop-reset 'Reset desktop widgets' "$desktop_count on" '󰑓' 'turn every desktop widget off')")

    # --------------------------------------------------------------- theme ---
    [[ -r "$dir/palette.env" ]] && . "$dir/palette.env"
    rows+=("$(row '#TAB' 'Theme' '' '󰏘' '')")
    rows+=("$(row - "PALETTE · ${THEME_TITLE:-Neon Dusk}" '' '' '')")
    rows+=("$(row theme-sync 'Auto theme from wallpaper' 'on' '󰸉' "follows ${THEME_SOURCE:-the current wallpaper} · click to resample")")
    palette=(
        "$BASE|Background|plum base tinted by the wallpaper"
        "$BASE_TOP|Surface|card gradient top"
        "$PINK|Accent|primary accent from the wallpaper"
        "$ORCHID|Secondary|orchid highlight from the wallpaper"
        "$PEACH|Warm|warm highlight"
        "$MINT|Cool|cool highlight"
        "$LIME|Success|success"
        "$ROSE|Warning|warning"
        "$TEXT|Text|foreground"
        "$MUTED|Muted|secondary text"
    )
    rows+=("$(row - 'COLOURS · CLICK TO COPY' '' '' '')")
    for item in "${palette[@]}"; do
        IFS='|' read -r hex name desc <<<"$item"
        rows+=("$(row "palette-${hex#\#}" "$name" "$hex" '󰏘' "$desc")")
    done

    # --------------------------------------------------------------- about ---
    rows+=("$(row '#TAB' 'About' '' '󰋼' '')")
    rows+=("$(row - 'NEON DUSK' '' '' '')")
    rows+=("$(row info-version 'Version' "$RELEASE_VERSION" '󰋼' "the $RELEASE_NAME update · animated launcher + blue christmas")")
    rows+=("$(row whatsnew "$RELEASE_TAB" '' '󰂚' "replay the v$RELEASE_VERSION animated changelog")")
    if [[ -n $update_version ]]; then
        rows+=("$(row update-now "Update to v$update_version" "$update_name" '󰚰' "new release ${update_name} is out · click to update in a terminal")")
    fi
    rows+=("$(row github 'GitHub repository' 'j1rin0/dots' '󰊤' 'open the dots on github')")
    rows+=("$(row - 'THE RICE' '' '' '')")
    rows+=("$(row info-vibed 'Entirely vibecoded' '' '󰚩' 'every line of this config was generated by an AI')")
    rows+=("$(row info-keys 'Keybinds' 'super + h' '󰌌' 'super + q close · super + return terminal · super + h customize')")

    selfile="$XDG_RUNTIME_DIR/hypr-customize-sel"
    printf '%s\n' "${rows[@]}" |
        "$panel" --menu --tabs --tab-index "$start_tab" --title 'Customize' \
                 --icon '󰒓' --subtitle 'neon dusk · super + h' >"$selfile" &
    pid=$!
    printf '%s\n' "$pid" >"$state"
    wait "$pid" 2>/dev/null || true
    rm -f "$state"
    sel="$(cat "$selfile" 2>/dev/null || true)"
    rm -f "$selfile"

    case "$sel" in
        '') break ;;
        xmas)      start_tab=0; "$scripts/xmas.sh" toggle ;;
        anim)      start_tab=0; "$scripts/toggle-anim.sh" ;;
        sound)     start_tab=0; "$scripts/toggle-keysound.sh" ;;
        snow)      start_tab=0; "$scripts/toggle-snow.sh" ;;
        height)    start_tab=0; "$scripts/bar-set.sh" height ;;
        position)  start_tab=0; "$scripts/bar-set.sh" position ;;
        opacity)   start_tab=0; "$scripts/bar-set.sh" opacity ;;
        mod-*)
            start_tab=2
            toggle_module "${sel#mod-}"
            ;;
        modules-reset)
            start_tab=2
            : >"$widget_file"
            python3 "$scripts/bar-apply.py" >/dev/null 2>&1 || true
            ;;
        desk-*)
            start_tab=2
            toggle_desktop "${sel#desk-}"
            ;;
        desktop-reset)
            start_tab=2
            : >"$desktop_file"
            "$scripts/desktop-widgets.sh" reload >/dev/null 2>&1 || true
            ;;
        theme-sync)
            start_tab=3
            "$scripts/theme.py" --quiet >/dev/null 2>&1 || true
            ;;
        palette-*)
            start_tab=3
            hex="#${sel#palette-}"
            if command -v wl-copy >/dev/null 2>&1; then
                printf '%s' "$hex" | wl-copy
                command -v notify-send >/dev/null 2>&1 &&
                    notify-send -a 'Neon Dusk' 'Colour copied' "$hex" >/dev/null 2>&1
            fi
            ;;
        sys-cpu)  setsid "$scripts/sysinfo.sh" cpu >/dev/null 2>&1 & break ;;
        sys-mem)  setsid "$scripts/sysinfo.sh" memory >/dev/null 2>&1 & break ;;
        sys-net)  setsid "$scripts/sysinfo.sh" network >/dev/null 2>&1 & break ;;
        sys-bat)  setsid "$scripts/sysinfo.sh" battery >/dev/null 2>&1 & break ;;
        sys-clock) setsid "$scripts/sysinfo.sh" clock >/dev/null 2>&1 & break ;;
        sys-disk)
            start_tab=1
            text="$disk_pct% used · $(human "$disk_avail") free of $(human "$disk_total")"
            command -v wl-copy >/dev/null 2>&1 &&
                printf '%s' "$text" | wl-copy
            ;;
        info-user)
            start_tab=1
            command -v wl-copy >/dev/null 2>&1 &&
                printf '%s' "$USER@$host" | wl-copy
            ;;
        info-os)
            start_tab=1
            command -v wl-copy >/dev/null 2>&1 &&
                printf '%s' "$os_name" | wl-copy
            ;;
        info-kernel)
            start_tab=1
            command -v wl-copy >/dev/null 2>&1 &&
                printf '%s' "$kernel" | wl-copy
            ;;
        info-uptime)
            start_tab=1
            command -v wl-copy >/dev/null 2>&1 &&
                printf '%s' "$up" | wl-copy
            ;;
        info-version|info-vibed|info-keys)
            start_tab=4
            ;;
        whatsnew)  "$scripts/welcome.sh" --force; break ;;
        update-now)
            setsid "$scripts/update.sh" >/dev/null 2>&1 &
            break
            ;;
        wallpaper) "$scripts/wallpaper-picker.sh"; break ;;
        github)    xdg-open 'https://github.com/j1rin0/dots' >/dev/null 2>&1 & break ;;
        reload)    "$scripts/reload.sh"; break ;;
        *) break ;;
    esac
done
