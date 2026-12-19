#!/usr/bin/env python3
"""Render the CPU/RAM history as a colored block sparkline.

Reads $XDG_RUNTIME_DIR/hypr-sysstat (written by sysstatd.py) and prints either
Pango markup for wofi/waybar or plain text with --plain.

Examples:
    sparkline.py --metric cpu --width 40 --summary
    sparkline.py --metric ram --width 16
"""
import argparse
import os
import sys

BLOCKS = " ▁▂▃▄▅▆▇█"

from neonpalette import hex_of

MUTED = hex_of("muted")
MINT = hex_of("mint")
YELLOW = hex_of("yellow")
RED = hex_of("rose")


def history_path():
    base = os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
    return os.path.join(base, "hypr-sysstat")


def load(metric, width):
    path = history_path()
    try:
        with open(path, encoding="ascii") as handle:
            lines = [line.split() for line in handle if line.strip()]
    except OSError:
        return []
    values = []
    for fields in lines:
        try:
            values.append(int(fields[0 if metric == "cpu" else 1]))
        except (IndexError, ValueError):
            continue
    return values[-width:]


def color(value):
    if value >= 85:
        return RED
    if value >= 60:
        return YELLOW
    return MINT


def blocks(values, markup=True):
    out = []
    for value in values:
        if value <= 0:
            index = 0
        else:
            index = max(1, min(len(BLOCKS) - 1, round(value * (len(BLOCKS) - 1) / 100)))
        glyph = BLOCKS[index]
        if markup:
            out.append(f'<span foreground="{color(value)}">{glyph}</span>')
        else:
            out.append(glyph)
    return "".join(out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--metric", choices=("cpu", "ram"), default="cpu")
    parser.add_argument("--width", type=int, default=40)
    parser.add_argument("--summary", action="store_true")
    parser.add_argument("--plain", action="store_true")
    args = parser.parse_args()

    values = load(args.metric, args.width)
    markup = not args.plain

    if not values:
        if markup:
            print(f'<span foreground="{MUTED}">collecting…</span>')
        else:
            print("collecting…")
        return 0

    line = blocks(values, markup)
    if args.summary:
        average = round(sum(values) / len(values))
        peak = max(values)
        if markup:
            line += (
                f'   <span foreground="{MUTED}">avg</span> {average}%'
                f'   <span foreground="{MUTED}">peak</span> {peak}%'
            )
        else:
            line += f"   avg {average}%   peak {peak}%"

    print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
