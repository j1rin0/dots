#!/usr/bin/env bash
# sysinfo.sh — click a waybar module to show a detail panel.
# Usage: sysinfo.sh [cpu|memory|network|battery|audio|clock|system]
set -uo pipefail

module=${1:-system}
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-1}"

state="$XDG_RUNTIME_DIR/hypr-sysinfo.pid"

# Clicking any module while the panel is open closes it.
if [[ -f $state ]]; then
    pid="$(cat "$state" 2>/dev/null || true)"
    if [[ -n ${pid:-} && $pid =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null; then
        kill "$pid" 2>/dev/null || true
        for _ in $(seq 1 20); do
            kill -0 "$pid" 2>/dev/null || break
            sleep 0.03
        done
        kill -9 "$pid" 2>/dev/null || true
        rm -f "$state"
        exit 0
    fi
    rm -f "$state"
fi

ACCENT="#ff5c9e"
CYAN="#6ee7d8"
PURPLE="#c77dff"
GREEN="#7ee787"
YELLOW="#ffe08a"
RED="#ff6b81"
MUTED="#8e7aa6"
TEXT="#f7edff"

esc() { printf '%s' "$1" | sed 's/&/\&amp;/g; s/</\&lt;/g; s/>/\&gt;/g'; }
c()   { printf '<span foreground="%s">%s</span>' "$1" "$(esc "$2")"; }
b()   { printf '<span foreground="%s" weight="bold">%s</span>' "$1" "$(esc "$2")"; }
d()   { printf '<span foreground="%s">%s</span>' "$MUTED" "$(esc "$1")"; }
sep() { d "────────────────────────────────────────────────────────────────────────"; }

bar() {
    local pct=$1 width=${2:-18} color f="" e="" i filled
    pct=${pct%%.*}
    (( pct < 0 )) && pct=0
    (( pct > 100 )) && pct=100
    if   (( pct >= 85 )); then color=$RED
    elif (( pct >= 60 )); then color=$YELLOW
    else                        color=$GREEN
    fi
    filled=$(( pct * width / 100 ))
    (( pct > 0 && filled == 0 )) && filled=1
    (( pct < 100 && filled >= width )) && filled=$(( width - 1 ))
    for ((i = 0; i < filled; i++)); do f+="█"; done
    for ((i = filled; i < width; i++)); do e+="░"; done
    printf '%s%s' "$(c "$color" "$f")" "$(c "#4d3866" "$e")"
}

human() {
    awk -v n="${1:-0}" 'BEGIN { split("B KiB MiB GiB TiB", u, " "); i = 1; while (n >= 1024 && i < 5) { n /= 1024; i++ } printf "%.1f %s", n, u[i] }'
}

uptime_human() {
    awk '{ s = int($1); printf "%dd %dh %dm", s/86400, (s%86400)/3600, (s%3600)/60 }' /proc/uptime
}

host="$(uname -n)"
stamp="$(date '+%a %d %b %Y  %H:%M')"
lines=()

case "$module" in
    cpu)     title="CPU";       icon="󰻠" ;;
    memory)  title="MEMORY";    icon="󰍛" ;;
    network) title="NETWORK";   icon="󰖩" ;;
    battery) title="BATTERY";   icon="󰁹" ;;
    audio)   title="AUDIO";     icon="󰕾" ;;
    clock)   title="DATE & TIME"; icon="󰃰" ;;
    *)       title="SYSTEM";    icon="󰒋" ;;
esac

lines+=("$(b "$ACCENT" "$icon  ${title} DETAILS")   $(d "$host · $stamp")")
lines+=("$(sep)")

