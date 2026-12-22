#!/usr/bin/env python3
"""Neon Dusk welcome screen — the animated "what changed" card.

Shown automatically on the first login after an update (see `welcome.sh`) and
replayable from SUPER + H → About → What's new.  A fullscreen layer-shell
overlay draws a dark nebula, drifting particles and a centred card whose title
letters spring in, whose changelog rows slide in one at a time and whose pulse
line stays alive.  Any key / click closes it, or it closes itself after 18 s.

Performance: the backdrop, card chrome, gradient title and every row are
rendered once into cached image surfaces.  Each intro frame is then just a
handful of clipped surface blits plus one small wave path, so the animation
runs at 60 fps even on the Ryzen 5 3500U / Vega 8.
"""
import argparse
import math
import random
import subprocess
import sys

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, GLib, Gtk, Pango, PangoCairo  # noqa: E402

try:
    gi.require_version("GtkLayerShell", "0.1")
    from gi.repository import GtkLayerShell  # noqa: E402
except (ValueError, ImportError):
    GtkLayerShell = None

from neonpalette import RELEASE


def hx(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


# --------------------------------------------------------- release theme ---
# The What's new card wears the theme of the update rather than the wallpaper.
# Change this block (plus release.conf) on every update.  v2.2 is
# "Blue Christmas": midnight blue, frost blue, icicles and star gold.
UPDATE_THEME = {
    "backdrop": "#070c18",
    "base": "#0c1221",
    "base_top": "#19243f",
    "primary": "#64c8ff",    # Christmas blue
    "secondary": "#a9e4ff",  # icicle
    "highlight": "#ffd98a",  # star gold
    "cool": "#7de1f0",       # frost cyan
    "soft": "#d9f4ff",       # snow
    "text": "#f4fbff",
    "muted": "#9cb7d6",
    "dim": "#6f8cae",
}

BACKDROP = hx(UPDATE_THEME["backdrop"])
BASE = hx(UPDATE_THEME["base"])
BASE_TOP = hx(UPDATE_THEME["base_top"])
PINK = hx(UPDATE_THEME["primary"])
ORCHID = hx(UPDATE_THEME["secondary"])
PEACH = hx(UPDATE_THEME["highlight"])
MINT = hx(UPDATE_THEME["cool"])
LIME = hx(UPDATE_THEME["soft"])
ROSE = hx(UPDATE_THEME["soft"])
TEXT = hx(UPDATE_THEME["text"])
MUTED = hx(UPDATE_THEME["muted"])
DIM = hx(UPDATE_THEME["dim"])
WHITE_HEX = UPDATE_THEME["text"]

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
RADIUS = 24
AUTO_CLOSE = 18.0
CACHE_PAD = 42
CACHE_AFTER = 0.85

CHANGES = [
    ("󰀻", "A launcher with living search",
     "SUPER + D is now a Cairo card with real app icons and side-slide typing.",
     PINK),
    ("󰌌", "Typing pops in the launcher",
     "Search letters slide in from the side in the app launcher, not only panels.",
     ORCHID),
    ("󰃭", "Blue Christmas, this update only",
     "This card wears its own frost-blue, icicle and star-gold release colours.",
     PEACH),
    ("󰂚", "A fresh name every update",
     "The big title and About entry change with each release: Blue Christmas.",
     MINT),
    ("󰒓", "Version 2.2",
     "About, the panel footer and the welcome badge now all report v2.2.",
     LIME),
    ("󰋼", "Changelog at the repo root",
     "CHANGELOG.md sits beside README.md, newest first and labelled by version.",
     ROSE),
]


def rgba(color, alpha=1.0):
    return (color[0], color[1], color[2], alpha)


def lerp(a, b, t):
    return a + (b - a) * t


def clamp01(t):
    return max(0.0, min(1.0, t))


def ease_out_cubic(t):
    t = clamp01(t)
    return 1 - (1 - t) ** 3


def ease_out_quint(t):
    t = clamp01(t)
    return 1 - (1 - t) ** 5


def ease_in_out(t):
    t = clamp01(t)
    return t * t * (3 - 2 * t)


def rounded_path(cr, x, y, width, height, radius):
    radius = min(radius, width / 2, height / 2)
    cr.new_sub_path()
    cr.arc(x + width - radius, y + radius, radius, -math.pi / 2, 0)
    cr.arc(x + width - radius, y + height - radius, radius, 0, math.pi / 2)
    cr.arc(x + radius, y + height - radius, radius, math.pi / 2, math.pi)
    cr.arc(x + radius, y + radius, radius, math.pi, 3 * math.pi / 2)
    cr.close_path()


def hexcolor(color):
    return "#{:02x}{:02x}{:02x}".format(
        int(color[0] * 255), int(color[1] * 255), int(color[2] * 255)
    )


class Welcome(Gtk.Window):
    def __init__(self, version, release_name=None):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.version = version
        self.release_name = release_name or RELEASE["RELEASE_NAME"]
        self.start = GLib.get_monotonic_time() / 1_000_000
        self.elapsed = 0.0
        self.pointer = (960.0, 540.0)
        self.closing = False
        self.started = False
        self.backdrop = None
        self.backdrop_dims = (0, 0)
        self.base_surface = None
        self.base_dims = (0, 0)
        self.title_surface = None
        self.title_dims = (0, 0)
        self.row_surfaces = []
        self.row_dims = (0, 0)
        self.progress_surface = None
        self.progress_dim = (0, 0)
        self.countdown_second = None
        self.countdown_layout = None
        self.layout_cache = {}

        self.set_decorated(False)
        self.set_app_paintable(True)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_resizable(False)
        self.set_title("neonwelcome")
        self.set_can_focus(True)
        self.add_events(
            Gdk.EventMask.POINTER_MOTION_MASK
            | Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.KEY_PRESS_MASK
        )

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
            GtkLayerShell.set_namespace(self, "neonwelcome")
            GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
            for edge in (
                GtkLayerShell.Edge.TOP,
                GtkLayerShell.Edge.BOTTOM,
                GtkLayerShell.Edge.LEFT,
                GtkLayerShell.Edge.RIGHT,
            ):
                GtkLayerShell.set_anchor(self, edge, True)
            GtkLayerShell.set_exclusive_zone(self, -1)
            GtkLayerShell.set_keyboard_mode(
                self, GtkLayerShell.KeyboardMode.EXCLUSIVE
            )
        else:
            self.resize(1920, 1080)

        self.connect("draw", self.on_draw)
        self.connect("key-press-event", self.on_key)
        self.connect("button-press-event", self.on_click)
        self.connect("motion-notify-event", self.on_motion)
        self.connect("destroy", self.on_destroy)
        self.connect("map", self.on_map)

        self.build_content()
        self.build_particles()
        self.prewarm()

        self.show_all()
        self.present()
        GLib.timeout_add(16, self.tick)

    # ------------------------------------------------------------- content ---
    def layout(self, markup, size, bold=False, color=None, width=None,
               ellipsize=False, family=None, weight=None, cache=True):
        if family is None:
            family = FONT
        if weight is None:
            if bold:
                w = Pango.Weight.BOLD
            elif family == ICON_FONT:
                w = Pango.Weight.NORMAL
            else:
                w = Pango.Weight.SEMIBOLD
        else:
            w = {
                "medium": Pango.Weight.MEDIUM,
                "semibold": Pango.Weight.SEMIBOLD,
                "bold": Pango.Weight.BOLD,
                "normal": Pango.Weight.NORMAL,
            }.get(weight, Pango.Weight.SEMIBOLD)
            if bold:
                w = Pango.Weight.BOLD
        if markup is None:
            markup = ""
        if color is not None and not markup.startswith("<span"):
            markup = f'<span foreground="{color}">{markup}</span>'
        key = (family, int(w), int(size * 0.75 * Pango.SCALE), width,
               bool(ellipsize), markup)
        if cache:
            cached = self.layout_cache.get(key)
            if cached is not None:
                return cached
        layout = self.create_pango_layout("")
        desc = Pango.FontDescription()
        desc.set_family(family)
        desc.set_weight(w)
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
        if cache:
            self.layout_cache[key] = layout
        return layout

    def icon_layout(self, icon, color, size=18.0):
        if icon == "Aa":
            return self.layout(icon, size - 1, bold=True, color=color)
        return self.layout(icon, size, family=ICON_FONT, color=color)

    def build_content(self):
        # Geometry shared by the static cache and the animated overlays.
        self.pad = 40
        self.badge_y = 40
        self.eyebrow_y = self.badge_y + 54
        self.title_y = self.eyebrow_y + 22
        self.title_size = 58.0

        safe_name = (
            self.release_name.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .upper()
        )
        # The big gradient title IS the update name, so every release gets a
        # fresh headline; Neon Dusk stays as the small version badge.
        self.title_text = self.release_name.upper()
        title_markup = (
            f'<span foreground="{WHITE_HEX}" weight="bold">{safe_name}</span>'
        )
        max_title_w = 880 - self.pad * 2
        while True:
            self.title_layout = self.layout(
                title_markup, self.title_size, cache=False,
            )
            self.title_w, self.title_h = self.title_layout.get_pixel_size()
            if self.title_w <= max_title_w or self.title_size <= 34.0:
                break
            self.title_size -= 2.0
        self.title_cells = []
        text = self.title_text
        total_bytes = len(text.encode("utf-8"))
        byte = 0
        for index, char in enumerate(text):
            start_pos = self.title_layout.index_to_pos(byte)
            next_byte = byte + len(char.encode("utf-8"))
            if next_byte < total_bytes:
                end_x = self.title_layout.index_to_pos(next_byte).x / Pango.SCALE
            else:
                end_x = float(self.title_w)
            self.title_cells.append(
                (start_pos.x / Pango.SCALE, end_x - start_pos.x / Pango.SCALE, char)
            )
            byte = next_byte

        self.subtitle_y = self.title_y + self.title_h
        self.eyebrow = self.layout(
            f'<span foreground="{hexcolor(MINT)}" weight="bold">'
            "WHAT &#183; CHANGED</span>",
            10.5,
        )
        self.subtitle = self.layout(
            f'<span foreground="{hexcolor(MUTED)}" weight="medium">'
            f"the {self.version} update &#183; animated launcher search, "
            "blue christmas colours and a tidier repo</span>",
            12.2,
            width=680,
            ellipsize=True,
        )
        _sw, self.subtitle_h = self.subtitle.get_pixel_size()
        self.wave_y = self.subtitle_y + self.subtitle_h + 14
        self.row_top = self.wave_y + 24
        self.row_height = 64.0
        self.content_w = 880 - self.pad * 2

        self.rows = []
        for icon, label, desc, color in CHANGES:
            self.rows.append(
                {
                    "icon_text": icon,
                    "icon": self.icon_layout(icon, hexcolor(TEXT)),
                    "icon_ink": hexcolor(TEXT),
                    "label": self.layout(
                        f'<span foreground="{hexcolor(TEXT)}" weight="bold">'
                        f'{label}</span>',
                        14.5,
                    ),
                    "desc": self.layout(
                        f'<span foreground="{hexcolor(MUTED)}" weight="medium">'
                        f"{desc}</span>",
                        11.2,
                        width=680,
                        ellipsize=True,
                    ),
                    "color": color,
                }
            )

        self.badge = self.layout(
            f'<span foreground="{hexcolor(TEXT)}" weight="bold">'
            f"NEON DUSK &#183; {self.version}</span>",
            9.8, family=MONO_FONT,
        )
        self.badge_sub = self.layout(
            f'<span foreground="{hexcolor(DIM)}" weight="medium">just updated</span>',
            9.8,
        )
        self.footer_hint = self.layout(
            f'<span foreground="{hexcolor(MUTED)}" weight="semibold">to close</span>',
            10.5,
        )
        self.footer_brand = self.layout(
            f'<span foreground="{hexcolor(DIM)}" weight="semibold">'
            "entirely vibecoded</span>",
            9.5,
        )
        self.customize = self.layout(
            f'<span foreground="{hexcolor(MUTED)}" weight="semibold">'
            f'<span foreground="{hexcolor(PINK)}">super + h</span> to customize'
            "</span>",
            10.5,
        )

    def build_particles(self):
        rng = random.Random(7)
        palette = [PINK, ORCHID, PEACH, MINT, LIME, ROSE]
        self.particles = []
        for _ in range(66):
            self.particles.append(
                {
                    "x": rng.random(),
                    "y": rng.random(),
                    "r": rng.uniform(0.8, 2.6),
                    "speed": rng.uniform(0.006, 0.026),
                    "drift": rng.uniform(-0.004, 0.004),
                    "phase": rng.uniform(0, math.tau),
                    "color": palette[rng.randrange(len(palette))],
                    "alpha": rng.uniform(0.10, 0.35),
                }
            )
        self.orbs = [
            (0.16, 0.10, 0.42, PINK, 0.055),
            (0.88, 0.16, 0.50, ORCHID, 0.045),
            (0.74, 0.92, 0.46, MINT, 0.030),
        ]

    def prewarm(self):
        """Build the big cached surfaces before the window is shown, so the
        very first visible frame is already cheap and the intro runs at 60 fps."""
        try:
            display = Gdk.Display.get_default()
            monitor = display.get_primary_monitor() if display else None
            geometry = monitor.get_geometry() if monitor else None
            width, height = (geometry.width, geometry.height) if geometry else (1920, 1080)
        except (AttributeError, TypeError):
            width, height = 1920, 1080
        if width < 640 or height < 480:
            width, height = 1920, 1080
        self.pointer = (width / 2, height / 2)
        self.backdrop = self.render_backdrop(width, height)
        self.backdrop_dims = (width, height)
        cw, ch, _cx, _cy = self.card_geometry(width, height)
        self.ensure_caches(cw, ch)

    # -------------------------------------------------------------- events ---
    def on_map(self, *_args):
        self.started = True
        self.start = GLib.get_monotonic_time() / 1_000_000
        self.elapsed = 0.0
        return False

    def on_key(self, _widget, event):
        name = Gdk.keyval_name(event.keyval) or ""
        if name in (
            "Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R",
            "Super_L", "Super_R", "Caps_Lock", "Num_Lock",
        ):
            return True
        self.quit()
        return True

    def on_click(self, *_args):
        self.quit()
        return True

    def on_motion(self, _widget, event):
        self.pointer = (event.x, event.y)
        return False

    def on_destroy(self, *_args):
        Gtk.main_quit()
        return False

    def quit(self):
        if self.closing:
            return
        self.closing = True
        self.destroy()

    # ----------------------------------------------------------- animation ---
    def tick(self):
        if not self.started:
            GLib.timeout_add(16, self.tick)
            return False
        now = GLib.get_monotonic_time() / 1_000_000
        self.elapsed = now - self.start
        if self.elapsed >= AUTO_CLOSE and not self.closing:
            self.quit()
            return False
        self.queue_draw()
        GLib.timeout_add(16, self.tick)
        return False

    # -------------------------------------------------------------- render ---
    def on_draw(self, _widget, cr):
        width, height = self.get_size()
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        if self.started:
            self.elapsed = GLib.get_monotonic_time() / 1_000_000 - self.start

        intro = ease_out_cubic(clamp01(self.elapsed / 0.38))
        self.draw_backdrop(cr, width, height)
        self.draw_card(cr, width, height, intro)
        return False

    def render_backdrop(self, width, height):
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
        cr = cairo.Context(surface)
        cr.set_source_rgba(*rgba(BACKDROP, 0.86))
        cr.paint()

        for ox, oy, radius, color, alpha in self.orbs:
            cx = width * ox
            cy = height * oy
            r = min(width, height) * radius
            grad = cairo.RadialGradient(cx, cy, 0, cx, cy, r)
            grad.add_color_stop_rgba(0, *rgba(color, alpha))
            grad.add_color_stop_rgba(1, *rgba(color, 0))
            cr.set_source(grad)
            cr.paint()

        beam = cairo.LinearGradient(0, 0, width * 0.5, height)
        beam.add_color_stop_rgba(0, *rgba(PINK, 0.030))
        beam.add_color_stop_rgba(0.5, *rgba(ORCHID, 0.0))
        beam.add_color_stop_rgba(1, *rgba(MINT, 0.022))
        cr.set_source(beam)
        cr.paint()

        vignette = cairo.RadialGradient(
            width / 2, height / 2, min(width, height) * 0.35,
            width / 2, height / 2, max(width, height) * 0.72,
        )
        vignette.add_color_stop_rgba(0, 0, 0, 0, 0)
        vignette.add_color_stop_rgba(1, 0, 0, 0, 0.42)
        cr.set_source(vignette)
        cr.paint()
        return surface

    def draw_backdrop(self, cr, width, height):
        t = self.elapsed
        veil = ease_out_cubic(clamp01(t / 0.30))
        if self.backdrop is None or self.backdrop_dims != (width, height):
            self.backdrop = self.render_backdrop(width, height)
            self.backdrop_dims = (width, height)

        cr.set_source_surface(self.backdrop, 0, 0)
        cr.paint_with_alpha(veil)

        for particle in self.particles:
            travel = (particle["y"] - t * particle["speed"]) % 1.0
            x = (particle["x"] + t * particle["drift"]) % 1.0
            px = x * width
            py = travel * (height + 40) - 20
            pulse = 0.55 + 0.45 * math.sin(t * 1.7 + particle["phase"])
            alpha = particle["alpha"] * pulse * veil
            cr.set_source_rgba(*rgba(particle["color"], alpha))
            cr.arc(px, py, particle["r"], 0, math.tau)
            cr.fill()

    def card_geometry(self, width, height):
        cw = min(880, width - 80)
        ch = min(740, height - 80)
        return cw, ch, (width - cw) / 2, (height - ch) / 2 - 8

    # --------------------------------------------------------------- caches ---
    def ensure_caches(self, cw, ch):
        content_w = cw - self.pad * 2
        if self.base_surface is None or self.base_dims != (cw, ch):
            self.base_surface = self.render_base_surface(cw, ch)
            self.base_dims = (cw, ch)
        if self.title_surface is None or self.title_dims != (self.title_w, self.title_h):
            self.title_surface = self.render_title_surface()
            self.title_dims = (self.title_w, self.title_h)
        if not self.row_surfaces or self.row_dims != (content_w, self.row_height):
            self.row_surfaces = [
                self.render_row_surface(row, content_w, self.row_height)
                for row in self.rows
            ]
            self.row_dims = (content_w, self.row_height)
        if self.progress_surface is None or self.progress_dim != (int(content_w), 4):
            self.progress_surface = self.render_progress_surface(int(content_w))
            self.progress_dim = (int(content_w), 4)

    def render_base_surface(self, cw, ch):
        surface = cairo.ImageSurface(
            cairo.FORMAT_ARGB32,
            int(cw + CACHE_PAD * 2), int(ch + CACHE_PAD * 2),
        )
        cr = cairo.Context(surface)
        cr.translate(CACHE_PAD, CACHE_PAD)
        self.paint_card_static(cr, cw, ch)
        return surface

    def render_title_surface(self):
        w = int(math.ceil(self.title_w)) + 8
        h = int(math.ceil(self.title_h)) + 12
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, max(1, w), max(1, h))
        cr = cairo.Context(surface)
        cr.translate(4, 4)
        cr.push_group()
        cr.set_source_rgb(1, 1, 1)
        cr.move_to(0, 0)
        PangoCairo.show_layout(cr, self.title_layout)
        pattern = cr.pop_group()
        grad = cairo.LinearGradient(0, 0, self.title_w, 0)
        grad.add_color_stop_rgb(0, *PINK)
        grad.add_color_stop_rgb(0.52, *ORCHID)
        grad.add_color_stop_rgb(1, *PEACH)
        cr.set_source(grad)
        cr.mask(pattern)
        return surface

    def render_row_surface(self, row, content_w, row_height):
        surface = cairo.ImageSurface(
            cairo.FORMAT_ARGB32, max(1, int(math.ceil(content_w))), int(row_height)
        )
        cr = cairo.Context(surface)
        self.paint_row(cr, 0, 0, content_w, row, 1.0)
        return surface

    def render_progress_surface(self, width):
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, max(1, width), 4)
        cr = cairo.Context(surface)
        grad = cairo.LinearGradient(0, 0, width, 0)
        grad.add_color_stop_rgb(0, *PINK)
        grad.add_color_stop_rgb(0.5, *ORCHID)
        grad.add_color_stop_rgb(1, *PEACH)
        rounded_path(cr, 0, 0, width, 3.2, 1.6)
        cr.set_source(grad)
        cr.fill()
        return surface

    # ------------------------------------------------------------- painting ---
    def draw_card(self, cr, width, height, intro):
        cw, ch, card_x, card_y = self.card_geometry(width, height)
        self.ensure_caches(cw, ch)
        t = self.elapsed
        parallax_x = (self.pointer[0] - width / 2) / max(1, width) * 7
        parallax_y = (self.pointer[1] - height / 2) / max(1, height) * 5

        cr.save()
        cr.translate(card_x + cw / 2 + parallax_x, card_y + ch / 2 + parallax_y)
        scale = lerp(0.965, 1.0, intro)
        cr.scale(scale, scale)
        cr.translate(-cw / 2, -ch / 2 + lerp(22, 0, intro))

        fade = ease_out_cubic(clamp01(t / 0.20))
        use_group = fade < 0.999
        if use_group:
            cr.push_group()

        # 1. static chrome: shadow, body, badge, eyebrow, subtitle, footer
        cr.set_source_surface(self.base_surface, -CACHE_PAD, -CACHE_PAD)
        cr.paint()

        pad = self.pad
        x = pad
        content_w = cw - pad * 2

        # 2. gradient title: sliced letter reveal during the intro, cached blit after
        title_y = self.title_y
        if t < 0.55:
            for index, (cell_x, cell_w, _char) in enumerate(self.title_cells):
                start = 0.06 + index * 0.022
                local = clamp01((t - start) / 0.22)
                if local <= 0.0:
                    continue
                ease = ease_out_cubic(local)
                alpha = ease_out_cubic(clamp01(local * 1.5))
                dy = (1.0 - ease) * 18.0
                cr.save()
                cr.rectangle(x + cell_x - 1.5, title_y - 10,
                             cell_w + 3.0, self.title_h + 24)
                cr.clip()
                cr.set_source_surface(self.title_surface, x - 4, title_y - 4 + dy)
                if alpha < 0.999:
                    cr.paint_with_alpha(alpha)
                else:
                    cr.paint()
                cr.restore()
        else:
            cr.set_source_surface(self.title_surface, x - 4, title_y - 4)
            cr.paint()

        # 3. animated pulse line
        self.draw_wave(cr, x, self.wave_y, content_w)

        # 4. changelog rows (pre-rendered surfaces, staggered slide)
        for index, row_surface in enumerate(self.row_surfaces):
            start = 0.22 + index * 0.052
            local = clamp01((t - start) / 0.22)
            if local <= 0.0:
                continue
            ease = ease_out_cubic(local)
            alpha = ease_out_cubic(clamp01(local * 1.35))
            ry = self.row_top + index * self.row_height
            cr.set_source_surface(row_surface, x + (1.0 - ease) * 26.0, ry)
            if alpha < 0.999:
                cr.paint_with_alpha(alpha)
            else:
                cr.paint()

        # 5. countdown number + reverse progress bar
        self.draw_overlays(cr, cw, ch)

        if use_group:
            cr.pop_group_to_source()
            cr.paint_with_alpha(fade)
        cr.restore()

    def paint_card_static(self, cr, cw, ch):
        pad = self.pad
        x = pad
        content_w = cw - pad * 2

        # shadow
        for step in range(14, 0, -1):
            rounded_path(cr, -step * 0.38, step * 0.82,
                         cw + step * 0.76, ch + step * 0.78, RADIUS + step * 0.36)
            cr.set_source_rgba(0, 0, 0, 0.029)
            cr.fill()

        body = cairo.LinearGradient(0, 0, 0, ch)
        body.add_color_stop_rgb(0, *BASE_TOP)
        body.add_color_stop_rgb(1, *BASE)
        rounded_path(cr, 0, 0, cw, ch, RADIUS)
        cr.set_source(body)
        cr.fill()

        bloom = cairo.RadialGradient(cw * 0.14, 0, 6, cw * 0.14, 0, cw * 0.78)
        bloom.add_color_stop_rgba(0, *rgba(PINK, 0.09))
        bloom.add_color_stop_rgba(0.45, *rgba(ORCHID, 0.028))
        bloom.add_color_stop_rgba(1, *rgba(BASE, 0))
        rounded_path(cr, 0, 0, cw, ch, RADIUS)
        cr.set_source(bloom)
        cr.fill()

        border = cairo.LinearGradient(0, 0, cw, ch)
        border.add_color_stop_rgba(0, *rgba(PINK, 0.55))
        border.add_color_stop_rgba(0.48, *rgba(ORCHID, 0.30))
        border.add_color_stop_rgba(1, *rgba(PEACH, 0.38))
        for line_width, alpha in ((4.5, 0.032), (2.2, 0.065), (1.1, 1.0)):
            rounded_path(cr, 0.5, 0.5, cw - 1, ch - 1, RADIUS)
            cr.set_line_width(line_width)
            if alpha < 1.0:
                cr.set_source_rgba(1, 1, 1, alpha)
            else:
                cr.set_source(border)
            cr.stroke()

        cr.save()
        rounded_path(cr, 2, 2, cw - 4, ch - 4, RADIUS - 1)
        cr.clip()
        shine = cairo.LinearGradient(0, 0, cw * 0.72, 0)
        shine.add_color_stop_rgba(0, *rgba(TEXT, 0.075))
        shine.add_color_stop_rgba(1, *rgba(TEXT, 0))
        cr.set_source(shine)
        cr.rectangle(0, 0, cw, 2.2)
        cr.fill()
        cr.restore()

        # badge
        badge_w, badge_h = self.badge.get_pixel_size()
        chip_w = badge_w + 34
        rounded_path(cr, x, self.badge_y, chip_w, 26, 8)
        cr.set_source_rgba(*rgba(PINK, 0.12))
        cr.fill()
        rounded_path(cr, x, self.badge_y, chip_w, 26, 8)
        cr.set_line_width(1)
        cr.set_source_rgba(*rgba(PINK, 0.34))
        cr.stroke()
        cr.set_source_rgba(*rgba(PINK, 0.95))
        cr.arc(x + 13, self.badge_y + 13, 3.0, 0, math.tau)
        cr.fill()
        cr.set_source_rgb(*TEXT)
        cr.move_to(x + 23, self.badge_y + (26 - badge_h) / 2)
        PangoCairo.show_layout(cr, self.badge)

        sub_w, _sub_h = self.badge_sub.get_pixel_size()
        cr.set_source_rgb(*TEXT)
        cr.move_to(x + content_w - sub_w, self.badge_y + 5)
        PangoCairo.show_layout(cr, self.badge_sub)

        # eyebrow + subtitle
        cr.set_source_rgb(*TEXT)
        cr.move_to(x, self.eyebrow_y)
        PangoCairo.show_layout(cr, self.eyebrow)
        cr.move_to(x, self.subtitle_y)
        PangoCairo.show_layout(cr, self.subtitle)

        # footer (static pieces; countdown + progress are animated overlays)
        footer_y = ch - 66
        grad = cairo.LinearGradient(x, 0, x + content_w, 0)
        grad.add_color_stop_rgba(0, *rgba(PINK, 0.42))
        grad.add_color_stop_rgba(0.45, *rgba(ORCHID, 0.22))
        grad.add_color_stop_rgba(1, *rgba(PEACH, 0.0))
        cr.set_source_rgba(*rgba(TEXT, 0.055))
        cr.rectangle(x, footer_y - 18, content_w, 1)
        cr.fill()
        cr.set_source(grad)
        cr.rectangle(x, footer_y - 18, content_w * 0.55, 1)
        cr.fill()

        cx = x
        for label in ("any key", "click"):
            layout = self.layout(label, 9.5, weight="semibold", color=hexcolor(TEXT))
            lw, lh = layout.get_pixel_size()
            chip_w = lw + 16
            rounded_path(cr, cx, footer_y, chip_w, 21, 7)
            cr.set_source_rgba(*rgba(TEXT, 0.055))
            cr.fill()
            rounded_path(cr, cx, footer_y, chip_w, 21, 7)
            cr.set_line_width(1)
            cr.set_source_rgba(*rgba(TEXT, 0.12))
            cr.stroke()
            cr.set_source_rgb(*TEXT)
            cr.move_to(cx + 8, footer_y + (21 - lh) / 2)
            PangoCairo.show_layout(cr, layout)
            cx += chip_w + 8
        cr.set_source_rgb(*TEXT)
        cr.move_to(cx, footer_y + 3)
        PangoCairo.show_layout(cr, self.footer_hint)

        cw2, _ch2 = self.customize.get_pixel_size()
        cr.move_to(x + content_w - cw2, footer_y + 3)
        PangoCairo.show_layout(cr, self.customize)

        bw, _bh = self.footer_brand.get_pixel_size()
        cr.move_to(x + (content_w - bw) / 2, footer_y + 25)
        PangoCairo.show_layout(cr, self.footer_brand)

    def draw_wave(self, cr, x, y, width):
        t = self.elapsed
        steps = 72
        points = []
        base_x = x
        for i in range(steps + 1):
            px = base_x + width * i / steps
            envelope = math.sin(math.pi * i / steps) ** 0.7
            py = y + math.sin(i * 0.22 + t * 2.1) * 2.6 * envelope
            py += math.sin(i * 0.09 - t * 1.1) * 1.8 * envelope
            points.append((px, py))

        cr.save()
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        path = cairo.LinearGradient(x, 0, x + width, 0)
        path.add_color_stop_rgba(0, *rgba(PINK, 0.10))
        path.add_color_stop_rgba(0.5, *rgba(ORCHID, 0.85))
        path.add_color_stop_rgba(1, *rgba(MINT, 0.10))

        cr.move_to(*points[0])
        for px, py in points[1:]:
            cr.line_to(px, py)
        cr.set_source_rgba(*rgba(ORCHID, 0.13))
        cr.set_line_width(7)
        cr.stroke()

        cr.move_to(*points[0])
        for px, py in points[1:]:
            cr.line_to(px, py)
        cr.set_source(path)
        cr.set_line_width(1.8)
        cr.stroke()

        head = (t * 0.35) % 1.0
        hx = x + width * head
        hy = y + math.sin(head * steps * 0.22 + t * 2.1) * 2.6 * math.sin(
            math.pi * head
        ) ** 0.7
        cr.set_source_rgba(*rgba(TEXT, 0.9))
        cr.arc(hx, hy, 2.2, 0, math.tau)
        cr.fill()
        cr.restore()

    def draw_overlays(self, cr, cw, ch):
        pad = self.pad
        content_w = cw - pad * 2
        footer_y = ch - 66

        remaining = max(0.0, AUTO_CLOSE - self.elapsed)
        second = int(math.ceil(remaining))
        if second != self.countdown_second:
            self.countdown_second = second
            self.countdown_layout = self.layout(
                f'<span foreground="{hexcolor(DIM)}" weight="medium">'
                f"auto-close in {second}s</span>",
                9.5,
            )
        cw2, _ch2 = self.countdown_layout.get_pixel_size()
        cr.set_source_rgb(*TEXT)
        cr.move_to(pad + content_w - cw2, footer_y + 25)
        PangoCairo.show_layout(cr, self.countdown_layout)

        progress = ease_in_out(max(0.0, 1.0 - self.elapsed / AUTO_CLOSE))
        if progress > 0 and self.progress_surface is not None:
            bar_w = content_w * progress
            cr.save()
            cr.rectangle(pad, ch - 15, max(0.0, bar_w), 4)
            cr.clip()
            cr.set_source_surface(self.progress_surface, pad, ch - 15)
            cr.paint()
            cr.restore()

    def paint_row(self, cr, x, y, width, row, alpha):
        color = row["color"]
        chip = 40.0
        ry = y + 10

        cr.set_source_rgba(*rgba(color, 0.80 * alpha))
        rounded_path(cr, x, ry + 4, 3, chip - 8, 2)
        cr.fill()

        rounded_path(cr, x + 16, ry, chip, chip, 12)
        grad = cairo.LinearGradient(x + 16, ry, x + 16 + chip, ry + chip)
        grad.add_color_stop_rgba(0, *rgba(color, 0.20 * alpha))
        grad.add_color_stop_rgba(1, *rgba(color, 0.055 * alpha))
        cr.set_source(grad)
        cr.fill()
        rounded_path(cr, x + 16, ry, chip, chip, 12)
        cr.set_line_width(1)
        cr.set_source_rgba(*rgba(color, 0.32 * alpha))
        cr.stroke()

        icon = row["icon"]
        iw, ih = icon.get_pixel_size()
        cr.set_source_rgb(*TEXT)
        cr.move_to(x + 16 + (chip - iw) / 2, ry + (chip - ih) / 2)
        PangoCairo.show_layout(cr, icon)

        text_x = x + 72
        cr.set_source_rgb(*TEXT)
        cr.move_to(text_x, ry + 1)
        PangoCairo.show_layout(cr, row["label"])
        cr.move_to(text_x, ry + 22)
        PangoCairo.show_layout(cr, row["desc"])

        cr.set_source_rgba(*rgba(color, 0.55 * alpha))
        cr.arc(x + width - 6, ry + chip / 2, 2.4, 0, math.tau)
        cr.fill()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default=RELEASE["RELEASE_VERSION"])
    parser.add_argument("--name", default=RELEASE["RELEASE_NAME"])
    args = parser.parse_args()

    if GtkLayerShell is None:
        print("gtk-layer-shell is required", file=sys.stderr)
        return 1

    GLib.set_prgname("neonwelcome")
    Gdk.set_program_class("neonwelcome")
    Welcome(args.version, args.name)
    Gtk.main()
    return 0


if __name__ == "__main__":
    sys.exit(main())
