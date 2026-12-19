#!/usr/bin/env python3
"""Neon Dusk desktop widgets — clock, calendar and system monitor cards.

These live on the desktop itself (a click-through layer-shell BOTTOM surface on
the right side of the main screen), completely separate from the Waybar strip.
Toggle them from SUPER + H → Modules → "Add to the desktop"; the chosen ids are
stored in ~/.config/hypr/state/desktop (one of clock / calendar / system per
line).  With no ids the script exits immediately.

Performance: every card's chrome/shadow and every static calendar/label is
cached in image surfaces and Pango layouts.  Redraws only happen when the
second, system sample or date changes, so idle cost is ~1 wake-up per second.
"""
import argparse
import calendar
import datetime
import math
import shutil
import subprocess
import sys
import time

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, GLib, Gtk, Pango, PangoCairo  # noqa: E402

try:
    gi.require_version("GtkLayerShell", "0.1")
    from gi.repository import GtkLayerShell  # noqa: E402
except (ValueError, ImportError):
    GtkLayerShell = None

# Neon Dusk palette
BASE = (0.090, 0.067, 0.122)          # #17111f
BASE_TOP = (0.133, 0.098, 0.180)      # #22192e
PINK = (1.000, 0.361, 0.620)          # #ff5c9e
ORCHID = (0.780, 0.490, 1.000)        # #c77dff
PEACH = (1.000, 0.651, 0.341)         # #ffa657
MINT = (0.431, 0.906, 0.847)          # #6ee7d8
LIME = (0.494, 0.906, 0.529)          # #7ee787
ROSE = (1.000, 0.420, 0.506)          # #ff6b81
TEXT = (0.969, 0.929, 1.000)          # #f7edff
MUTED = (0.557, 0.478, 0.651)         # #8e7aa6
DIM = (0.353, 0.282, 0.435)           # #5a486f

UI_FONT = "Chakra Petch"
ICON_FONT = "JetBrainsMono Nerd Font"
MONO_FONT = "JetBrainsMono Nerd Font"


def detect_font(family):
    try:
        result = subprocess.run(
            ["fc-match", "-f", "%{family}", family],
            capture_output=True, text=True, timeout=2,
        )
        return family.lower() in result.stdout.lower()
    except (OSError, subprocess.SubprocessError):
        return False


FONT = UI_FONT if detect_font(UI_FONT) else ICON_FONT

CARD_W = 300
SIDE = 16            # window side padding
CARD_PAD = 12        # room for the cached shadow around a card
CARD_RADIUS = 18
GAP = 14
CLOCK_H = 136
CAL_H = 262
SYS_H = 184
CARD_HEIGHTS = {"clock": CLOCK_H, "calendar": CAL_H, "system": SYS_H}
ORDER = ("clock", "calendar", "system")


def rgba(color, alpha=1.0):
    return (color[0], color[1], color[2], alpha)


def hexcolor(color):
    return "#{:02x}{:02x}{:02x}".format(
        int(color[0] * 255), int(color[1] * 255), int(color[2] * 255)
    )


def lerp(a, b, t):
    return a + (b - a) * t


def clamp01(t):
    return max(0.0, min(1.0, t))


def ease_out_cubic(t):
    t = clamp01(t)
    return 1 - (1 - t) ** 3


def rounded_path(cr, x, y, width, height, radius):
    radius = min(radius, width / 2, height / 2)
    cr.new_sub_path()
    cr.arc(x + width - radius, y + radius, radius, -math.pi / 2, 0)
    cr.arc(x + width - radius, y + height - radius, radius, 0, math.pi / 2)
    cr.arc(x + radius, y + height - radius, radius, math.pi / 2, math.pi)
    cr.arc(x + radius, y + radius, radius, math.pi, 3 * math.pi / 2)
    cr.close_path()


def escape(text):
    return (
        str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    )


def uptime_short():
    try:
        with open("/proc/uptime", encoding="utf-8") as handle:
            seconds = int(float(handle.read().split()[0]))
    except (OSError, ValueError):
        return ""
    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes = rem // 60
    if days:
        return f"up {days}d {hours}h"
    if hours:
        return f"up {hours}h {minutes:02d}m"
    return f"up {minutes}m"


