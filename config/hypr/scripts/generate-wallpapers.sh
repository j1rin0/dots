#!/usr/bin/env bash
# Generate the Tokyo Night wallpaper set used by SUPER + W.
set -euo pipefail

DIR="${1:-$HOME/.config/hypr/wallpapers}"
W=1920
H=1080
mkdir -p "$DIR"

glow_args=()
glow() { # append one blurred-orb composite to glow_args
    glow_args+=(
        \( -size "${W}x${H}" xc:none -fill "$1"
        -draw "circle $2,$3 $(( $2 + $4 )),$3"
        -blur "0x$5" \)
        -compose screen -composite
    )
}

run() { # run <out> <base-gradient> <"color x y radius blur"...>
    local out="$1"; local base="$2"; shift 2
    glow_args=()
    local g
    for g in "$@"; do glow $g; done
    magick -size "${W}x${H}" "$base" "${glow_args[@]}" \
        -strip -define png:compression-level=9 "$DIR/$out"
    echo "  ✓ $out"
}

echo "Generating wallpapers in $DIR"

# 01 — the original Tokyo Night glow
run 01-tokyo-night.png "radial-gradient:#1f2335-#0b0b12" \
    "#7aa2f7 1450 180 380 140" \
    "#bb9af7 300 950 350 150" \
    "#7dcfff 980 1000 180 160"

# 02 — aurora ribbons
run 02-aurora.png "radial-gradient:#101a2b-#05060d" \
    "#7dcfff 350 250 420 150" \
    "#bb9af7 1550 780 500 170" \
    "#9ece6a 980 1020 300 160" \
    "#7aa2f7 1250 220 300 150"

# 03 — sunset
run 03-sunset.png "radial-gradient:#2a1430-#0b0710" \
    "#f7768e 1500 260 430 150" \
    "#e0af68 350 900 390 160" \
    "#bb9af7 980 560 320 170"

# 04 — deep ocean
run 04-ocean.png "radial-gradient:#0a1a2f-#04070f" \
    "#7dcfff 1450 700 430 150" \
    "#7aa2f7 380 420 450 160" \
    "#2ac3de 980 1040 320 160"

# 05 — ember
run 05-ember.png "radial-gradient:#241012-#080505" \
    "#f7768e 1450 300 400 150" \
    "#e0af68 520 900 380 160" \
    "#ff9e64 1000 620 280 170"

# 06 — sakura
run 06-sakura.png "radial-gradient:#241626-#0a070d" \
    "#f7768e 350 350 400 150" \
    "#bb9af7 1500 760 460 160" \
    "#ffc0cb 1000 980 300 170"

# 07 — neon beams
magick -size "${W}x${H}" "radial-gradient:#0d0d1c-#05050a" \
    \( -size "${W}x${H}" xc:none -fill "#7aa2f7" \
        -draw "polygon 0,940 1920,300 1920,390 0,1030" -blur 0x28 \) \
        -compose screen -composite \
    \( -size "${W}x${H}" xc:none -fill "#bb9af7" \
        -draw "polygon 0,180 1920,760 1920,800 0,220" -blur 0x30 \) \
        -compose screen -composite \
    \( -size "${W}x${H}" xc:none -fill "#7dcfff" \
        -draw "circle 960,540 960,840" -blur 0x150 \) \
        -compose screen -composite \
    -strip -define png:compression-level=9 "$DIR/07-neon.png"
echo "  ✓ 07-neon.png"

# 08 — moon and stars
magick -size "${W}x${H}" "radial-gradient:#141a2a-#05060a" \
    \( -size "${W}x${H}" xc:black -seed 11 +noise Random -threshold 99.75% \
        -blur 0x0.4 -fill "#c0caf5" -opaque white \) \
        -compose screen -composite \
    \( -size "${W}x${H}" xc:none -fill "#7aa2f7" \
        -draw "circle 1420,300 1420,520" -blur 0x120 \) \
        -compose screen -composite \
    \( -size "${W}x${H}" xc:none -fill "#c0caf5" \
        -draw "circle 1420,300 1420,405" -fill "#1b2238" \
        -draw "circle 1455,270 1455,375" \) \
        -compose over -composite \
    -strip -define png:compression-level=9 "$DIR/08-moon.png"
echo "  ✓ 08-moon.png"

echo "Done. $(find "$DIR" -maxdepth 1 -type f -name '*.png' | wc -l) wallpapers available."