case "$module" in
cpu)
    model="$(awk -F': ' '/model name/{print $2; exit}' /proc/cpuinfo)"
    threads="$(nproc)"
    cores="$(lscpu -p=Core,Socket 2>/dev/null | grep -v '^#' | sort -u | wc -l)"
    s1="$(mktemp)"; s2="$(mktemp)"
    awk '/^cpu[0-9]* /{ t=$2+$3+$4+$5+$6+$7+$8+$9; printf "%s %d %d\n", $1, t, $5+$6 }' /proc/stat >"$s1"
    sleep 0.18
    awk '/^cpu[0-9]* /{ t=$2+$3+$4+$5+$6+$7+$8+$9; printf "%s %d %d\n", $1, t, $5+$6 }' /proc/stat >"$s2"
    usage="$(awk 'NR==FNR{t[$1]=$2; i[$1]=$3; next} $1=="cpu"{dt=$2-t[$1]; di=$3-i[$1]; if(dt>0) printf "%d", 100*(dt-di)/dt}' "$s1" "$s2")"
    percpu="$(awk 'NR==FNR{t[$1]=$2; i[$1]=$3; next} $1!="cpu"{dt=$2-t[$1]; di=$3-i[$1]; if(dt>0) printf "C%s %d%%  ", substr($1,4), 100*(dt-di)/dt}' "$s1" "$s2")"
    rm -f "$s1" "$s2"
    freq="$(awk '/cpu MHz/{s+=$NF; n++} END{ if(n) printf "%.2f GHz", s/n/1000 }' /proc/cpuinfo)"
    temp=""
    for h in /sys/class/hwmon/hwmon*/; do
        if [[ "$(cat "$h/name" 2>/dev/null)" == k10temp ]]; then
            temp="$(( $(cat "$h/temp1_input" 2>/dev/null || echo 0) / 1000 ))°C"
        fi
    done
    gpu_busy=""; gpu_temp=""
    for f in /sys/class/drm/card*/device/gpu_busy_percent; do
        [[ -r $f ]] && gpu_busy="$(cat "$f" 2>/dev/null)"
    done
    for h in /sys/class/hwmon/hwmon*/; do
        if [[ "$(cat "$h/name" 2>/dev/null)" == amdgpu ]]; then
            gpu_temp="$(( $(cat "$h/temp1_input" 2>/dev/null || echo 0) / 1000 ))°C"
        fi
    done
    load="$(awk '{printf "%s  %s  %s", $1, $2, $3}' /proc/loadavg)"

    lines+=("$(b "$CYAN" "Processor")   $model")
    lines+=("")
    lines+=("$(d "Cores")      ${cores}c / ${threads}t        $(d "Frequency")   ${freq:-n/a}")
    lines+=("$(d "Load")       $load        $(d "Temp")        ${temp:-n/a}")
    [[ -n $gpu_busy ]] && lines+=("$(d "GPU")        $(c "$TEXT" "Radeon Vega 8")   $(bar "$gpu_busy" 10)  ${gpu_busy}%   $(d "Temp")  ${gpu_temp:-n/a}")
    lines+=("")
    lines+=("$(d "Usage")      $(bar "$usage" 22)  ${usage}%")
    [[ -n ${percpu:-} ]] && lines+=("$(d "Per core")   ${percpu%  }")
    lines+=("")
    lines+=("$(d "Top processes (CPU)")")
    while IFS= read -r row; do
        lines+=("$(c "$TEXT" "$row")")
    done < <(ps -eo pcpu=,comm= --sort=-pcpu | awk '$2 != "ps" {printf "  %5.0f%%   %s\n", $1, $2}' | head -4)
    ;;
memory)
    read -r _ total used free shared cache avail < <(free -b | awk 'NR==2')
    read -r _ stotal sused _ < <(free -b | awk 'NR==3' || true)
    pct=$(( used * 100 / total ))
    swap_pct=0
    (( stotal > 0 )) && swap_pct=$(( sused * 100 / stotal ))

    lines+=("$(d "RAM")        $(bar "$pct" 22)  ${pct}%   $(c "$TEXT" "$(human "$used") / $(human "$total")")")
    lines+=("$(d "Available")  $(c "$TEXT" "$(human "$avail")")        $(d "Cached")   $(c "$TEXT" "$(human "$cache")")")
    lines+=("$(d "Shared")     $(c "$TEXT" "$(human "$shared")")        $(d "Free")     $(c "$TEXT" "$(human "$free")")")
    lines+=("$(d "Swap")       $(bar "$swap_pct" 22)  ${swap_pct}%   $(c "$TEXT" "$(human "$sused") / $(human "$stotal")")")
    read -r disk_total disk_used disk_avail disk_pct < <(df -B1 / | awk 'NR==2{gsub(/%/,"",$5); print $2, $3, $4, $5}')
    lines+=("$(d "Disk")       $(bar "$disk_pct" 22)  ${disk_pct}%   $(c "$TEXT" "$(human "$disk_used") / $(human "$disk_total")")")
    lines+=("")
    lines+=("$(d "Top processes (memory)")")
    while IFS= read -r row; do
        lines+=("$(c "$TEXT" "$row")")
    done < <(ps -eo rss=,comm= --sort=-rss | awk '{printf "  %6.0f MB   %s\n", $1/1024, $2}' | head -5)
    ;;