class SystemSampler:
    def __init__(self):
        self.prev_idle = 0
        self.prev_total = 0
        self.cpu = 0
        self.ram = 0
        self.disk = 0
        self.sample(sleep_first=True)

    @staticmethod
    def _cpu_times():
        try:
            with open("/proc/stat", encoding="utf-8") as handle:
                parts = [float(v) for v in handle.readline().split()[1:8]]
            idle = parts[3] + (parts[4] if len(parts) > 4 else 0)
            total = sum(parts)
            return idle, total
        except (OSError, ValueError):
            return 0.0, 0.0

    def sample(self, sleep_first=False):
        idle, total = self._cpu_times()
        if sleep_first:
            time.sleep(0.06)
            idle, total = self._cpu_times()
        elif total > self.prev_total:
            d_idle = max(0.0, idle - self.prev_idle)
            d_total = max(1e-6, total - self.prev_total)
            self.cpu = int(max(0.0, min(100.0, (1.0 - d_idle / d_total) * 100.0)))
        self.prev_idle, self.prev_total = idle, total
        try:
            info = {}
            with open("/proc/meminfo", encoding="utf-8") as handle:
                for line in handle:
                    key, _, rest = line.partition(":")
                    if key in ("MemTotal", "MemAvailable"):
                        info[key] = int(rest.strip().split()[0])
            if info.get("MemTotal"):
                self.ram = int(
                    (info["MemTotal"] - info.get("MemAvailable", 0))
                    * 100 / info["MemTotal"]
                )
        except (OSError, ValueError):
            pass
        try:
            usage = shutil.disk_usage("/")
            self.disk = int(usage.used * 100 / max(1, usage.total))
        except OSError:
            pass


