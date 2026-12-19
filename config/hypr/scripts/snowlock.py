#!/usr/bin/env python3
"""Fullscreen falling-snow layer drawn behind hyprlock.

hyprlock can't animate its own background, but it can run with a transparent
background over the live compositor (`misc:session_lock_xray`). This window
paints the current wallpaper, darkens it and draws drifting snow, then hyprlock
fades in on top with the clock and password field.

Started by `lock.sh`; exits by itself once hyprlock is gone, so a crash can never
leave a fullscreen window stuck on the desktop. `--standalone` disables that
watchdog for testing.
"""
import math
import os
import random
import re
import signal
import sys
import time

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("cairo", "1.0")

import cairo  # noqa: E402
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk  # noqa: E402

FPS = 20
FRAME_MS = int(1000 / FPS)
HOME = os.path.expanduser("~")
HYPRPAPER_CONF = os.path.join(HOME, ".config/hypr/hyprpaper.conf")
FALLBACK_WALL = os.path.join(HOME, ".config/hypr/wallpapers/01-neon-street.jpg")

from neonpalette import rgb3

BASE = rgb3("base")

# Neon Dusk snow: mostly tinted white, some accent pink and orchid.
FLAKE_COLORS = (
    (rgb3("text"), 68),
    (rgb3("pink_hi"), 20),
    (rgb3("orchid"), 12),
)


def wallpaper_path():
    try:
        with open(HYPRPAPER_CONF, encoding="utf-8") as handle:
            for line in handle:
                match = re.match(r"\s*path\s*=\s*(.+?)\s*$", line)
                if match:
                    path = os.path.expanduser(match.group(1))
                    if os.path.exists(path):
                        return path
    except OSError:
        pass
    return FALLBACK_WALL


def hyprlock_running():
    try:
        entries = os.scandir("/proc")
    except OSError:
        return True
    with entries:
        for entry in entries:
            if not entry.name.isdigit():
                continue
            try:
                with open(f"/proc/{entry.name}/comm", encoding="utf-8") as handle:
                    if handle.read().strip() == "hyprlock":
                        return True
            except OSError:
                continue
    return False


class Flake:
    __slots__ = ("x", "y", "r", "vy", "sway", "amp", "phase", "color", "alpha")

    def __init__(self, width, height, initial=False):
        self.reset(width, height)
        if initial:
            self.y = random.uniform(0, height)

    def reset(self, width, height):
        self.x = random.uniform(-20, width + 20)
        self.y = random.uniform(-height * 0.15, -4)
        depth = random.random()
        self.r = 1.0 + depth * depth * depth * 4.0
        self.vy = 18 + depth * depth * 70
        self.sway = 0.5 + random.random() * 1.4
        self.amp = 6 + depth * 26
        self.phase = random.uniform(0, math.tau)
        (r, g, b), _ = random.choices(FLAKE_COLORS, weights=[c[1] for c in FLAKE_COLORS])[0]
        self.color = (r, g, b)
        self.alpha = 0.38 + depth * 0.62

    def step(self, width, height, dt, clock):
        self.y += self.vy * dt
        self.x += math.sin(clock * self.sway + self.phase) * self.amp * dt
        if self.y - self.r > height + 6:
            self.reset(width, height)
            self.y = -self.r
        if self.x < -30:
            self.x = width + 20
        elif self.x > width + 30:
            self.x = -20

    def draw(self, cr):
        r, g, b = self.color
        if self.r > 1.4:
            cr.set_source_rgba(r, g, b, self.alpha * 0.14)
            cr.arc(self.x, self.y, self.r * 2.6, 0, math.tau)
            cr.fill()
        cr.set_source_rgba(r, g, b, self.alpha)
        cr.arc(self.x, self.y, self.r, 0, math.tau)
        cr.fill()