network)
    iface="$(ip -o -4 route show default 2>/dev/null | awk '{print $5; exit}')"
    if [[ -z ${iface:-} ]]; then
        lines+=("$(d "No active IPv4 connection")")
    else
        ipv4="$(ip -4 -o addr show dev "$iface" 2>/dev/null | awk '{print $4}' | cut -d/ -f1 | head -1)"
        gateway="$(ip -4 route show default 2>/dev/null | awk '{print $3; exit}')"
        state_link="$(cat "/sys/class/net/$iface/operstate" 2>/dev/null || echo unknown)"
        mac="$(cat "/sys/class/net/$iface/address" 2>/dev/null || echo n/a)"
        rx="$(cat "/sys/class/net/$iface/statistics/rx_bytes" 2>/dev/null || echo 0)"
        tx="$(cat "/sys/class/net/$iface/statistics/tx_bytes" 2>/dev/null || echo 0)"
        speed="$(cat "/sys/class/net/$iface/speed" 2>/dev/null || echo 0)"
        [[ $speed == -1 ]] && speed=0
        ssid=""; signal=""; security=""
        if command -v nmcli >/dev/null 2>&1 && systemctl is-active --quiet NetworkManager 2>/dev/null; then
            ssid="$(nmcli -t -f ACTIVE,SSID dev wifi 2>/dev/null | awk -F: '$1=="yes"{print $2; exit}')"
            signal="$(nmcli -t -f ACTIVE,SIGNAL dev wifi 2>/dev/null | awk -F: '$1=="yes"{print $2"%"; exit}')"
        elif command -v iwctl >/dev/null 2>&1; then
            wifi="$(iwctl station "$iface" show 2>/dev/null | sed 's/\x1b\[[0-9;]*m//g')"
            ssid="$(sed -n 's/^[[:space:]]*Connected network[[:space:]]*//p' <<<"$wifi" | sed 's/[[:space:]]*$//' | head -1)"
            security="$(sed -n 's/^[[:space:]]*Security[[:space:]]*//p' <<<"$wifi" | sed 's/[[:space:]]*$//' | head -1)"
            rssi="$(sed -n 's/^[[:space:]]*RSSI[[:space:]]*//p' <<<"$wifi" | awk '{print $1; exit}')"
            quality="$(awk -v i="$iface" '$1 == i":" {gsub(/\./,"",$3); printf "%d", $3*100/70}' /proc/net/wireless 2>/dev/null)"
            [[ -n ${quality:-} ]] && signal="${quality}%"
            [[ -n ${rssi:-} ]] && signal="${signal:+$signal }($rssi dBm)"
        fi
        lines+=("$(d "Interface")  $(c "$TEXT" "$iface")   $(d "State")  $(c "$TEXT" "$state_link")")
        [[ -n $ssid ]] && lines+=("$(d "Network")    $(c "$TEXT" "$ssid")")
        [[ -n $signal ]] && lines+=("$(d "Signal")     $(c "$TEXT" "$signal")   $(d "Security")  $(c "$TEXT" "${security:-n/a}")")
        lines+=("$(d "IPv4")       $(c "$TEXT" "${ipv4:-n/a}")")
        lines+=("$(d "Gateway")    $(c "$TEXT" "${gateway:-n/a}")   $(d "MAC")  $(c "$TEXT" "$mac")")
        (( speed > 0 )) && lines+=("$(d "Link speed") $(c "$TEXT" "${speed} Mb/s")")
        lines+=("")
        lines+=("$(d "Traffic")    $(c "$GREEN" "↓ $(human "$rx")")      $(c "$CYAN" "↑ $(human "$tx")")")
    fi
    ;;
