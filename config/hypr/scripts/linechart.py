#!/usr/bin/env python3
"""Stock-style line chart of CPU/RAM history for the wofi detail panels.

Reads the 2-minute ring buffer written by sysstatd.py and renders it with
Braille dots, so the chart is a real line (not bars) inside a text panel:
axis labels, trend arrow, average/peak/low and the last value.

    linechart.py --metric cpu --width 64 --height 7
"""
import argparse
import os
import sys

from neonpalette import hex_of

MUTED = hex_of("muted")
TEXT = hex_of("text")
UP = hex_of("lime")
DOWN = hex_of("rose")

# Braille dot bit for each (x, y) inside a 2x4 cell, y=0 is the top row.
DOTS = {
    (0, 0): 0x01, (0, 1): 0x02, (0, 2): 0x04, (0, 3): 0x08,
    (1, 0): 0x10, (1, 1): 0x20, (1, 2): 0x40, (1, 3): 0x80,
}


def history_path():
    base = os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
    return os.path.join(base, "hypr-sysstat")


def load(metric, width):
    try:
        with open(history_path(), encoding="ascii") as handle:
            lines = [line.split() for line in handle if line.strip()]
    except OSError:
        return []
    values = []
    for fields in lines:
        try:
            values.append(int(fields[0 if metric == "cpu" else 1]))
        except (IndexError, ValueError):
            continue
    return values[-max(4, width):]


def render(values, width, height):
    """Return (rows, lo, hi) where rows are (row_index, braille_string)."""
    data_lo = min(values)
    data_hi = max(values)
    if data_hi - data_lo < 6:
        middle = (data_hi + data_lo) / 2
        data_lo = max(0, middle - 3)
        data_hi = min(100, middle + 3)
    pad = (data_hi - data_lo) * 0.10
    lo = max(0.0, data_lo - pad)
    hi = min(100.0, data_hi + pad)
    if hi <= lo:
        hi = lo + 1

    pixels_x = width * 2
    pixels_y = height * 4

    # Interpolate the samples across the pixel width, then connect adjacent
    # columns vertically so steep moves stay unbroken.
    points = []
    last = len(values) - 1
    for px in range(pixels_x):
        position = px / (pixels_x - 1) * last if pixels_x > 1 else 0
        index = int(position)
        fraction = position - index
        nxt = min(index + 1, last)
        value = values[index] * (1 - fraction) + values[nxt] * fraction
        y = round((hi - value) / (hi - lo) * (pixels_y - 1))
        points.append(max(0, min(pixels_y - 1, y)))

    grid = [[0] * width for _ in range(height)]
    previous = None
    for px, y in enumerate(points):
        span = range(previous, y + 1) if previous is not None and previous <= y else (
            range(y, previous + 1) if previous is not None else range(y, y + 1)
        )
        for yy in span:
            grid[yy // 4][px // 2] |= DOTS[(px % 2, yy % 4)]
        previous = y

    rows = []
    for row in range(height):
        text = "".join(chr(0x2800 + cell) if cell else " " for cell in grid[row])
        rows.append((row, text))
    return rows, lo, hi


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--metric", choices=("cpu", "ram"), default="cpu")
    parser.add_argument("--width", type=int, default=64)
    parser.add_argument("--height", type=int, default=7)
    args = parser.parse_args()

    values = load(args.metric, args.width)
    if len(values) < 2:
        print(f'<span foreground="{MUTED}">collecting the last two minutes…</span>')
        return 0

    rows, lo, hi = render(values, args.width, args.height)

    first, current = values[0], values[-1]
    delta = current - first
    if delta > 1:
        trend_color, arrow = UP, "▲"
    elif delta < -1:
        trend_color, arrow = DOWN, "▼"
    else:
        trend_color, arrow = MUTED, "◆"

    average = round(sum(values) / len(values))
    peak = max(values)
    low = min(values)

    header = (
        f'<span foreground="{trend_color}" weight="bold">{arrow} {delta:+d}%</span>'
        f'   <span foreground="{MUTED}">now</span> {current}%'
        f'   <span foreground="{MUTED}">avg</span> {average}%'
        f'   <span foreground="{MUTED}">peak</span> {peak}%'
        f'   <span foreground="{MUTED}">low</span> {low}%'
    )
    print(header)

    line_color = trend_color if trend_color != MUTED else TEXT
    middle_row = args.height // 2
    top_label = f"{round(hi):>3}%"
    mid_label = f"{round((hi + lo) / 2):>3}%"
    low_label = f"{round(lo):>3}%"

    for row, braille in rows:
        if row == 0:
            label = top_label
        elif row == middle_row:
            label = mid_label
        elif row == args.height - 1:
            label = low_label
        else:
            label = "    "
        axis = "┤" if label.strip() else "│"
        print(
            f'<span foreground="{MUTED}">{label} {axis}</span>'
            f'<span foreground="{line_color}">{braille}</span>'
        )

    print(f'<span foreground="{MUTED}">    └{"─" * args.width}</span>')
    print(f'<span foreground="{MUTED}">     2 min ago{" " * max(1, args.width - 20)}now</span>')
    return 0


if __name__ == "__main__":
    sys.exit(main())
