#!/usr/bin/env bash
# Generate the Tokyo Night wallpaper procedurally (needs ImageMagick)
set -euo pipefail
OUT="$HOME/.config/hypr/wallpaper.png"

magick -size 1920x1080 radial-gradient:'#1f2335'-'#0b0b12' \
    \( -size 1920x1080 xc:none \
        -fill '#7aa2f7' -draw 'circle 1450,180 1450,560' -blur 0x140 \) \
    -compose over -composite \
    \( -size 1920x1080 xc:none \
        -fill '#bb9af7' -draw 'circle 300,950 300,1300' -blur 0x150 \) \
    -compose over -composite \
    \( -size 1920x1080 xc:none \
        -fill '#7dcfff' -draw 'circle 980,1000 980,1180' -blur 0x160 \) \
    -compose screen -composite \
    -stroke '#c0caf5' -strokewidth 1 -fill none \
    -draw "line 0,540 1920,540" \
    -strip -define png:compression-level=9 \
    "$OUT"

echo "wallpaper written to $OUT"