battery)
    bat=""
    for p in /sys/class/power_supply/BAT*/; do [[ -d $p ]] && bat=${p%/}; done
    if [[ -z $bat ]]; then
        lines+=("$(d "No battery detected")")
    else
        rd() { cat "$bat/$1" 2>/dev/null || true; }
        status="$(rd status)"; [[ -n $status ]] || status=Unknown
        cap="$(rd capacity)"; [[ -n $cap ]] || cap=0
        cycles="$(rd cycle_count)"; [[ -n $cycles ]] || cycles=n/a
        voltage="$(rd voltage_now)"; [[ -n $voltage ]] || voltage=0
        current="$(rd current_now)"; [[ -n $current ]] || current=0
        power_now="$(rd power_now)"
        charge_now="$(rd charge_now)"
        charge_full="$(rd charge_full)"
        charge_design="$(rd charge_full_design)"
        energy_now="$(rd energy_now)"
        energy_full="$(rd energy_full)"
        energy_design="$(rd energy_full_design)"
        if [[ -n $charge_now ]]; then
            energy="$(awk -v c="$charge_now" -v v="$voltage" 'BEGIN{printf "%.2f", c*v/1e12}')"
            full="$(awk -v c="$charge_full" -v v="$voltage" 'BEGIN{printf "%.2f", c*v/1e12}')"
            health="$(awk -v c="$charge_full" -v d="$charge_design" 'BEGIN{ if(d>0) printf "%d", c*100/d; else print 0 }')"
            mins="$(awk -v c="$charge_now" -v i="$current" 'BEGIN{ if(i>0) printf "%d", c*60/i; else print 0 }')"
            mins_full="$(awk -v a="$charge_now" -v b="$charge_full" -v i="$current" 'BEGIN{ if(i>0) printf "%d", (b-a)*60/i; else print 0 }')"
        else
            energy="$(awk -v e="${energy_now:-0}" 'BEGIN{printf "%.2f", e/1e6}')"
            full="$(awk -v e="${energy_full:-0}" 'BEGIN{printf "%.2f", e/1e6}')"
            health="$(awk -v f="${energy_full:-0}" -v d="${energy_design:-0}" 'BEGIN{ if(d>0) printf "%d", f*100/d; else print 0 }')"
            mins="$(awk -v a="${energy_now:-0}" -v i="$current" 'BEGIN{ if(i>0) printf "%d", a*60/i; else print 0 }')"
            mins_full="$(awk -v a="${energy_now:-0}" -v b="${energy_full:-0}" -v i="$current" 'BEGIN{ if(i>0) printf "%d", (b-a)*60/i; else print 0 }')"
        fi
        if [[ -n $power_now ]]; then
            watts="$(awk -v p="$power_now" 'BEGIN{printf "%.1f", p/1e6}')"
        else
            watts="$(awk -v i="$current" -v v="$voltage" 'BEGIN{printf "%.1f", i*v/1e12}')"
        fi
        ac="unknown"
        for p in /sys/class/power_supply/AC*/; do
            [[ -d $p ]] && ac="$(cat "$p/online" 2>/dev/null || echo 0)"
        done
        time_left=""
        if [[ $status == Discharging ]] && (( mins > 0 )); then
            time_left="$(( mins / 60 ))h $(( mins % 60 ))m remaining"
        elif [[ $status == Charging ]] && (( mins_full > 0 )); then
            time_left="$(( mins_full / 60 ))h $(( mins_full % 60 ))m until full"
        fi

        lines+=("$(d "Battery")    $(bar "$cap" 22)  ${cap}%   $(c "$TEXT" "$status")")
        [[ -n $time_left ]] && lines+=("$(d "Time")       $(c "$TEXT" "$time_left")")
        lines+=("$(d "Power draw") $(c "$TEXT" "${watts} W")      $(d "AC")  $(c "$TEXT" "$ac")")
        lines+=("$(d "Energy")     $(c "$TEXT" "${energy} Wh / ${full} Wh")")
        lines+=("$(d "Health")     $(c "$TEXT" "${health}%")      $(d "Cycles")  $(c "$TEXT" "$cycles")")
    fi
    ;;
