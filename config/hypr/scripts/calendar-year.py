#!/usr/bin/env python3
"""Render a Tokyo Night year calendar as Pango markup for wofi."""
import calendar
import datetime

now = datetime.date.today()
cal = calendar.Calendar(firstweekday=0)  # Monday first

accent = "#7aa2f7"
cyan = "#7dcfff"
purple = "#bb9af7"
dim = "#565f89"
faint = "#414868"


def month_block(year: int, month: int):
    title = f"{calendar.month_name[month]} {year}".center(20)
    lines = [f'<span foreground="{purple}" weight="bold">{title}</span>']
    lines.append(f'<span foreground="{dim}">Mo Tu We Th Fr Sa Su</span>')
    for week in cal.monthdayscalendar(year, month):
        cells = []
        for day in week:
            if day == 0:
                cells.append("  ")
            elif day == now.day and month == now.month and year == now.year:
                cells.append(
                    f'<span foreground="#1a1b26" background="{accent}" weight="bold">{day:2d}</span>'
                )
            else:
                cells.append(f"{day:2d}")
        lines.append(" ".join(cells))
    while len(lines) < 8:
        lines.append("")
    return lines


blocks = [month_block(now.year, m) for m in range(1, 13)]
out = [
    f'<span foreground="{cyan}" weight="bold" size="x-large">{now.year}</span>'
    f'  <span foreground="{dim}">{now.strftime("%A · %-d %B")}</span>',
    "",
]
for row in range(3):
    group = blocks[row * 4:(row + 1) * 4]
    for line_idx in range(8):
        out.append("   ".join(block[line_idx] for block in group))
    out.append("")
out.append(f'<span foreground="{faint}">SUPER + S to close  ·  Esc to dismiss</span>')
print("\n".join(out))