class SnowLock(Gtk.Window):
    def __init__(self, standalone=False, static=False):
        super().__init__(title="snowlock")
        self.standalone = standalone
        self.static = static
        self.set_decorated(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_keep_above(True)
        self.connect("destroy", Gtk.main_quit)
        self.connect("key-press-event", self.on_key)

        self.width = 0
        self.height = 0
        self.bg = None
        self.flakes = []
        self.clock = 0.0
        self.last = time.monotonic()
        self.lock_seen = False
        self.bg_path = wallpaper_path()

        # Two layers: the wallpaper is painted once into a static layer, the
        # snow lives on a transparent layer above it.  Only the snow layer is
        # redrawn per frame, which keeps the lock screen light on a weak GPU.
        self.set_app_paintable(True)
        visual = self.get_screen().get_rgba_visual()
        if visual is not None:
            self.set_visual(visual)
        css = Gtk.CssProvider()
        css.load_from_data(b"window { background-color: transparent; }")
        self.get_style_context().add_provider(css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        self.fixed = Gtk.Fixed()
        self.bg_area = Gtk.DrawingArea()
        self.bg_area.connect("draw", self.on_draw_background)
        self.snow_area = Gtk.DrawingArea()
        self.snow_area.connect("draw", self.on_draw_snow)
        self.fixed.add(self.bg_area)
        self.fixed.add(self.snow_area)
        self.add(self.fixed)
        self.connect("size-allocate", self.on_allocate)

        if not self.static:
            GLib.timeout_add(FRAME_MS, self.tick)
        GLib.timeout_add_seconds(1, self.watchdog)

        self.show_all()
        self.fullscreen()

    def on_key(self, _widget, event):
        if event.keyval == Gdk.KEY_Escape:
            Gtk.main_quit()
            return True
        return False

    def on_allocate(self, _widget, alloc):
        width, height = alloc.width, alloc.height
        if width <= 1 or height <= 1:
            return
        if (width, height) == (self.width, self.height) and self.bg is not None:
            return
        self.resize(width, height)
        for area in (self.bg_area, self.snow_area):
            area.set_size_request(width, height)
            self.fixed.move(area, 0, 0)
        self.bg_area.queue_draw()

    def on_draw_background(self, _widget, cr):
        if self.bg is None:
            return False
        cr.set_source_surface(self.bg, 0, 0)
        cr.paint()
        return True

    def on_draw_snow(self, _widget, cr):
        for flake in self.flakes:
            flake.draw(cr)
        return True

    def resize(self, width, height):
        self.width = width
        self.height = height
        self.bg = self.load_background(width, height)
        if self.static:
            self.flakes = []
            return
        count = max(90, int(width * height / 12500))
        self.flakes = [Flake(width, height, initial=True) for _ in range(count)]

    def load_background(self, width, height):
        try:
            pixbuf = GdkPixbuf.Pixbuf.new_from_file(self.bg_path)
        except Exception:
            surface = cairo.ImageSurface(cairo.FORMAT_RGB24, width, height)
            context = cairo.Context(surface)
            context.set_source_rgb(*tuple(c * 0.62 for c in BASE))
            context.paint()
            return surface

        scale = max(width / pixbuf.get_width(), height / pixbuf.get_height())
        scaled = pixbuf.scale_simple(
            max(1, round(pixbuf.get_width() * scale)),
            max(1, round(pixbuf.get_height() * scale)),
            GdkPixbuf.InterpType.BILINEAR,
        )
        x = max(0, (scaled.get_width() - width) // 2)
        y = max(0, (scaled.get_height() - height) // 2)
        cropped = scaled.new_subpixbuf(x, y, min(width, scaled.get_width()), min(height, scaled.get_height()))
        # Cheap two-step blur so the clock stays readable, like hyprlock's blur.
        small = cropped.scale_simple(
            max(1, width // 9), max(1, height // 9), GdkPixbuf.InterpType.BILINEAR
        )
        soft = small.scale_simple(width, height, GdkPixbuf.InterpType.BILINEAR)

        surface = cairo.ImageSurface(cairo.FORMAT_RGB24, width, height)
        context = cairo.Context(surface)
        Gdk.cairo_set_source_pixbuf(context, soft, 0, 0)
        context.paint()

        # Bake the darkening gradient in once instead of every frame.
        gradient = cairo.LinearGradient(0, 0, 0, height)
        gradient.add_color_stop_rgba(0.0, *tuple(c * 0.66 for c in BASE), 0.62)
        gradient.add_color_stop_rgba(0.55, *tuple(c * 0.72 for c in BASE), 0.48)
        gradient.add_color_stop_rgba(1.0, *tuple(c * 0.55 for c in BASE), 0.72)
        context.set_source(gradient)
        context.paint()
        return surface

    def tick(self):
        if self.static:
            return True
        now = time.monotonic()
        dt = min(0.05, now - self.last)
        self.last = now
        self.clock += dt
        if self.width and self.height:
            for flake in self.flakes:
                flake.step(self.width, self.height, dt, self.clock)
            self.snow_area.queue_draw()
        return True

    def watchdog(self):
        if self.standalone:
            return True
        if hyprlock_running():
            self.lock_seen = True
            return True
        # Wait a few seconds for hyprlock to start, then quit if it is gone.
        if self.lock_seen or self.clock > 8:
            Gtk.main_quit()
            return False
        return True


def main():
    standalone = "--standalone" in sys.argv
    static = "--static" in sys.argv
    # Wayland app_id / WM_CLASS: keep hyprland's window rules matching.
    GLib.set_prgname("snowlock")
    Gdk.set_program_class("snowlock")
    signal.signal(signal.SIGTERM, lambda *_: Gtk.main_quit())
    signal.signal(signal.SIGINT, lambda *_: Gtk.main_quit())
    SnowLock(standalone=standalone, static=static)
    Gtk.main()


if __name__ == "__main__":
    main()
