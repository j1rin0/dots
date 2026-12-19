#!/usr/bin/env python3
"""Render a vibrant, full year calendar as Pango markup for wofi."""
import calendar
import datetime
import re

now = datetime.date.today()
cal = calendar.Calendar(firstweekday=0)  # Monday first

from neonpalette import hex_of

PINK = hex_of("pink")
MAGENTA = hex_of("hot")
PURPLE = hex_of("orchid")
ORANGE = hex_of("peach")
YELLOW = hex_of("yellow")
GREEN = hex_of("lime")
MINT = hex_of("mint")
RED = hex_of("rose")
TEXT = hex_of("text")
SUB = hex_of("muted_hi")
MUTED = hex_of("muted")
DIM = hex_of("dim2")
BASE = hex_of("base")

MONTH_COLORS = [PINK, PURPLE, ORANGE, GREEN, MAGENTA, YELLOW]
WEEK_COLORS = [PINK, MAGENTA, ORANGE, YELLOW, MINT, PURPLE]
BLOCK = 30  # visible columns per month block


def visible_len(markup: str) -> int:
    return len(re.sub(r"<[^>]*>", "", markup))


def pad(markup: str, width: int = BLOCK) -> str:
    return markup + " " * max(0, width - visible_len(markup))


def month_block(year: int, month: int):
    title = f"{calendar.month_name[month]} {year}".center(BLOCK)
    lines = [
        f'<span foreground="{MONTH_COLORS[(month - 1) % len(MONTH_COLORS)]}" '
        f'weight="bold">{title}</span>'
    ]
    lines.append(pad(f'<span foreground="{MUTED}">Mo Tu We Th Fr Sa Su</span>'))

    for week in cal.monthdayscalendar(year, month):
        cells = []
        for day in week:
            if day == 0:
                cells.append("  ")
                continue
            weekday = calendar.weekday(year, month, day)
            if day == now.day and month == now.month and year == now.year:
                cells.append(
                    f'<span foreground="{BASE}" background="{PINK}" '
                    f'weight="bold">{day:2d}</span>'
                )
            elif weekday == 5:
                cells.append(f'<span foreground="{ORANGE}">{day:2d}</span>')
            elif weekday == 6:
                cells.append(f'<span foreground="{RED}">{day:2d}</span>')
            else:
                cells.append(f"{day:2d}")
        lines.append(pad(" ".join(cells)))

    while len(lines) < 8:
        lines.append(" " * BLOCK)
    return lines


def progress_bar(ratio: float, width: int = 24) -> str:
    filled = max(0, min(width, round(ratio * width)))
    colors = [PINK, MAGENTA, PURPLE, ORANGE, YELLOW]
    full = "".join(
        f'<span foreground="{colors[i % len(colors)]}">█</span>'
        for i in range(filled)
    )
    empty = f'<span foreground="{DIM}">{"░" * (width - filled)}</span>'
    return full + empty


def main():
    days_in_year = 366 if calendar.isleap(now.year) else 365
    doy = now.timetuple().tm_yday
    left = days_in_year - doy
    ratio = doy / days_in_year
    week = now.isocalendar().week

    out = [
        f'<span foreground="{PINK}" weight="bold" size="xx-large">{now.year}</span>'
        f'   <span foreground="{ORANGE}" weight="bold">WEEK {week}</span>'
        f'   <span foreground="{TEXT}" weight="bold">'
        f'{now.strftime("%A, %-d %B")}</span>',
        f'<span foreground="{MUTED}">Day {doy} of {days_in_year}'
        f'   ·   {left} days left   ·   {ratio * 100:.0f}% complete</span>',
        progress_bar(ratio) + f'  <span foreground="{YELLOW}" weight="bold">{ratio * 100:.0f}%</span>',
        "",
    ]

    blocks = [month_block(now.year, m) for m in range(1, 13)]
    for row in range(3):
        group = blocks[row * 4:(row + 1) * 4]
        for line_idx in range(8):
            out.append("   ".join(block[line_idx] for block in group))
        out.append("")

    out.append(
        f'<span foreground="{MUTED}">SUPER + S / Esc to close</span>'
        f'   <span foreground="{MINT}">Week {week} · {now.year}</span>'
    )
    print("\n".join(out))


if __name__ == "__main__":
    main()