class DesktopWidgets(Gtk.Window):
    def __init__(self, widgets):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.widgets = [w for w in ORDER if w in widgets]
        self.start = GLib.get_monotonic_time() / 1_000_000
        self.card_surfaces = {}
        self.layout_cache = {}
        self.title_cache = {}
        self.cal_cache = None
        self.cal_key = None
        self.sampler = SystemSampler()
        self.last_second = -1
        self.last_sys = 0.0
        self.last_day = None
        self.waiting = 0.12

        self.card_heights = [CARD_HEIGHTS[w] for w in self.widgets]
        total_h = SIDE * 2 + sum(self.card_heights) + GAP * (len(self.widgets) - 1)
        self.win_w = CARD_W + SIDE * 2
        self.win_h = max(1, int(total_h))
        self.set_default_size(self.win_w, self.win_h)
        self.set_size_request(self.win_w, self.win_h)

        self.set_decorated(False)
        self.set_app_paintable(True)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_accept_focus(False)
        self.set_resizable(False)
        self.set_title("neondesktop")

        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual is not None:
            self.set_visual(visual)
        provider = Gtk.CssProvider()
        provider.load_from_data(b"window { background-color: transparent; }")
        self.get_style_context().add_provider(
            provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        if GtkLayerShell is not None:
            GtkLayerShell.init_for_window(self)
            GtkLayerShell.set_namespace(self, "neondesktop")
            GtkLayerShell.set_layer(self, GtkLayerShell.Layer.BOTTOM)
            for edge in (GtkLayerShell.Edge.TOP, GtkLayerShell.Edge.RIGHT):
                GtkLayerShell.set_anchor(self, edge, True)
            for edge in (GtkLayerShell.Edge.LEFT, GtkLayerShell.Edge.BOTTOM):
                GtkLayerShell.set_anchor(self, edge, False)
            GtkLayerShell.set_margin(self, GtkLayerShell.Edge.TOP, 68)
            GtkLayerShell.set_margin(self, GtkLayerShell.Edge.RIGHT, 26)
            GtkLayerShell.set_exclusive_zone(self, -1)
            GtkLayerShell.set_keyboard_mode(
                self, GtkLayerShell.KeyboardMode.NONE
            )
            display = Gdk.Display.get_default()
            monitor = display.get_primary_monitor() if display else None
            if monitor is not None:
                GtkLayerShell.set_monitor(self, monitor)

        self.connect("realize", self.on_realize)
        self.connect("draw", self.on_draw)
        self.connect("destroy", lambda *_: Gtk.main_quit())

        self.show_all()
        self.present()
        GLib.timeout_add(120, self.tick)

    def on_realize(self, _widget):
        gdkwin = self.get_window()
        if gdkwin is None:
            return
        try:
            gdkwin.set_pass_through(True)
        except (AttributeError, TypeError):
            pass
        try:
            gdkwin.input_shape_combine_region(cairo.Region(), 0, 0)
        except (AttributeError, TypeError):
            pass

    # ------------------------------------------------------------- layout ---
    def layout(self, markup, size=12.0, weight="semibold", color=None,
               family=None, width=None, ellipsize=False):
        family = family or FONT
        if color is not None:
            markup = f'<span foreground="{color}" weight="{weight}">{markup}</span>'
        key = (family, size, markup, width, bool(ellipsize))
        cached = self.layout_cache.get(key)
        if cached is not None:
            return cached
        layout = self.create_pango_layout("")
        desc = Pango.FontDescription()
        desc.set_family(family)
        desc.set_weight(
            {
                "bold": Pango.Weight.BOLD,
                "semibold": Pango.Weight.SEMIBOLD,
                "medium": Pango.Weight.MEDIUM,
                "normal": Pango.Weight.NORMAL,
            }.get(weight, Pango.Weight.SEMIBOLD)
        )
        desc.set_size(int(size * 0.75 * Pango.SCALE))
        layout.set_font_description(desc)
        try:
            layout.set_markup(markup)
        except GLib.Error:
            layout.set_text(markup, -1)
        if width:
            layout.set_width(int(width * Pango.SCALE))
        if ellipsize:
            layout.set_ellipsize(Pango.EllipsizeMode.END)
        if len(self.layout_cache) > 600:
            self.layout_cache.clear()
        self.layout_cache[key] = layout
        return layout

    # -------------------------------------------------------------- chrome ---
    def build_card_surface(self, height):
        pad = CARD_PAD
        surface = cairo.ImageSurface(
            cairo.FORMAT_ARGB32, CARD_W + pad * 2, height + pad * 2
        )
        cr = cairo.Context(surface)
        cr.translate(pad, pad)

        # soft shadow
        for step in range(9, 0, -1):
            rounded_path(
                cr, -step * 0.36, step * 0.62,
                CARD_W + step * 0.72, height + step * 0.86,
                CARD_RADIUS + step * 0.3,
            )
            cr.set_source_rgba(0, 0, 0, 0.030)
            cr.fill()

        # glass body (a little translucent so the wallpaper breathes through)
        body = cairo.LinearGradient(0, 0, 0, height)
        body.add_color_stop_rgba(0, *rgba(BASE_TOP, 0.92))
        body.add_color_stop_rgba(1, *rgba(BASE, 0.88))
        rounded_path(cr, 0, 0, CARD_W, height, CARD_RADIUS)
        cr.set_source(body)
        cr.fill()

        bloom = cairo.RadialGradient(
            CARD_W * 0.15, 0, 4, CARD_W * 0.15, 0, CARD_W * 0.7
        )
        bloom.add_color_stop_rgba(0, *rgba(PINK, 0.065))
        bloom.add_color_stop_rgba(0.45, *rgba(ORCHID, 0.022))
        bloom.add_color_stop_rgba(1, *rgba(BASE_TOP, 0))
        rounded_path(cr, 0, 0, CARD_W, height, CARD_RADIUS)
        cr.set_source(bloom)
        cr.fill()

        border = cairo.LinearGradient(0, 0, CARD_W, height)
        border.add_color_stop_rgba(0, *rgba(PINK, 0.44))
        border.add_color_stop_rgba(0.52, *rgba(ORCHID, 0.22))
        border.add_color_stop_rgba(1, *rgba(PEACH, 0.28))
        for lw, alpha in ((3.5, 0.030), (1.8, 0.055), (1.0, 1.0)):
            rounded_path(cr, 0.5, 0.5, CARD_W - 1, height - 1, CARD_RADIUS)
            cr.set_line_width(lw)
            if alpha < 1.0:
                cr.set_source_rgba(1, 1, 1, alpha)
            else:
                cr.set_source(border)
            cr.stroke()

        cr.save()
        rounded_path(cr, 1.5, 1.5, CARD_W - 3, height - 3, CARD_RADIUS - 1)
        cr.clip()
        shine = cairo.LinearGradient(0, 0, CARD_W * 0.68, 0)
        shine.add_color_stop_rgba(0, *rgba(TEXT, 0.075))
        shine.add_color_stop_rgba(1, *rgba(TEXT, 0))
        cr.set_source(shine)
        cr.rectangle(0, 0, CARD_W, 1.8)
        cr.fill()
        cr.restore()
        return surface

    def card_surface(self, kind, height):
        key = (kind, height)
        surface = self.card_surfaces.get(key)
        if surface is None:
            surface = self.build_card_surface(height)
            self.card_surfaces[key] = surface
        return surface

    def section_header(self, cr, y, label, right="", accent=MINT):
        cr.set_source_rgba(*rgba(accent, 0.95))
        cr.arc(20 + 2.5, y + 7.0, 2.5, 0, math.tau)
        cr.fill()
        lab = self.layout(escape(label), 9.6, "bold", hexcolor(TEXT),
                          family=MONO_FONT)
        cr.move_to(32, y)
        PangoCairo.show_layout(cr, lab)
        if right:
            rl = self.layout(escape(right), 9.6, "bold", hexcolor(MUTED),
                             family=MONO_FONT)
            rw, _rh = rl.get_pixel_size()
            cr.move_to(CARD_W - 20 - rw, y)
            PangoCairo.show_layout(cr, rl)

    # -------------------------------------------------------------- render ---
    def on_draw(self, _widget, cr):
        width, height = self.get_size()
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        now = time.time()
        elapsed = now - self.start
        intro = ease_out_cubic(clamp01(elapsed / 0.45))
        y = SIDE
        for index, kind in enumerate(self.widgets):
            ch = CARD_HEIGHTS[kind]
            local = clamp01((elapsed - index * 0.06) / 0.32)
            ease = ease_out_cubic(local)
            if ease <= 0.0:
                y += ch + GAP
                continue
            alpha = ease
            slide = (1.0 - ease) * 14.0
            cr.save()
            cr.translate(0, slide)
            cr.set_source_surface(
                self.card_surface(kind, ch), SIDE - CARD_PAD, y - CARD_PAD
            )
            cr.paint_with_alpha(alpha)
            if alpha < 0.999:
                cr.push_group()
                self.draw_card_content(cr, kind, y, ch, now)
                cr.pop_group_to_source()
                cr.paint_with_alpha(alpha)
            else:
                self.draw_card_content(cr, kind, y, ch, now)
            cr.restore()
            y += ch + GAP
        return False

    def draw_card_content(self, cr, kind, y, height, now):
        # The card chrome is blitted separately; this only paints the text and
        # bars inside the card (so the cached shadow/chrome is reused).
        cr.save()
        cr.translate(SIDE, y)
        cr.rectangle(0, 0, CARD_W, height)
        cr.clip()
        if kind == "clock":
            self.draw_clock(cr, now)
        elif kind == "calendar":
            self.draw_calendar(cr, now)
        else:
            self.draw_system(cr, now)
        cr.restore()

    # --------------------------------------------------------------- clock ---
    def gradient_title(self, text, size=46.0):
        key = (text, size)
        cached = self.title_cache.get(key)
        if cached is not None:
            return cached
        layout = self.layout(escape(text), size, "bold", "#ffffff")
        lw, lh = layout.get_pixel_size()
        surface = cairo.ImageSurface(
            cairo.FORMAT_ARGB32, max(1, lw + 12), max(1, lh + 12)
        )
        cr = cairo.Context(surface)
        cr.translate(4, 4)
        cr.push_group()
        cr.set_source_rgb(1, 1, 1)
        cr.move_to(0, 0)
        PangoCairo.show_layout(cr, layout)
        pattern = cr.pop_group()
        grad = cairo.LinearGradient(0, 0, lw, lh * 0.35)
        grad.add_color_stop_rgb(0, *PINK)
        grad.add_color_stop_rgb(0.55, *ORCHID)
        grad.add_color_stop_rgb(1, *PEACH)
        cr.set_source(grad)
        cr.mask(pattern)
        if len(self.title_cache) > 24:
            self.title_cache.clear()
        self.title_cache[key] = surface
        return surface

    def draw_clock(self, cr, now_dt):
        now = time.time()
        dt = datetime.datetime.now()
        tzname = dt.astimezone().tzname() or ""
        self.section_header(cr, 16, "LOCAL TIME", tzname, MINT)

        time_text = dt.strftime("%H:%M")
        title = self.gradient_title(time_text, 46.0)
        tw, th = title.get_width() - 12, title.get_height() - 12
        cr.set_source_surface(title, 17 - 4, 33 - 4)
        cr.paint()

        sec_text = f"{dt.second:02d}"
        sec = self.layout(escape(sec_text), 16.0, "bold", hexcolor(PEACH))
        sw, sh = sec.get_pixel_size()
        sec_x = 20 + tw + 9
        sec_y = 33 + th - sh - 15
        cr.set_source_rgba(*rgba(PEACH, 0.95))
        cr.move_to(sec_x, sec_y)
        PangoCairo.show_layout(cr, sec)
        # tiny underline accent under the seconds
        cr.set_source_rgba(*rgba(PINK, 0.45))
        cr.rectangle(sec_x, sec_y + sh + 3, sw, 2)
        cr.fill()

        date_text = dt.strftime("%A, %d %B")
        date = self.layout(escape(date_text), 12.2, "semibold", "#dcccf0")
        cr.move_to(20, 99)
        PangoCairo.show_layout(cr, date)

    # ------------------------------------------------------------ calendar ---
    def render_calendar(self, dt):
        year, month, today = dt.year, dt.month, dt.day
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, CARD_W, CAL_H)
        cr = cairo.Context(surface)
        left_pad = 20.0
        content_w = CARD_W - left_pad * 2
        col_w = content_w / 7.0
        grid_x = left_pad

        title_text = dt.strftime("%B %Y")
        title = self.layout(escape(title_text), 14.0, "bold", hexcolor(TEXT))
        cr.move_to(left_pad, 17)
        PangoCairo.show_layout(cr, title)
        week = dt.isocalendar()[1]
        wk = self.layout(f"W{week:02d}", 9.6, "bold", hexcolor(MUTED),
                         family=MONO_FONT)
        ww, _wh = wk.get_pixel_size()
        cr.move_to(CARD_W - left_pad - ww, 22)
        PangoCairo.show_layout(cr, wk)

        # divider
        cr.set_source_rgba(*rgba(TEXT, 0.06))
        cr.rectangle(left_pad, 43, content_w, 1)
        cr.fill()
        grad = cairo.LinearGradient(left_pad, 0, left_pad + 120, 0)
        grad.add_color_stop_rgba(0, *rgba(PINK, 0.5))
        grad.add_color_stop_rgba(1, *rgba(ORCHID, 0.0))
        cr.set_source(grad)
        cr.rectangle(left_pad, 43, 120, 1)
        cr.fill()

        # weekday header (Monday first)
        headers = ("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")
        for col, name in enumerate(headers):
            color = hexcolor(ROSE if col >= 5 else MUTED)
            hl = self.layout(name, 8.6, "bold", color, family=MONO_FONT)
            hw, _hh = hl.get_pixel_size()
            cx = grid_x + col_w * (col + 0.5)
            cr.move_to(cx - hw / 2, 55)
            PangoCairo.show_layout(cr, hl)

        # day grid: Monday-first, always six rows for a stable card height
        weeks = calendar.Calendar(firstweekday=0).monthdayscalendar(year, month)
        rows = (weeks + [[0] * 7] * 6)[:6]
        row_h = 27.0
        top = 72.0
        for row, days in enumerate(rows):
            for col, day in enumerate(days):
                if not day:
                    continue
                cx = grid_x + col_w * (col + 0.5)
                cy = top + row * row_h + row_h / 2
                is_today = day == today
                is_weekend = col >= 5
                if is_today:
                    r = 12.0
                    g = cairo.LinearGradient(cx - r, cy - r, cx + r, cy + r)
                    g.add_color_stop_rgb(0, *PINK)
                    g.add_color_stop_rgb(1, *ORCHID)
                    cr.arc(cx, cy, r, 0, math.tau)
                    cr.set_source(g)
                    cr.fill()
                    cr.arc(cx, cy, r, 0, math.tau)
                    cr.set_line_width(1.2)
                    cr.set_source_rgba(*rgba(TEXT, 0.55))
                    cr.stroke()
                    color = "#17111f"
                    weight = "bold"
                elif is_weekend:
                    color = "#a18bbd"
                    weight = "semibold"
                else:
                    color = "#eee3fb"
                    weight = "semibold"
                dl = self.layout(str(day), 11.6, weight, color)
                dw, dh = dl.get_pixel_size()
                cr.move_to(cx - dw / 2, cy - dh / 2 - 0.3)
                PangoCairo.show_layout(cr, dl)
        return surface

    def draw_calendar(self, cr, now_dt):
        dt = datetime.datetime.now()
        key = (dt.year, dt.month, dt.day)
        if self.cal_key != key or self.cal_cache is None:
            self.cal_cache = self.render_calendar(dt)
            self.cal_key = key
        cr.set_source_surface(self.cal_cache, 0, 0)
        cr.paint()

    # -------------------------------------------------------------- system ---
    def draw_system(self, cr, now):
        self.section_header(cr, 16, "SYSTEM", uptime_short(), MINT)
        metrics = (
            ("CPU", self.sampler.cpu, PINK, ORCHID),
            ("MEMORY", self.sampler.ram, ORCHID, PINK),
            ("DISK", self.sampler.disk, PEACH, PINK),
        )
        x = 20.0
        bar_w = CARD_W - x * 2
        for index, (label, value, c0, c1) in enumerate(metrics):
            label_y = 48 + index * 42
            lab = self.layout(label, 9.6, "bold", hexcolor(MUTED),
                              family=MONO_FONT)
            cr.move_to(x, label_y)
            PangoCairo.show_layout(cr, lab)
            val = self.layout(f"{value}%", 12.6, "bold", hexcolor(TEXT))
            vw, _vh = val.get_pixel_size()
            cr.move_to(x + bar_w - vw, label_y - 3)
            PangoCairo.show_layout(cr, val)

            bx, by, bh = x, label_y + 22, 6.0
            rounded_path(cr, bx, by, bar_w, bh, 3)
            cr.set_source_rgba(*rgba(TEXT, 0.075))
            cr.fill()
            fill = max(0.0, min(1.0, value / 100.0))
            if fill > 0:
                fw = max(6.0, bar_w * fill)
                grad = cairo.LinearGradient(bx, 0, bx + fw, 0)
                grad.add_color_stop_rgba(0, *rgba(c0, 0.95))
                grad.add_color_stop_rgba(1, *rgba(c1, 0.78))
                rounded_path(cr, bx, by, fw, bh, 3)
                cr.set_source(grad)
                cr.fill()
                # little highlight at the tip
                cr.arc(bx + fw - 3, by + bh / 2, 1.5, 0, math.tau)
                cr.set_source_rgba(1, 1, 1, 0.45)
                cr.fill()

    # ---------------------------------------------------------------- tick ---
    def tick(self):
        now = time.time()
        dt = datetime.datetime.now()
        redraw = False
        if dt.second != self.last_second:
            self.last_second = dt.second
            redraw = True
        if now - self.last_sys >= 2.0:
            self.sampler.sample()
            self.last_sys = now
            if "system" in self.widgets:
                redraw = True
        today = (dt.year, dt.month, dt.day)
        if today != self.last_day:
            self.last_day = today
            self.layout_cache.clear()
            self.title_cache.clear()
            if "calendar" in self.widgets:
                redraw = True
        if redraw:
            self.queue_draw()
        delay = max(40, int((1.0 - (now % 1.0)) * 1000) + 15)
        GLib.timeout_add(delay, self.tick)
        return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--widgets", default="",
                        help="space separated: clock calendar system")
    args = parser.parse_args()
    widgets = [w for w in args.widgets.split() if w in ORDER]
    if not widgets:
        return 0
    if GtkLayerShell is None:
        print("gtk-layer-shell is required", file=sys.stderr)
        return 1

    GLib.set_prgname("neondesktop")
    Gdk.set_program_class("neondesktop")
    DesktopWidgets(widgets)
    Gtk.main()
    return 0


if __name__ == "__main__":
    sys.exit(main())