audio)
    if ! command -v wpctl >/dev/null 2>&1; then
        lines+=("$(d "wpctl not available")")
    else
        info="$(wpctl get-volume @DEFAULT_AUDIO_SINK@ 2>/dev/null || true)"
        vol="$(awk '{printf "%d", $2 * 100}' <<<"$info")"
        mute="no"; grep -q MUTED <<<"$info" && mute=yes
        sink="$(wpctl inspect @DEFAULT_AUDIO_SINK@ 2>/dev/null || true)"
        desc="$(sed -n 's/.*node.description = "\(.*\)"/\1/p' <<<"$sink" | head -1)"
        name="$(sed -n 's/.*node.name = "\(.*\)"/\1/p' <<<"$sink" | head -1)"
        src="$(wpctl inspect @DEFAULT_AUDIO_SOURCE@ 2>/dev/null || true)"
        mic="$(sed -n 's/.*node.description = "\(.*\)"/\1/p' <<<"$src" | head -1)"
        streams=0
        command -v pactl >/dev/null 2>&1 && streams="$(pactl list short sink-inputs 2>/dev/null | wc -l)"
        lines+=("$(d "Output")     $(bar "$vol" 22)  ${vol}%   $(d "Muted")  $(c "$TEXT" "$mute")")
        lines+=("$(d "Device")     $(c "$TEXT" "${desc:-$name}")")
        [[ -n $name ]] && lines+=("$(d "Node")       $(c "$MUTED" "$name")")
        lines+=("$(d "Microphone") $(c "$TEXT" "${mic:-n/a}")")
        lines+=("$(d "Streams")    $(c "$TEXT" "$streams") active")
    fi
    ;;
clock)
    week="$(date +%V)"
    tz="$(timedatectl show -p Timezone --value 2>/dev/null || cat /etc/timezone 2>/dev/null || echo n/a)"
    kernel="$(uname -r)"
    lines+=("$(b "$ACCENT" "$(date '+%H:%M:%S')")   $(c "$TEXT" "$(date '+%A, %d %B %Y')")")
    lines+=("")
    lines+=("$(d "Week")       $(c "$TEXT" "$week")")
    lines+=("$(d "Timezone")   $(c "$TEXT" "$tz")")
    lines+=("$(d "Uptime")     $(c "$TEXT" "$(uptime_human)")")
    lines+=("$(d "Kernel")     $(c "$TEXT" "$kernel")")
    lines+=("")
    lines+=("$(d "Press SUPER + S for the full year calendar")")
    ;;
*)
    read -r _ total used _ _ _ avail < <(free -b | awk 'NR==2')
    pct=$(( used * 100 / total ))
    lines+=("$(d "RAM")        $(bar "$pct" 22)  ${pct}%   $(c "$TEXT" "$(human "$used") / $(human "$total")")")
    lines+=("$(d "Uptime")     $(c "$TEXT" "$(uptime_human)")")
    lines+=("$(d "Kernel")     $(c "$TEXT" "$(uname -r)")")
    ;;
esac

lines+=("")
lines+=("$(sep)")
lines+=("$(d "Click anywhere or press Esc to close")")

if [[ -n ${SYSINFO_TEST:-} ]]; then
    printf '%s\n' "${lines[@]}"
    exit 0
fi

height=$(( ${#lines[@]} * 24 + 50 ))
(( height < 260 )) && height=260
(( height > 820 )) && height=820

printf '%s\n' "${lines[@]}" |
    wofi --conf "$HOME/.config/wofi/info.conf" \
         --style "$HOME/.config/wofi/info.css" \
         --dmenu --prompt 'Details' \
         -D height="$height" &
pid=$!
echo "$pid" >"$state"
wait "$pid" 2>/dev/null || true
rm -f "$state"
