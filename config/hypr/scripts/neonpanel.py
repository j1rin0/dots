#!/usr/bin/env python3
"""Neon Dusk panel renderer — the animated replacement for wofi text menus.

Two modes, both drawn with cairo + Pango on a GTK layer-shell surface:

  neonpanel.py --menu --title Customize  < items.tsv
  neonpanel.py --launcher
  neonpanel.py --info --title CPU --chart cpu < lines.txt

Launcher mode scans installed .desktop applications, draws them with their real
icons and prints the chosen .desktop file path (the wrapper launches it).

Info mode takes Pango markup lines on stdin. The line ``__CHART__`` is replaced
by a real, continuously stroked 2-minute history chart (area gradient, grid,
stats, hover readout) fed by the sysstat sampler.

Menu mode takes TSV rows ``id<TAB>label<TAB>value<TAB>icon<TAB>description``.
A row whose id is ``-`` is a section heading. Selecting a row prints its id.

The panel is a layer-shell overlay anchored to the top-right like the old wofi
popups, so it keeps the same "attached to the bar" feel, but it can animate:
the card eases in, rows stagger, the chart draws itself, the selection pill
glides and the chart reacts to the pointer.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import time

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import (  # noqa: E402
    Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango, PangoCairo,
)

try:
    gi.require_version("GtkLayerShell", "0.1")
    from gi.repository import GtkLayerShell  # noqa: E402
except (ValueError, ImportError):
    GtkLayerShell = None

# ---------------------------------------------------------------- palette ---
# Loaded from state/palette.json (derived from the active wallpaper by
# theme.py); falls back to stock Neon Dusk when no theme has been applied yet.
from neonpalette import RELEASE, hex_of, rgb3

BASE_TOP = rgb3("base_top")
BASE_BOTTOM = rgb3("base")
PINK = rgb3("pink")
PINK_HI = rgb3("pink_hi")
ORCHID = rgb3("orchid")
PEACH = rgb3("peach")
MINT = rgb3("mint")
LIME = rgb3("lime")
ROSE = rgb3("rose")
YELLOW = rgb3("yellow")
TEXT = rgb3("text")
MUTED = rgb3("muted")
DIM = rgb3("dim")
TEXT_HEX = hex_of("text")
BASE_HEX = hex_of("base")
MUTED_HEX = hex_of("muted")
MUTED_HI_HEX = hex_of("muted_hi")
MUTED_MID_HEX = hex_of("muted_mid")
MUTED_MID2_HEX = hex_of("muted_mid2")
MUTED_LO_HEX = hex_of("muted_lo")
MUTED_LO2_HEX = hex_of("muted_lo2")
MUTED_LO3_HEX = hex_of("muted_lo3")
DIM_HEX = hex_of("dim")
ICON_HEX = hex_of("soft")
SOFT_HEX = hex_of("soft")
PINK_HI_HEX = hex_of("pink_hi")
YELLOW_HEX = hex_of("yellow")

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

TYPE_ANIM = 0.40       # per-character search slide-in duration (seconds)
CARET_HOLD = 0.52      # keep the caret solid while a word is being typed
RADIUS = 20
PAD = 26
SHADOW = 18


def weight_name(weight):
    if weight == Pango.Weight.BOLD:
        return "bold"
    if weight == Pango.Weight.SEMIBOLD:
        return "semibold"
    if weight == Pango.Weight.MEDIUM:
        return "medium"
    return "normal"


def pango_weight(weight):
    return {
        "bold": Pango.Weight.BOLD,
        "semibold": Pango.Weight.SEMIBOLD,
        "medium": Pango.Weight.MEDIUM,
        "normal": Pango.Weight.NORMAL,
    }.get(weight, weight if isinstance(weight, int) else Pango.Weight.SEMIBOLD)


def rgba(color, alpha=1.0):
    return (color[0], color[1], color[2], alpha)


def lerp(a, b, t):
    return a + (b - a) * t


def ease_out_cubic(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def ease_out_quint(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 5


def clamp01(t):
    return max(0.0, min(1.0, t))


def ease_out_back(t):
    t = clamp01(t)
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * (t - 1.0) ** 3 + c1 * (t - 1.0) ** 2


def rounded_path(cr, x, y, width, height, radius):
    radius = min(radius, width / 2, height / 2)
    cr.new_sub_path()
    cr.arc(x + width - radius, y + radius, radius, -math.pi / 2, 0)
    cr.arc(x + width - radius, y + height - radius, radius, 0, math.pi / 2)
    cr.arc(x + radius, y + height - radius, radius, math.pi / 2, math.pi)
    cr.arc(x + radius, y + radius, radius, math.pi, 3 * math.pi / 2)
    cr.close_path()


def escape(text):
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def word_initials(text):
    """First letters of a label's words, including camelCase boundaries."""
    initials = []
    for chunk in re.split(r"[^0-9A-Za-z]+", text or ""):
        if not chunk:
            continue
        parts = re.findall(
            r"[A-Z]+(?=[A-Z][a-z]|[0-9]|$)|[A-Z]?[a-z]+|[0-9]+", chunk
        )
        for part in parts or [chunk]:
            initials.append(part[0].lower())
    return "".join(initials)


def is_subsequence(needle, haystack):
    pos = 0
    for char in needle:
        pos = haystack.find(char, pos)
        if pos < 0:
            return False
        pos += 1
    return True


def launcher_state_path():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(
        os.path.expanduser("~"), ".config"
    )
    return os.path.join(base, "hypr", "state", "launcher.json")


def load_launcher_state(path=None):
    """Read pinned apps and launch history, tolerating missing/corrupt state."""
    path = path or launcher_state_path()
    favorites, launches = [], {}
    try:
        with open(path, encoding="utf-8") as handle:
            raw = json.load(handle)
    except (OSError, ValueError, TypeError):
        raw = {}
    if not isinstance(raw, dict):
        return favorites, launches
    pinned = raw.get("favorites")
    if isinstance(pinned, list):
        seen = set()
        for desktop in pinned:
            if isinstance(desktop, str) and desktop and desktop not in seen:
                seen.add(desktop)
                favorites.append(desktop)
    history = raw.get("launches")
    if isinstance(history, dict):
        for desktop, entry in history.items():
            if not isinstance(desktop, str) or not isinstance(entry, dict):
                continue
            try:
                count = max(0, int(entry.get("count", 0)))
                last = max(0.0, float(entry.get("last", 0.0)))
            except (TypeError, ValueError):
                continue
            if count:
                launches[desktop] = {"count": count, "last": last}
    return favorites, launches


def save_launcher_state(favorites, launches, path=None):
    """Atomically persist launcher favourites and frecency history."""
    path = path or launcher_state_path()
    tmp = None
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = f"{path}.tmp.{os.getpid()}"
        payload = {
            "version": 1,
            "favorites": sorted(favorites),
            "launches": launches,
        }
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True)
            handle.write("\n")
        os.replace(tmp, path)
    except OSError:
        if tmp:
            try:
                os.unlink(tmp)
            except OSError:
                pass


def frecency_score(entry, now):
    """Launch count weighted by how recently the app was last picked."""
    if not isinstance(entry, dict):
        return 0.0
    try:
        count = max(0, int(entry.get("count", 0)))
        last = float(entry.get("last", 0.0))
    except (TypeError, ValueError):
        return 0.0
    if count <= 0:
        return 0.0
    age = max(0.0, now - last)
    if age <= 3600:
        multiplier = 4.0
    elif age <= 86400:
        multiplier = 2.5
    elif age <= 7 * 86400:
        multiplier = 1.6
    elif age <= 30 * 86400:
        multiplier = 1.0
    else:
        multiplier = 0.5
    return count * multiplier


class Panel(Gtk.Window):
    def __init__(self, spec):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.spec = spec
        self.width = spec["width"]
        self.total_width = self.width + SHADOW * 2
        self.total_height = 400
        self.intro_start = None
        self.intro_len = 0.18
        self.intro = 0.0
        self.scroll = 0.0
        self.max_scroll = 0.0
        self.hover_chart = None
        self.hover_row = None
        self.selected = 0
        self.highlight_y = None
        self.query = ""
        self.query_times = []
        self.blink = 0.0
        self.current_time = time.monotonic()
        self.last_tick = time.monotonic()
        self.blink_state = 0
        self.closing = False
        self.animating = True
        self.tabs_mode = bool(spec.get("tabs"))
        self.launcher = bool(spec.get("launcher"))
        self.launcher_icons = {}
        self.launcher_favorites = set()
        self.launcher_launches = {}
        self.tabs = []
        self.tab_index = 0
        self.sidebar_w = 166.0
        self.sidebar_gap = 18.0
        self.tab_h = 44.0
        self.tab_gap = 6.0
        self.tab_rects = []
        self.tab_hover = None
        self.tab_indicator_y = None
        self.tab_anim_start = 0.0
        self.tab_anim_dir = 1.0
        self.filter_anim_start = 0.0
        self.layout_cache = {}
        self.card_surface = None
        self.card_dims = None
        self.rows_surface = None
        self.rows_key = None
        self.rows_metrics = None

        self.set_decorated(False)
        self.set_app_paintable(True)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_resizable(False)
        self.set_title("neonpanel")
        self.set_can_focus(True)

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
            GtkLayerShell.set_namespace(self, "neonpanel")
            GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
            GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, True)
            GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.RIGHT, True)
            GtkLayerShell.set_margin(self, GtkLayerShell.Edge.TOP, 46)
            GtkLayerShell.set_margin(self, GtkLayerShell.Edge.RIGHT, 14)
            GtkLayerShell.set_exclusive_zone(self, -1)
            GtkLayerShell.set_keyboard_mode(
                self, GtkLayerShell.KeyboardMode.EXCLUSIVE
            )

        self.connect("draw", self.on_draw)
        self.connect("key-press-event", self.on_key)
        self.connect("button-press-event", self.on_click)
        self.connect("motion-notify-event", self.on_motion)
        self.connect("scroll-event", self.on_scroll)
        self.connect("focus-out-event", self.on_focus_out)
        self.add_events(
            Gdk.EventMask.POINTER_MOTION_MASK
            | Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.SCROLL_MASK
            | Gdk.EventMask.KEY_PRESS_MASK
        )

        if spec["mode"] == "info":
            self.prepare_info()
        else:
            self.prepare_menu()

        self.set_default_size(self.total_width, self.total_height)
        self.resize(self.total_width, self.total_height)
        self.show_all()
        self.present()
        GLib.timeout_add(16, self.tick)

    # ------------------------------------------------------------- layouts ---
    def make_layout(self, markup=None, size=13.0, bold=False, color=None,
                    width=None, ellipsize=False, spacing=0, family=None,
                    weight=None, cache=True):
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
            if bold:
                w = Pango.Weight.BOLD
            else:
                w = weight if isinstance(weight, int) else pango_weight(weight)
        if markup is None:
            markup = ""
        if color is not None and not markup.startswith("<span"):
            markup = f'<span foreground="{color}">{markup}</span>'
        key = (family, int(w), int(size * 0.75 * Pango.SCALE), width,
               bool(ellipsize), spacing, markup)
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
            layout.set_spacing(int(spacing * Pango.SCALE))
        if ellipsize:
            layout.set_ellipsize(Pango.EllipsizeMode.END)
        if cache:
            if len(self.layout_cache) > 1500:
                self.layout_cache.clear()
            self.layout_cache[key] = layout
        return layout

    def icon_layout(self, icon, size=14.0, color=TEXT_HEX):
        return self.make_layout(icon, size=size, family=ICON_FONT, color=color)

    def prepare_info(self):
        self.intro_len = 0.24
        self.items = []
        text_lines = self.spec["lines"]
        chart_index = 0
        for line in text_lines:
            if line.strip() == "__CHART__":
                self.items.append({"type": "chart", "index": chart_index})
                chart_index += 1
            else:
                self.items.append({"type": "line", "markup": line})

        content_width = self.width - PAD * 2
        body_height = 0.0
        for item in self.items:
            if item["type"] == "chart":
                item["height"] = 214.0
            else:
                layout = self.make_layout(item["markup"], size=12.6,
                                          width=content_width)
                item["height"] = max(17.0, layout.get_pixel_size()[1] + 3.0)
            body_height += item["height"]

        header = 72.0
        footer = 46.0
        gap = 16.0
        wanted = header + body_height + footer + PAD * 2 + SHADOW * 2 + gap
        self.total_height = int(min(940, max(320, wanted)))
        self.content_top = SHADOW + PAD + header
        self.footer_top = self.total_height - SHADOW - PAD - footer
        self.content_height = max(40.0, self.footer_top - gap - self.content_top)
        self.max_scroll = max(0.0, body_height - self.content_height)
        self.chart_rects = []
        self.layouts = {}
        for item in self.items:
            if item["type"] == "line":
                self.layouts[id(item)] = self.make_layout(
                    item["markup"], size=12.6, width=content_width
                )

    def prepare_menu(self):
        self.intro_len = 0.17
        self.tab_index = 0
        self.rows_key = None
        if self.launcher:
            self.prepare_launcher()
            return
        if self.tabs_mode:
            self.prepare_tabs()
            return
        self.menu_items = []
        for line in self.spec["rows"]:
            fields = line.split("\t")
            while len(fields) < 5:
                fields.append("")
            item = {
                "id": fields[0].strip(),
                "label": fields[1].strip(),
                "value": fields[2].strip(),
                "icon": fields[3].strip(),
                "desc": fields[4].strip(),
            }
            self.menu_items.append(item)
        self.filtered = [item for item in self.menu_items if item["id"] != "-"]
        self.section_headers = {}
        last_heading = ""
        for item in self.menu_items:
            if item["id"] == "-":
                last_heading = item["label"]
            else:
                self.section_headers[item["id"]] = last_heading

        self.row_height = 54.0
        self.heading_height = 30.0
        header = 116.0
        footer = 46.0
        gap = 16.0
        rows = sum(
            self.row_height if item["id"] != "-" else self.heading_height
            for item in self.menu_items
        )
        wanted = header + rows + footer + PAD * 2 + SHADOW * 2 + gap
        self.total_height = int(min(920, max(240, wanted)))
        self.list_top = SHADOW + PAD + header
        self.footer_top = self.total_height - SHADOW - PAD - footer
        self.list_height = max(60.0, self.footer_top - gap - self.list_top)
        self.view_scroll = 0.0
        self.target_scroll = 0.0
        self.highlight_y = None
        self.selected = 0 if any(i["id"] != "-" for i in self.filtered) else -1
        self.total_list_height = rows

    def prepare_launcher(self):
        """Installed applications as rows, with real icons and live search."""
        self.intro_len = 0.17
        self.menu_items = []
        seen = set()
        try:
            apps = Gio.AppInfo.get_all()
        except Exception:
            apps = []
        for app in apps:
            try:
                if not app.should_show():
                    continue
                name = (app.get_display_name() or app.get_name() or "").strip()
                desktop = ""
                if hasattr(app, "get_filename"):
                    desktop = app.get_filename() or ""
                if not desktop:
                    app_id = app.get_id() or ""
                    info = Gio.DesktopAppInfo.new(app_id) if app_id else None
                    if info is not None:
                        desktop = info.get_filename() or ""
                if not name or not desktop or desktop in seen:
                    continue
                seen.add(desktop)
                try:
                    desc = (app.get_description() or "").strip()
                except Exception:
                    desc = ""
                if not desc:
                    try:
                        desc = (app.get_generic_name() or "").strip()
                    except Exception:
                        desc = ""
                try:
                    keywords = " ".join(app.get_keywords() or [])
                except Exception:
                    keywords = ""
                label_lower = name.lower()
                self.menu_items.append({
                    "id": desktop,
                    "label": name,
                    "value": "",
                    "icon": "",
                    "desc": desc,
                    "keywords": keywords,
                    "gio_icon": app.get_icon(),
                    "_label_lower": label_lower,
                    "_label_words": re.findall(r"[a-z0-9]+", label_lower),
                    "_haystack": " ".join((
                        name, desc, desktop, keywords,
                    )).lower(),
                    "_initials": word_initials(name),
                })
            except Exception:
                continue
        self.menu_items.sort(key=lambda item: (item["label"].lower(), item["id"]))
        pinned, history = load_launcher_state()
        self.launcher_favorites = set(pinned)
        self.launcher_launches = history
        self.filtered = []
        self.section_headers = {}
        self.row_height = 54.0
        self.heading_height = 30.0
        header = 116.0
        footer = 46.0
        gap = 16.0
        self.total_height = int(min(940, max(360, self.spec.get("height") or 660)))
        self.list_top = SHADOW + PAD + header
        self.footer_top = self.total_height - SHADOW - PAD - footer
        self.list_height = max(60.0, self.footer_top - gap - self.list_top)
        self.view_scroll = 0.0
        self.target_scroll = 0.0
        self.highlight_y = None
        self.selected = 0 if self.filtered else -1
        self.total_list_height = 0.0
        self.refilter_launcher(keep_anim=True)

    def prepare_tabs(self):
        """Tabbed "guide" menu: ``#TAB <name> <-> <icon>`` starts a page."""
        self.tabs = []
        current = None
        for line in self.spec["rows"]:
            fields = line.split("\t")
            while len(fields) < 5:
                fields.append("")
            if fields[0].strip() == "#TAB":
                current = {
                    "name": fields[1].strip() or "Tab",
                    "icon": fields[3].strip(),
                    "items": [],
                }
                self.tabs.append(current)
                continue
            if current is None:
                current = {"name": "Menu", "icon": "", "items": []}
                self.tabs.append(current)
            current["items"].append(
                {
                    "id": fields[0].strip(),
                    "label": fields[1].strip(),
                    "value": fields[2].strip(),
                    "icon": fields[3].strip(),
                    "desc": fields[4].strip(),
                }
            )

        if not self.tabs:
            self.tabs = [{"name": "Menu", "icon": "", "items": []}]

        self.row_height = 52.0
        self.heading_height = 28.0
        header = 116.0
        footer = 46.0
        gap = 16.0
        rows = 0.0
        for tab in self.tabs:
            tab_rows = sum(
                self.row_height if item["id"] != "-" else self.heading_height
                for item in tab["items"]
            )
            rows = max(rows, tab_rows)
        wanted = header + rows + footer + PAD * 2 + SHADOW * 2 + gap
        self.total_height = int(min(980, max(420, wanted)))
        self.list_top = SHADOW + PAD + header
        self.footer_top = self.total_height - SHADOW - PAD - footer
        self.list_height = max(120.0, self.footer_top - gap - self.list_top)

        self.sidebar_x = SHADOW + PAD
        self.sidebar_top = SHADOW + PAD + 52
        self.tab_rects = [
            (
                self.sidebar_x,
                self.sidebar_top + index * (self.tab_h + self.tab_gap),
                self.sidebar_w,
                self.tab_h,
            )
            for index in range(len(self.tabs))
        ]

        self.tab_index = 0
        self.set_tab(0)
        self.view_scroll = 0.0
        self.target_scroll = 0.0
        self.highlight_y = None
        wanted_tab = int(self.spec.get("tab_index", 0) or 0)
        if 0 < wanted_tab < len(self.tabs):
            self.set_tab(wanted_tab)

    def set_tab(self, index, reset=True, animate=True):
        if not self.tabs:
            return
        old = self.tab_index
        self.tab_index = index % len(self.tabs)
        if self.tab_index != old:
            self.tab_anim_dir = 1.0 if self.tab_index > old else -1.0
        now = GLib.get_monotonic_time() / 1_000_000
        self.menu_items = self.tabs[self.tab_index]["items"]
        self.filtered = [item for item in self.menu_items if item["id"] != "-"]
        if reset:
            self.query = ""
            self.query_times = []
            self.selected = 0 if self.filtered else -1
            self.view_scroll = 0.0
            self.target_scroll = 0.0
            self.highlight_y = None
        self.rows_key = None
        if animate:
            self.tab_anim_start = now
            self.filter_anim_start = now
        self.total_list_height = sum(
            self.row_height if item["id"] != "-" else self.heading_height
            for item in self.menu_items
        )
        self.queue_draw()

    # --------------------------------------------------------------- events ---
    def on_focus_out(self, *_args):
        # Layer surfaces lose keyboard focus when another window is clicked.
        if not self.closing and self.intro_start is not None:
            self.quit()
        return False

    def on_key(self, _widget, event):
        name = Gdk.keyval_name(event.keyval) or ""
        # Modifier presses themselves have printable Unicode keyvals
        # (e.g. Control_L = U+FFE3) and must never land in the search box.
        if getattr(event, "is_modifier", False) or name in (
            "Control_L", "Control_R", "Shift_L", "Shift_R",
            "Alt_L", "Alt_R", "Meta_L", "Meta_R", "Super_L", "Super_R",
            "Hyper_L", "Hyper_R", "ISO_Level3_Shift", "Caps_Lock", "Num_Lock",
        ):
            return False
        if name in ("Escape",):
            self.quit()
            return True
        if self.spec["mode"] == "menu":
            return self.menu_key(name, event)
        if name in ("Page_Down", "Down", "j"):
            self.scroll = min(self.max_scroll, self.scroll + 120)
            self.queue_draw()
            return True
        if name in ("Page_Up", "Up", "k"):
            self.scroll = max(0.0, self.scroll - 120)
            self.queue_draw()
            return True
        if name in ("Return", "space"):
            self.quit()
            return True
        return False

    def menu_key(self, name, event):
        if (self.launcher and name.lower() == "p"
                and event.state & Gdk.ModifierType.CONTROL_MASK):
            self.toggle_selected_favorite()
            return True
        if self.tabs_mode:
            if name == "Tab":
                self.set_tab(self.tab_index + 1)
                return True
            if name == "ISO_Left_Tab":
                self.set_tab(self.tab_index - 1)
                return True
            if name == "Right":
                self.set_tab(self.tab_index + 1)
                return True
            if name == "Left":
                self.set_tab(self.tab_index - 1)
                return True
        visible = self.visible_menu_items()
        if name in ("Down", "Tab"):
            if visible:
                self.selected = (self.selected + 1) % len(visible)
                self.ensure_selected_visible()
            return True
        if name in ("Up", "ISO_Left_Tab"):
            if visible:
                self.selected = (self.selected - 1) % len(visible)
                self.ensure_selected_visible()
            return True
        if name in ("Home",):
            self.selected = 0
            self.ensure_selected_visible()
            return True
        if name in ("End",):
            self.selected = max(0, len(visible) - 1)
            self.ensure_selected_visible()
            return True
        if name in ("Return", "KP_Enter"):
            if 0 <= self.selected < len(visible):
                chosen = visible[self.selected]
                if self.launcher:
                    self.record_launch(chosen)
                print(chosen["id"], flush=True)
                self.quit()
            return True
        if name in ("BackSpace",):
            now = GLib.get_monotonic_time() / 1_000_000
            self.query = self.query[:-1]
            self.query_times = self.query_times[:len(self.query)]
            self.filter_anim_start = now
            self.refilter()
            return True
        char = chr(event.keyval) if 32 <= event.keyval < 0x110000 else ""
        if char and char.isprintable():
            now = GLib.get_monotonic_time() / 1_000_000
            self.query += char
            self.query_times.append(now)
            self.filter_anim_start = now
            self.refilter(keep_anim=True)
            return True
        return False

    def launcher_relevance(self, item, tokens, query):
        """None when the query misses; otherwise 0 (best) .. 7 (loosest)."""
        if not tokens:
            return 0
        label = item["_label_lower"]
        haystack = item["_haystack"]
        initials = item["_initials"]
        for token in tokens:
            if token in haystack:
                continue
            if (len(token) >= 2 and initials
                    and (token in initials
                         or is_subsequence(token, initials))):
                continue
            return None
        if label == query:
            return 0
        if label.startswith(query):
            return 1
        words = item["_label_words"]
        if all(any(word.startswith(token) for word in words)
               for token in tokens):
            return 2
        if query in label:
            return 3
        if all(token in label for token in tokens):
            return 4
        initials_hit = bool(initials) and (
            query in initials
            or (len(query) >= 2 and is_subsequence(query, initials))
        )
        token_initials_hit = bool(initials) and all(
            len(token) >= 2 and (
                token in initials or is_subsequence(token, initials)
            )
            for token in tokens
        )
        if initials_hit or token_initials_hit:
            return 5
        if all(token in haystack for token in tokens):
            return 6
        return 7

    def refilter_launcher(self, keep_anim=False):
        """Fuzzy-filter apps; favourites first, then frecency, then initials."""
        now = time.time()
        tokens = self.query.lower().split()
        query = self.query.strip().lower()
        ranked = []
        for item in self.menu_items:
            relevance = self.launcher_relevance(item, tokens, query)
            if relevance is None:
                continue
            favorite = item["id"] in self.launcher_favorites
            score = frecency_score(
                self.launcher_launches.get(item["id"]), now
            )
            ranked.append((item, favorite, relevance, score))
        if tokens:
            ranked.sort(key=lambda row: (
                0 if row[1] else 1,
                row[2],
                0.0 if row[1] else -row[3],
                row[0]["_label_lower"],
                row[0]["id"],
            ))
        else:
            ranked.sort(key=lambda row: (
                0 if row[1] else 1,
                0.0 if row[1] else -row[3],
                row[0]["_label_lower"],
                row[0]["id"],
            ))
        self.filtered = [row[0] for row in ranked]
        self.selected = 0 if self.filtered else -1
        self.view_scroll = 0.0
        self.target_scroll = 0.0
        self.highlight_y = None
        self.total_list_height = len(self.filtered) * self.row_height
        self.rows_key = None
        if not keep_anim:
            self.filter_anim_start = GLib.get_monotonic_time() / 1_000_000
        self.queue_draw()

    def toggle_selected_favorite(self):
        if 0 <= self.selected < len(self.filtered):
            self.toggle_favorite(self.filtered[self.selected])

    def toggle_favorite(self, item):
        desktop = item["id"]
        if desktop in self.launcher_favorites:
            self.launcher_favorites.discard(desktop)
        else:
            self.launcher_favorites.add(desktop)
        save_launcher_state(self.launcher_favorites, self.launcher_launches)
        self.refilter(keep_anim=True)
        for index, candidate in enumerate(self.filtered):
            if candidate["id"] == desktop:
                self.selected = index
                break
        else:
            self.selected = 0 if self.filtered else -1
        if self.selected >= 0:
            self.ensure_selected_visible()
        self.highlight_y = None
        self.queue_draw()

    def record_launch(self, item):
        desktop = item["id"]
        previous = self.launcher_launches.get(desktop)
        count = 0
        if isinstance(previous, dict):
            try:
                count = max(0, int(previous.get("count", 0)))
            except (TypeError, ValueError):
                count = 0
        self.launcher_launches[desktop] = {
            "count": min(count + 1, 100000),
            "last": time.time(),
        }
        save_launcher_state(self.launcher_favorites, self.launcher_launches)

    def refilter(self, keep_anim=False):
        if self.launcher:
            self.refilter_launcher(keep_anim=keep_anim)
            return
        tokens = self.query.lower().split()
        if tokens:
            self.filtered = []
            for item in self.menu_items:
                if item["id"] == "-":
                    continue
                haystack = " ".join((
                    item["label"], item["desc"], item["id"],
                    item.get("keywords") or "",
                )).lower()
                if all(token in haystack for token in tokens):
                    self.filtered.append(item)
        else:
            self.filtered = [item for item in self.menu_items if item["id"] != "-"]
        self.selected = 0 if self.filtered else -1
        self.view_scroll = 0.0
        self.target_scroll = 0.0
        self.highlight_y = None
        self.rows_key = None
        if not keep_anim:
            self.filter_anim_start = GLib.get_monotonic_time() / 1_000_000
        self.queue_draw()

    def visible_menu_items(self):
        return self.filtered

    def row_offsets(self):
        """(item, y, height) for the rows as currently filtered."""
        offsets = []
        y = 0.0
        if self.launcher:
            for item in self.filtered:
                offsets.append((item, y, self.row_height))
                y += self.row_height
            self.total_list_height = y
            return offsets
        filtering = bool(self.query)
        for item in self.menu_items:
            if item["id"] == "-":
                if filtering:
                    continue
                offsets.append((item, y, self.heading_height))
                y += self.heading_height
            else:
                if filtering and item not in self.filtered:
                    continue
                offsets.append((item, y, self.row_height))
                y += self.row_height
        self.total_list_height = y
        return offsets

    def ensure_selected_visible(self):
        visible = self.visible_menu_items()
        if not visible:
            return
        target = visible[self.selected]
        y = 0.0
        for item, oy, _oh in self.row_offsets():
            if item is target:
                y = oy
                break
        view_top = self.view_scroll
        view_bottom = self.view_scroll + self.list_height
        if y < view_top + 8:
            self.target_scroll = max(0.0, y - 8)
        elif y + self.row_height > view_bottom - 8:
            self.target_scroll = y + self.row_height - self.list_height + 8
        self.target_scroll = max(0.0, min(self.target_scroll,
                                          max(0.0, self.total_list_height - self.list_height)))

    def row_at(self, y):
        for item, oy, oh in self.row_offsets():
            if item["id"] == "-":
                continue
            screen_y = self.list_top + oy - self.view_scroll
            if screen_y <= y <= screen_y + oh:
                return item
        return None

    def on_click(self, _widget, event):
        if self.spec["mode"] != "menu":
            if event.button != 1:
                return False
            self.quit()
            return True
        if self.launcher and event.button == 3:
            item = self.row_at(event.y)
            if item is not None and item in self.filtered:
                self.selected = self.filtered.index(item)
                self.toggle_favorite(item)
            return True
        if event.button != 1:
            return False
        if self.tabs_mode:
            for index, (tx, ty, tw, th) in enumerate(self.tab_rects):
                if tx <= event.x <= tx + tw and ty <= event.y <= ty + th:
                    self.set_tab(index)
                    return True
        item = self.row_at(event.y)
        if item is not None:
            if self.launcher:
                self.record_launch(item)
            print(item["id"], flush=True)
            self.quit()
        return True

    def on_motion(self, _widget, event):
        if self.spec["mode"] == "menu":
            if self.tabs_mode:
                hover = None
                for index, (tx, ty, tw, th) in enumerate(self.tab_rects):
                    if tx <= event.x <= tx + tw and ty <= event.y <= ty + th:
                        hover = index
                        break
                if hover != self.tab_hover:
                    self.tab_hover = hover
                    self.queue_draw()
                if hover is not None:
                    return False
            item = self.row_at(event.y)
            new_hover = None
            if item is not None and item in self.filtered:
                new_hover = self.filtered.index(item)
            if new_hover != self.hover_row:
                self.hover_row = new_hover
                if new_hover is not None:
                    self.selected = new_hover
                    self.ensure_selected_visible()
                self.queue_draw()
            return False

        hover = None
        for item in self.items:
            if item["type"] != "chart":
                continue
            rect = item.get("rect")
            if not rect:
                continue
            cx, cy, cw, ch = rect
            if cx <= event.x <= cx + cw and cy <= event.y <= cy + ch:
                hover = max(0.0, min(1.0, (event.x - cx - 52) / max(1.0, cw - 72)))
        if hover != self.hover_chart:
            self.hover_chart = hover
            self.queue_draw()
        return False

    def on_scroll(self, _widget, event):
        delta = 0.0
        if event.direction == Gdk.ScrollDirection.UP:
            delta = -1
        elif event.direction == Gdk.ScrollDirection.DOWN:
            delta = 1
        elif event.direction == Gdk.ScrollDirection.SMOOTH:
            delta = event.delta_y
        if self.spec["mode"] == "menu":
            visible = self.filtered
            if visible:
                step = -1 if delta < 0 else 1
                self.selected = (self.selected + step) % len(visible)
                self.ensure_selected_visible()
            return True
        self.scroll = max(0.0, min(self.max_scroll, self.scroll + delta * 48))
        self.queue_draw()
        return True

    # ------------------------------------------------------------ animation ---
    def tick(self):
        now = GLib.get_monotonic_time() / 1_000_000
        if self.intro_start is None:
            self.intro_start = now
        self.current_time = now
        dt = max(0.001, min(0.05, now - self.last_tick))
        self.last_tick = now
        elapsed = now - self.intro_start
        self.intro = ease_out_cubic(elapsed / max(0.01, self.intro_len))
        self.blink = elapsed

        changed = elapsed < self.intro_len + 0.08
        target = self.highlight_target()
        if self.highlight_y is None:
            self.highlight_y = target
            changed = True
        elif abs(self.highlight_y - target) > 0.25:
            self.highlight_y += (target - self.highlight_y) * (1 - math.exp(-dt * 28))
            changed = True
        else:
            self.highlight_y = target

        if self.spec["mode"] == "menu":
            if abs(self.view_scroll - self.target_scroll) > 0.25:
                self.view_scroll += (self.target_scroll - self.view_scroll) * (
                    1 - math.exp(-dt * 26)
                )
                changed = True
            else:
                self.view_scroll = self.target_scroll
            if self.tabs_mode and self.tab_rects:
                tab_target = self.tab_rects[self.tab_index][1]
                if self.tab_indicator_y is None:
                    self.tab_indicator_y = tab_target
                elif abs(self.tab_indicator_y - tab_target) > 0.25:
                    self.tab_indicator_y += (tab_target - self.tab_indicator_y) * (
                        1 - math.exp(-dt * 30)
                    )
                    changed = True
                else:
                    self.tab_indicator_y = tab_target
            if now - self.filter_anim_start < 0.24:
                changed = True
            if self.query:
                latest = self.query_times[-1] if self.query_times else 0.0
                if now - latest < max(TYPE_ANIM, CARET_HOLD):
                    changed = True
                blink_state = int(now * 2.4) % 2
                if blink_state != self.blink_state:
                    self.blink_state = blink_state
                    changed = True

        if changed:
            self.queue_draw()
        if not self.closing and (self.spec["mode"] == "menu" or elapsed < 1.2):
            GLib.timeout_add(16, self.tick)
        return False

    def highlight_target(self):
        if self.spec["mode"] != "menu" or self.selected < 0:
            return 0.0
        visible = self.filtered
        if self.selected >= len(visible):
            return 0.0
        target = visible[self.selected]
        for item, oy, _oh in self.row_offsets():
            if item is target:
                return oy
        return 0.0

    def quit(self):
        if self.closing:
            return
        self.closing = True
        Gtk.main_quit()

    # --------------------------------------------------------------- render ---
    def on_draw(self, _widget, cr):
        width, height = self.get_size()
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        intro = getattr(self, "intro", 0.0)
        if self.spec["mode"] == "menu":
            self.draw_menu(cr, width, height, intro)
        else:
            self.draw_info(cr, width, height, intro)
        return False

    def draw_card(self, cr, x, y, width, height, intro=1.0, glow=0.10):
        # soft shadow
        for step in range(10, 0, -1):
            rounded_path(cr, x - step * 0.34, y + step * 0.58,
                         width + step * 0.68, height + step * 0.82, RADIUS + step * 0.3)
            cr.set_source_rgba(0, 0, 0, 0.032)
            cr.fill()
        # body
        grad = cairo.LinearGradient(x, y, x, y + height)
        grad.add_color_stop_rgb(0, *BASE_TOP)
        grad.add_color_stop_rgb(1, *BASE_BOTTOM)
        rounded_path(cr, x, y, width, height, RADIUS)
        cr.set_source(grad)
        cr.fill()
        # top-left neon bloom (kept subtle: this is a surface, not a poster)
        bloom = cairo.RadialGradient(x + width * 0.14, y - height * 0.08, 4,
                                     x + width * 0.14, y - height * 0.08,
                                     width * 0.72)
        bloom.add_color_stop_rgba(0, *rgba(PINK, 0.075 * glow / 0.10))
        bloom.add_color_stop_rgba(0.42, *rgba(ORCHID, 0.024))
        bloom.add_color_stop_rgba(1, *rgba(BASE_TOP, 0))
        rounded_path(cr, x, y, width, height, RADIUS)
        cr.set_source(bloom)
        cr.fill()
        # gradient border + restrained glow
        border = cairo.LinearGradient(x, y, x + width, y + height)
        border.add_color_stop_rgba(0, *rgba(PINK, 0.48))
        border.add_color_stop_rgba(0.5, *rgba(ORCHID, 0.26))
        border.add_color_stop_rgba(1, *rgba(PEACH, 0.34))
        for width_scale, alpha in ((4.0, 0.025), (2.0, 0.055), (1.0, 1.0)):
            rounded_path(cr, x, y, width, height, RADIUS)
            cr.set_line_width(width_scale)
            if alpha < 1.0:
                cr.set_source_rgba(*rgba((1, 1, 1), alpha))
            else:
                cr.set_source(border)
            cr.stroke()
        # top inner highlight
        cr.save()
        rounded_path(cr, x + 1.5, y + 1.5, width - 3, height - 3, RADIUS - 1)
        cr.clip()
        shine = cairo.LinearGradient(x, y, x + width * 0.65, y)
        shine.add_color_stop_rgba(0, *rgba(TEXT, 0.075))
        shine.add_color_stop_rgba(1, *rgba(TEXT, 0))
        cr.set_source(shine)
        cr.rectangle(x, y, width, 2.0)
        cr.fill()
        cr.restore()

    def build_card_surface(self, width, height):
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(width), int(height))
        cr = cairo.Context(surface)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        self.draw_card(cr, SHADOW, SHADOW, width - SHADOW * 2,
                       height - SHADOW * 2, 1.0, glow=0.13)
        return surface

    def header(self, cr, x, y, width, icon, title, subtitle, accent=PINK):
        # icon chip
        chip = 36.0
        rounded_path(cr, x, y, chip, chip, 11)
        chip_grad = cairo.LinearGradient(x, y, x + chip, y + chip)
        chip_grad.add_color_stop_rgba(0, *rgba(PINK, 0.18))
        chip_grad.add_color_stop_rgba(1, *rgba(ORCHID, 0.10))
        cr.set_source(chip_grad)
        cr.fill()
        rounded_path(cr, x, y, chip, chip, 11)
        cr.set_line_width(1)
        cr.set_source_rgba(*rgba(accent, 0.30))
        cr.stroke()
        if icon:
            layout = self.icon_layout(icon, size=16.5, color=TEXT_HEX)
            iw, ih = layout.get_pixel_size()
            cr.move_to(x + (chip - iw) / 2, y + (chip - ih) / 2)
            PangoCairo.show_layout(cr, layout)
        title_layout = self.make_layout(
            f'<span foreground="{TEXT_HEX}" weight="bold">{escape(title)}</span>',
            size=20.5,
        )
        cr.move_to(x + chip + 13, y + 5)
        PangoCairo.show_layout(cr, title_layout)
        if subtitle:
            sub = self.make_layout(
                f'<span foreground="{MUTED_HEX}" weight="semibold">{escape(subtitle)}</span>',
                size=10.0,
            )
            sw, sh = sub.get_pixel_size()
            cr.move_to(x + width - sw, y + chip - sh - 3)
            PangoCairo.show_layout(cr, sub)

    def divider(self, cr, x, y, width):
        cr.set_source_rgba(*rgba(TEXT, 0.055))
        cr.rectangle(x, y, width, 1)
        cr.fill()
        grad = cairo.LinearGradient(x, y, x + min(width, 180), y)
        grad.add_color_stop_rgba(0, *rgba(PINK, 0.55))
        grad.add_color_stop_rgba(0.55, *rgba(ORCHID, 0.28))
        grad.add_color_stop_rgba(1, *rgba(PEACH, 0.0))
        cr.set_source(grad)
        cr.rectangle(x, y, min(width, 180), 1)
        cr.fill()

    def footer(self, cr, x, y, width, hints, right):
        self.divider(cr, x, y - 12, width)
        cx = x
        for key, label in hints:
            key_layout = self.make_layout(
                key, size=9.0, family=MONO_FONT, weight="bold", color=TEXT_HEX
            )
            kw, kh = key_layout.get_pixel_size()
            kw = max(kw + 12, 24)
            rounded_path(cr, cx, y - 1, kw, 20, 6)
            cr.set_source_rgba(*rgba(TEXT, 0.055))
            cr.fill()
            rounded_path(cr, cx, y - 1, kw, 20, 6)
            cr.set_line_width(1)
            cr.set_source_rgba(*rgba(TEXT, 0.11))
            cr.stroke()
            cr.move_to(cx + 6, y + 3)
            PangoCairo.show_layout(cr, key_layout)
            cx += kw + 6
            lab = self.make_layout(
                f'<span foreground="{MUTED_HEX}" weight="semibold">{escape(label)}</span>',
                size=10.5,
            )
            lw, lh = lab.get_pixel_size()
            cr.move_to(cx, y + 2)
            PangoCairo.show_layout(cr, lab)
            cx += lw + 18
        if right:
            rl = self.make_layout(
                f'<span foreground="{DIM_HEX}" weight="semibold">{escape(right)}</span>',
                size=9.5,
            )
            rw, rh = rl.get_pixel_size()
            cr.move_to(x + width - rw, y + 3)
            PangoCairo.show_layout(cr, rl)

    # ------------------------------------------------------------- info draw ---
    def draw_info(self, cr, width, height, intro):
        intro_alpha = ease_out_cubic(intro)
        scale = lerp(0.988, 1.0, intro_alpha)
        offset_y = lerp(10.0, 0.0, intro_alpha)

        if self.card_surface is None or self.card_dims != (width, height):
            self.card_surface = self.build_card_surface(width, height)
            self.card_dims = (width, height)
        cr.save()
        cr.translate(self.total_width / 2, self.total_height / 2)
        cr.scale(scale, scale)
        cr.translate(-self.total_width / 2, -self.total_height / 2 + offset_y)
        cr.set_source_surface(self.card_surface, 0, 0)
        cr.paint_with_alpha(intro_alpha)

        card_x, card_y = SHADOW, SHADOW
        card_w = width - SHADOW * 2
        x = card_x + PAD
        y = card_y + PAD
        content_w = card_w - PAD * 2
        self.header(cr, x, y, content_w, self.spec.get("icon", ""),
                    self.spec["title"], self.spec.get("subtitle", ""))
        head_bottom = y + 42
        self.divider(cr, x, head_bottom, content_w)

        # content viewport
        cr.save()
        cr.rectangle(x, self.content_top, content_w, self.content_height)
        cr.clip()
        draw_y = self.content_top - self.scroll
        for index, item in enumerate(self.items):
            local = max(0.0, min(1.0, (intro - index * 0.015) / 0.8))
            item_alpha = ease_out_cubic(local)
            slide = lerp(8.0, 0.0, item_alpha)
            if item["type"] == "line":
                layout = self.layouts.get(id(item))
                if layout is not None:
                    if item_alpha < 0.999:
                        cr.save()
                        cr.rectangle(x, draw_y, content_w, item["height"])
                        cr.clip()
                        cr.push_group()
                        cr.set_source_rgb(*TEXT)
                        cr.move_to(x, draw_y + slide)
                        PangoCairo.show_layout(cr, layout)
                        cr.pop_group_to_source()
                        cr.paint_with_alpha(item_alpha)
                        cr.restore()
                    else:
                        cr.set_source_rgb(*TEXT)
                        cr.move_to(x, draw_y)
                        PangoCairo.show_layout(cr, layout)
                draw_y += item["height"]
            else:
                rect = (x, draw_y + slide, content_w, 210)
                item["rect"] = rect
                cr.save()
                if item_alpha < 0.999:
                    cr.push_group()
                    self.chart(cr, rect[0], rect[1], rect[2], 210,
                               progress=ease_out_cubic(min(1.0, intro * 1.6)))
                    cr.pop_group_to_source()
                    cr.paint_with_alpha(item_alpha)
                else:
                    self.chart(cr, rect[0], rect[1], rect[2], 210,
                               progress=ease_out_cubic(min(1.0, intro * 1.6)))
                cr.restore()
                draw_y += item["height"]

        # scroll hint
        if self.max_scroll > 1:
            track_y = self.content_top + 4
            track_h = self.content_height - 8
            ratio = self.content_height / (self.content_height + self.max_scroll)
            thumb_h = max(28, track_h * ratio)
            thumb_y = track_y + (track_h - thumb_h) * (self.scroll / self.max_scroll)
            rounded_path(cr, x + content_w + 6, thumb_y, 3, thumb_h, 2)
            cr.set_source_rgba(*rgba(TEXT, 0.14))
            cr.fill()
        cr.restore()

        self.footer(
            cr, x, self.footer_top, content_w,
            [("esc", "close"), ("↑↓", "scroll"), ("click", "dismiss")],
            "neon dusk",
        )
        cr.restore()

    def chart(self, cr, x, y, width, height, progress=1.0):
        spec = self.spec.get("chart")
        body_h = height
        rounded_path(cr, x, y, width, body_h, 16)
        cr.set_source_rgba(*rgba((0, 0, 0), 0.20))
        cr.fill()
        rounded_path(cr, x, y, width, body_h, 16)
        cr.set_line_width(1)
        cr.set_source_rgba(*rgba(ORCHID, 0.16))
        cr.stroke()

        values = []
        color = PINK
        label = "LAST 2 MINUTES"
        if spec:
            values = spec.get("values", [])
            color = spec.get("color", PINK)
            label = spec.get("label", label)
        chart_pad = 18
        top_bar = 34
        inner_x = x + 52
        inner_y = y + top_bar + 8
        inner_w = width - 52 - 20
        inner_h = body_h - top_bar - 46

        # header row
        cr.move_to(x + chart_pad, y + 11)
        head = self.make_layout(
            f'<span foreground="{MUTED_HEX}" size="small">{escape(label)}</span>',
            size=10.0,
        )
        PangoCairo.show_layout(cr, head)

        if len(values) < 2:
            msg = self.make_layout(
                f'<span foreground="{MUTED_HEX}">collecting the last two minutes…</span>',
                size=11.0,
            )
            mw, mh = msg.get_pixel_size()
            cr.move_to(x + (width - mw) / 2, y + body_h / 2 - mh / 2)
            PangoCairo.show_layout(cr, msg)
            # shimmer scanline
            sweep = (self.blink * 0.35) % 1.0
            cr.set_source_rgba(*rgba(color, 0.06))
            cr.rectangle(x + sweep * width, y, 30, body_h)
            cr.fill()
            return

        lo = min(values)
        hi = max(values)
        if hi - lo < 8:
            mid = (hi + lo) / 2
            lo = max(0.0, mid - 4)
            hi = min(100.0, mid + 4)
        pad = max(2.0, (hi - lo) * 0.18)
        lo = max(0.0, lo - pad)
        hi = min(100.0, hi + pad)
        if hi <= lo:
            hi = lo + 1

        def xpos(i):
            return inner_x + (i / (len(values) - 1)) * inner_w

        def ypos(v):
            return inner_y + (hi - v) / (hi - lo) * inner_h

        # grid + y labels
        for frac in (0.0, 0.5, 1.0):
            value = hi - frac * (hi - lo)
            gy = inner_y + frac * inner_h
            cr.set_source_rgba(*rgba(TEXT, 0.055))
            cr.set_line_width(1)
            cr.move_to(inner_x, gy + 0.5)
            cr.line_to(inner_x + inner_w, gy + 0.5)
            cr.stroke()
            gl = self.make_layout(
                f'<span foreground="{DIM_HEX}">{round(value)}%</span>', size=9.0,
                family=MONO_FONT, weight="bold",
            )
            gw, gh = gl.get_pixel_size()
            cr.move_to(inner_x - gw - 10, gy - gh / 2)
            PangoCairo.show_layout(cr, gl)

        # line geometry (smoothed)
        points = [(xpos(i), ypos(v)) for i, v in enumerate(values)]
        cr.save()
        cr.rectangle(inner_x, inner_y - 8,
                     inner_w * progress + 2, inner_h + 20)
        cr.clip()

        # area fill
        area = cairo.LinearGradient(0, inner_y, 0, inner_y + inner_h)
        area.add_color_stop_rgba(0, *rgba(color, 0.34))
        area.add_color_stop_rgba(1, *rgba(color, 0.02))
        cr.move_to(points[0][0], inner_y + inner_h)
        cr.line_to(points[0][0], points[0][1])
        self.append_smooth(cr, points)
        cr.line_to(points[-1][0], inner_y + inner_h)
        cr.close_path()
        cr.set_source(area)
        cr.fill()

        # glow + main line
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.move_to(*points[0])
        self.append_smooth(cr, points)
        cr.set_source_rgba(*rgba(color, 0.16))
        cr.set_line_width(8)
        cr.stroke()
        cr.move_to(*points[0])
        self.append_smooth(cr, points)
        line_grad = cairo.LinearGradient(inner_x, 0, inner_x + inner_w, 0)
        line_grad.add_color_stop_rgba(0, *rgba(color, 0.55))
        line_grad.add_color_stop_rgba(0.6, *rgba(color, 1.0))
        line_grad.add_color_stop_rgba(1, *rgba((1, 0.92, 0.97), 1.0))
        cr.set_source(line_grad)
        cr.set_line_width(2.4)
        cr.stroke()
        cr.restore()

        # endpoint
        ex, ey = points[-1]
        pulse = 0.5 + 0.5 * math.sin(self.blink * 3.2)
        cr.set_source_rgba(*rgba(color, 0.18 + 0.10 * pulse))
        cr.arc(ex, ey, 8 + pulse * 2.5, 0, 2 * math.pi)
        cr.fill()
        cr.set_source_rgba(*rgba(color, 1.0))
        cr.arc(ex, ey, 3.4, 0, 2 * math.pi)
        cr.fill()
        cr.set_source_rgba(*rgba((1, 1, 1), 0.9))
        cr.arc(ex, ey, 1.4, 0, 2 * math.pi)
        cr.fill()

        # hover crosshair
        if self.hover_chart is not None and progress > 0.95:
            index = round(self.hover_chart * (len(values) - 1))
            index = max(0, min(len(values) - 1, index))
            hx, hy = points[index]
            cr.set_source_rgba(*rgba(TEXT, 0.22))
            cr.set_line_width(1)
            cr.move_to(hx + 0.5, inner_y)
            cr.line_to(hx + 0.5, inner_y + inner_h)
            cr.stroke()
            cr.set_source_rgba(*rgba(TEXT, 1.0))
            cr.arc(hx, hy, 3.0, 0, 2 * math.pi)
            cr.fill()
            seconds = (len(values) - 1 - index) * 3
            tag = f"{values[index]}%  ·  {seconds}s ago" if seconds else f"{values[index]}%  ·  now"
            tl = self.make_layout(
                f'<span foreground="{BASE_HEX}" weight="bold">{escape(tag)}</span>',
                size=9.5, family=MONO_FONT,
            )
            tw, th = tl.get_pixel_size()
            tx = min(max(inner_x, hx - tw / 2 - 7), inner_x + inner_w - tw - 14)
            ty = inner_y + 4
            rounded_path(cr, tx, ty, tw + 14, th + 8, 7)
            cr.set_source_rgba(*rgba(color, 0.95))
            cr.fill()
            cr.move_to(tx + 7, ty + 4)
            PangoCairo.show_layout(cr, tl)

        # x labels
        first = self.make_layout(f'<span foreground="{DIM_HEX}">2 min ago</span>',
                                 size=9.0, family=MONO_FONT, weight="bold")
        last = self.make_layout(f'<span foreground="{DIM_HEX}">now</span>',
                                size=9.0, family=MONO_FONT, weight="bold")
        fw, fh = first.get_pixel_size()
        lw, lh = last.get_pixel_size()
        cr.move_to(inner_x, inner_y + inner_h + 12)
        PangoCairo.show_layout(cr, first)
        cr.move_to(inner_x + inner_w - lw, inner_y + inner_h + 12)
        PangoCairo.show_layout(cr, last)

        # stats
        if spec:
            current = values[-1]
            average = round(sum(values) / len(values))
            peak = max(values)
            low = min(values)
            delta = current - values[0]
            if delta > 1:
                trend_color, arrow = LIME, "▲"
            elif delta < -1:
                trend_color, arrow = ROSE, "▼"
            else:
                trend_color, arrow = MUTED, "◆"
            stats = [
                (f"{arrow} {delta:+d}%", trend_color),
                (f"now {current}%", TEXT),
                (f"avg {average}%", MUTED),
                (f"peak {peak}%", MUTED),
                (f"low {low}%", MUTED),
            ]
            right_x = x + width - chart_pad
            for text, stat_color in reversed(stats):
                layout = self.make_layout(
                    f'<span foreground="#{int(stat_color[0]*255):02x}'
                    f'{int(stat_color[1]*255):02x}{int(stat_color[2]*255):02x}">'
                    f'{escape(text)}</span>',
                    size=9.5, family=MONO_FONT, weight="bold",
                )
                sw, sh = layout.get_pixel_size()
                right_x -= sw
                cr.move_to(right_x, y + 11)
                PangoCairo.show_layout(cr, layout)
                right_x -= 12

    def append_smooth(self, cr, points):
        """Append a Catmull-Rom spline; the path is expected at points[0]."""
        if len(points) < 2:
            return
        for i in range(len(points) - 1):
            p0 = points[i - 1] if i > 0 else points[i]
            p1 = points[i]
            p2 = points[i + 1]
            p3 = points[i + 2] if i + 2 < len(points) else p2
            c1x = p1[0] + (p2[0] - p0[0]) / 6.0
            c1y = p1[1] + (p2[1] - p0[1]) / 6.0
            c2x = p2[0] - (p3[0] - p1[0]) / 6.0
            c2y = p2[1] - (p3[1] - p1[1]) / 6.0
            cr.curve_to(c1x, c1y, c2x, c2y, p2[0], p2[1])

    # ------------------------------------------------------------- menu draw ---
    def draw_menu(self, cr, width, height, intro):
        now = self.current_time
        alpha = ease_out_cubic(intro)
        scale = lerp(0.972, 1.0, alpha)
        offset_y = lerp(10.0, 0.0, alpha)
        tabs = self.tabs_mode

        if self.card_surface is None or self.card_dims != (width, height):
            self.card_surface = self.build_card_surface(width, height)
            self.card_dims = (width, height)

        use_group = alpha < 0.999
        cr.save()
        cr.translate(self.total_width / 2, self.total_height / 2)
        cr.scale(scale, scale)
        cr.translate(-self.total_width / 2, -self.total_height / 2 + offset_y)
        if use_group:
            cr.push_group()
        cr.set_source_surface(self.card_surface, 0, 0)
        cr.paint()

        card_x, card_y = SHADOW, SHADOW
        card_w = width - SHADOW * 2
        full_x = card_x + PAD
        full_y = card_y + PAD
        full_w = card_w - PAD * 2
        self.header(cr, full_x, full_y, full_w,
                    self.spec.get("icon", ""), self.spec["title"],
                    self.spec.get("subtitle", ""))

        if tabs:
            self.draw_tab_sidebar(cr, self.sidebar_x, self.sidebar_top, intro)
            x = self.sidebar_x + self.sidebar_w + self.sidebar_gap
            content_w = full_w - self.sidebar_w - self.sidebar_gap
            search_y = self.sidebar_top
        else:
            x = full_x
            content_w = full_w
            search_y = full_y + 52

        self.draw_search(cr, x, search_y, content_w, tabs)
        self.draw_rows_viewport(cr, x, content_w, now)

        if self.launcher:
            hints = [("↑↓", "move"), ("⏎", "launch"), ("ctrl p", "pin"),
                     ("esc", "close")]
        elif tabs:
            hints = [("↑↓", "move"), ("tab", "tabs"), ("⏎", "select"),
                     ("esc", "close")]
        else:
            hints = [("↑↓", "move"), ("⏎", "select"), ("esc", "close")]
        self.footer(cr, full_x, self.footer_top, full_w, hints,
                    f"neon dusk · {RELEASE['RELEASE_VERSION']}")

        if use_group:
            cr.pop_group_to_source()
            cr.paint_with_alpha(alpha)
        cr.restore()

    def draw_search(self, cr, x, y, width, tabs):
        now = self.current_time
        latest = self.query_times[-1] if self.query_times else 0.0
        typing_age = now - latest if self.query else 1.0
        pulse = 1.0 - clamp01(typing_age / 0.42)

        rounded_path(cr, x, y, width, 34, 11)
        cr.set_source_rgba(*rgba(TEXT, 0.038))
        cr.fill()
        if pulse > 0.0:
            # soft accent bloom around the field while keys are landing
            rounded_path(cr, x, y, width, 34, 11)
            cr.set_line_width(2.0 + 2.5 * pulse)
            cr.set_source_rgba(*rgba(PINK, 0.17 * pulse))
            cr.stroke()
        rounded_path(cr, x, y, width, 34, 11)
        cr.set_line_width(1)
        cr.set_source_rgba(*rgba(PINK if self.query else TEXT,
                                 0.46 if self.query else 0.09))
        cr.stroke()
        mag = self.icon_layout("󰍉", size=14.0,
                               color=PINK_HI_HEX if pulse > 0.02 else MUTED_HEX)
        cr.move_to(x + 12, y + 6)
        PangoCairo.show_layout(cr, mag)
        cr.save()
        cr.rectangle(x + 36, y, max(1.0, width - 48), 34)
        cr.clip()
        if self.query:
            cursor_x = x + 40
            base_y = y + 5.0
            newest = None
            for index, char in enumerate(self.query):
                stamp = self.query_times[index] if index < len(self.query_times) else 0.0
                local = clamp01((now - stamp) / TYPE_ANIM)
                glyph = self.make_layout(
                    escape(char), size=13.5, weight="bold", color=TEXT_HEX
                )
                cw, _ch = glyph.get_pixel_size()
                if local < 1.0:
                    # New letter slides in from the right edge of its own cell,
                    # clipped so it visibly emerges from the side, tinted hot
                    # pink and settling into the text colour.
                    ease = ease_out_cubic(clamp01(local * 1.04))
                    dx = 19.0 * (1.0 - ease)
                    cr.save()
                    cr.rectangle(cursor_x - 1.0, y + 2.0, cw + 2.0, 30.0)
                    cr.clip()
                    cr.move_to(cursor_x + dx, base_y)
                    PangoCairo.show_layout(
                        cr,
                        self.make_layout(escape(char), size=13.5, weight="bold",
                                         color=PINK_HI_HEX),
                    )
                    if local > 0.22:
                        cr.move_to(cursor_x + dx, base_y)
                        cr.push_group()
                        PangoCairo.show_layout(cr, glyph)
                        cr.pop_group_to_source()
                        cr.paint_with_alpha(clamp01((local - 0.22) / 0.50))
                    cr.restore()
                    newest = (cursor_x, cw, local)
                else:
                    cr.move_to(cursor_x, base_y)
                    PangoCairo.show_layout(cr, glyph)
                cursor_x += cw + 1.0
            if newest is not None:
                nx, cw, local = newest
                fade = 1.0 - local
                cx = nx + cw / 2
                # expanding underline pulse under the freshest character
                ease = ease_out_cubic(clamp01(local * 1.6))
                pulse_w = max(3.0, cw * (0.45 + 0.75 * ease))
                rounded_path(cr, cx - pulse_w / 2, y + 29.0, pulse_w, 2.0, 1.0)
                cr.set_source_rgba(*rgba(PINK, 0.80 * fade * fade))
                cr.fill()
                # little streak at the right edge of the cell as it enters
                cr.set_source_rgba(*rgba(PINK_HI, 0.55 * fade * fade))
                cr.rectangle(nx + cw + 0.5, y + 8.5, 1.6, 12.0)
                cr.fill()
                cr.set_source_rgba(*rgba(PINK, 0.9 * fade))
                cr.arc(cx, y + 30.0, 1.3 + 1.9 * (1.0 - fade), 0, math.tau)
                cr.fill()
            caret_on = typing_age < CARET_HOLD or self.blink_state == 0
            if caret_on:
                glow = 1.0 - clamp01(typing_age / 0.36)
                if glow > 0.01:
                    cr.set_source_rgba(*rgba(PINK, 0.26 * glow))
                    cr.rectangle(cursor_x - 1.5, y + 7, 7, 20)
                    cr.fill()
                cr.set_source_rgba(*rgba(PINK, 0.95))
                cr.rectangle(cursor_x + 1, y + 8, 2, 18)
                cr.fill()
        else:
            hint_text = (
                "Search apps…" if self.launcher
                else ("Search this tab…" if tabs else "Type to filter…")
            )
            hint = self.make_layout(
                hint_text,
                size=12.0, weight="medium", color=MUTED_LO_HEX,
            )
            cr.move_to(x + 40, y + 7.5)
            PangoCairo.show_layout(cr, hint)
        cr.restore()

    def draw_rows_viewport(self, cr, x, width, now):
        visible = self.filtered
        rows_h = self.row_height

        # selected-row highlight sits beneath the cached row art
        if visible and 0 <= self.selected < len(visible) and self.highlight_y is not None:
            hy = self.list_top + self.highlight_y - self.view_scroll
            if hy + rows_h > self.list_top - 2 and hy < self.list_top + self.list_height + 2:
                self.draw_highlight(cr, x, hy, width, rows_h)

        if not self.launcher and (
            self.rows_key != self.rows_identity(width) or self.rows_surface is None
        ):
            self.rows_surface = self.render_rows_surface(x, width)
            self.rows_key = self.rows_identity(width)

        start = max(self.filter_anim_start, self.tab_anim_start)
        local = clamp01((now - start) / 0.18)
        row_ease = ease_out_cubic(local)
        row_alpha = row_ease if local < 1.0 else 1.0
        row_dy = (1.0 - row_ease) * 6.0 if local < 1.0 else 0.0

        cr.save()
        cr.rectangle(x, self.list_top, width, self.list_height)
        cr.clip()
        if self.launcher:
            # Launchers can hold 100+ apps: paint only the visible rows from
            # cached Pango layouts and pixbufs instead of one huge surface.
            if visible:
                if row_alpha < 0.999:
                    cr.push_group()
                first = max(0, int(self.view_scroll // self.row_height) - 1)
                for index in range(first, len(visible)):
                    oy = index * self.row_height
                    sy = self.list_top + oy - self.view_scroll + row_dy
                    if sy > self.list_top + self.list_height:
                        break
                    if sy + self.row_height < self.list_top:
                        continue
                    self.paint_row(cr, x, sy + 4, width, visible[index])
                if row_alpha < 0.999:
                    cr.pop_group_to_source()
                    cr.paint_with_alpha(row_alpha)
        elif visible and self.rows_surface is not None:
            cr.set_source_surface(
                self.rows_surface,
                x,
                self.list_top - self.view_scroll + row_dy,
            )
            if row_alpha < 0.999:
                cr.paint_with_alpha(row_alpha)
            else:
                cr.paint()
        cr.restore()

        if not visible:
            empty = self.make_layout(
                "No apps match" if self.launcher else "Nothing matches",
                size=13.0, weight="bold", color=MUTED_HI_HEX,
            )
            ew, eh = empty.get_pixel_size()
            cr.move_to(x + (width - ew) / 2,
                       self.list_top + self.list_height / 2 - 20)
            PangoCairo.show_layout(cr, empty)
            sub = self.make_layout(
                "try another search" if self.launcher
                else "try a shorter word or switch tabs",
                size=10.5, weight="medium", color=MUTED_LO2_HEX,
            )
            sw, _sh = sub.get_pixel_size()
            cr.move_to(x + (width - sw) / 2,
                       self.list_top + self.list_height / 2 + 1)
            PangoCairo.show_layout(cr, sub)

    def rows_identity(self, width):
        return (
            self.tab_index if self.tabs_mode else -1,
            self.query,
            int(round(width)),
        )

    def draw_highlight(self, cr, x, y, width, height):
        hgrad = cairo.LinearGradient(x, y, x + width, y)
        hgrad.add_color_stop_rgba(0, *rgba(PINK, 0.17))
        hgrad.add_color_stop_rgba(0.52, *rgba(ORCHID, 0.105))
        hgrad.add_color_stop_rgba(1, *rgba(PEACH, 0.035))
        rounded_path(cr, x, y + 2, width, height - 4, 13)
        cr.set_source(hgrad)
        cr.fill()
        rounded_path(cr, x, y + 2, width, height - 4, 13)
        cr.set_line_width(1)
        cr.set_source_rgba(*rgba(PINK, 0.24))
        cr.stroke()
        cr.save()
        rounded_path(cr, x, y + 2, width, height - 4, 13)
        cr.clip()
        bar = cairo.LinearGradient(x, y, x, y + height)
        bar.add_color_stop_rgb(0, *PINK)
        bar.add_color_stop_rgb(1, *ORCHID)
        cr.set_source(bar)
        cr.rectangle(x, y + 2, 3, height - 4)
        cr.fill()
        cr.restore()

    def render_rows_surface(self, x, width):
        offsets = self.row_offsets()
        height = max(1, int(math.ceil(max(1.0, self.total_list_height))))
        surface = cairo.ImageSurface(
            cairo.FORMAT_ARGB32, max(1, int(math.ceil(width))), height
        )
        cr = cairo.Context(surface)
        cr.translate(-x, 0)
        for item, oy, oh in offsets:
            if item["id"] == "-":
                label = self.make_layout(
                    f'<span foreground="{MUTED_MID_HEX}" weight="bold">'
                    f'{escape(item["label"])}</span>',
                    size=9.2,
                )
                lw, _lh = label.get_pixel_size()
                cr.move_to(x + 6, oy + 10)
                PangoCairo.show_layout(cr, label)
                cr.set_source_rgba(*rgba(TEXT, 0.055))
                cr.rectangle(x + lw + 18, oy + 16, max(1.0, width - lw - 30), 1)
                cr.fill()
                continue
            self.paint_row(cr, x, oy + 4, width, item)
        return surface

    def launcher_pixbuf(self, item):
        key = item["id"]
        if key in self.launcher_icons:
            return self.launcher_icons[key]
        pb = None
        icon = item.get("gio_icon")
        try:
            if isinstance(icon, Gio.EmblemedIcon):
                icon = icon.get_icon()
            if isinstance(icon, Gio.ThemedIcon):
                theme = Gtk.IconTheme.get_default()
                for name in icon.get_names():
                    try:
                        pb = theme.load_icon(
                            name, 32, Gtk.IconLookupFlags.FORCE_SIZE
                        )
                    except GLib.Error:
                        pb = None
                    if pb is not None:
                        break
            elif isinstance(icon, Gio.FileIcon):
                path = icon.get_file().get_path()
                if path and os.path.exists(path):
                    pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(
                        path, 32, 32, True
                    )
        except Exception:
            pb = None
        if pb is None:
            try:
                pb = Gtk.IconTheme.get_default().load_icon(
                    "application-x-executable", 32,
                    Gtk.IconLookupFlags.FORCE_SIZE,
                )
            except Exception:
                pb = None
        self.launcher_icons[key] = pb
        return pb

    def paint_row(self, cr, x, y, width, item):
        row_x = x + 10
        icon = item["icon"] or ""
        if self.launcher:
            rounded_path(cr, row_x, y + 8, 32, 32, 10)
            cr.set_source_rgba(*rgba(TEXT, 0.04))
            cr.fill()
            rounded_path(cr, row_x, y + 8, 32, 32, 10)
            cr.set_line_width(1)
            cr.set_source_rgba(*rgba(TEXT, 0.065))
            cr.stroke()
            pb = self.launcher_pixbuf(item)
            if pb is not None:
                pw, ph = pb.get_width(), pb.get_height()
                px = row_x + (32 - pw) / 2
                py = y + 8 + (32 - ph) / 2
                cr.save()
                rounded_path(cr, row_x + 1, y + 9, 30, 30, 9)
                cr.clip()
                Gdk.cairo_set_source_pixbuf(cr, pb, px, py)
                cr.rectangle(px, py, pw, ph)
                cr.fill()
                cr.restore()
            else:
                il = self.icon_layout("󰣆", size=15.0, color=ICON_HEX)
                iw, ih = il.get_pixel_size()
                cr.move_to(row_x + (32 - iw) / 2, y + 8 + (32 - ih) / 2)
                PangoCairo.show_layout(cr, il)
            label_x = row_x + 47
        else:
            if icon:
                rounded_path(cr, row_x, y + 8, 32, 32, 10)
                cr.set_source_rgba(*rgba(TEXT, 0.035))
                cr.fill()
                rounded_path(cr, row_x, y + 8, 32, 32, 10)
                cr.set_line_width(1)
                cr.set_source_rgba(*rgba(TEXT, 0.06))
                cr.stroke()
                il = self.icon_layout(icon, size=15.0, color=ICON_HEX)
                iw, ih = il.get_pixel_size()
                cr.move_to(row_x + (32 - iw) / 2, y + 8 + (32 - ih) / 2)
                PangoCairo.show_layout(cr, il)
            label_x = row_x + (47 if icon else 8)
        avail = max(60.0, width - (label_x - x) - 112)
        label = self.make_layout(
            f'<span foreground="{TEXT_HEX}" weight="bold">{escape(item["label"])}</span>',
            size=12.8,
            width=avail,
            ellipsize=True,
        )
        cr.move_to(label_x, y + 5)
        PangoCairo.show_layout(cr, label)
        if item["desc"]:
            desc = self.make_layout(
                f'<span foreground="{MUTED_LO3_HEX}" weight="medium">'
                f'{escape(item["desc"])}</span>',
                size=9.8,
                width=avail,
                ellipsize=True,
            )
            cr.move_to(label_x, y + 27)
            PangoCairo.show_layout(cr, desc)
        if self.launcher and item["id"] in self.launcher_favorites:
            self.pin_chip(cr, x + width - 8, y + 16)
        elif item["value"]:
            self.value_chip(cr, x + width - 8, y + 16, item["value"])

    def pin_chip(self, cr, right_x, y):
        layout = self.make_layout(
            f'<span foreground="{YELLOW_HEX}" weight="bold">PINNED</span>',
            size=8.4, family=MONO_FONT,
        )
        tw, th = layout.get_pixel_size()
        chip_w = tw + 18
        chip_x = right_x - chip_w
        rounded_path(cr, chip_x, y, chip_w, 20, 6)
        cr.set_source_rgba(*rgba(YELLOW, 0.10))
        cr.fill()
        rounded_path(cr, chip_x, y, chip_w, 20, 6)
        cr.set_line_width(1)
        cr.set_source_rgba(*rgba(YELLOW, 0.28))
        cr.stroke()
        cr.set_source_rgba(*rgba(YELLOW, 0.95))
        cr.arc(chip_x + 9, y + 10, 2.2, 0, math.tau)
        cr.fill()
        cr.move_to(chip_x + 14, y + (20 - th) / 2)
        PangoCairo.show_layout(cr, layout)

    def draw_tab_sidebar(self, cr, x, y, intro):
        count = len(self.tabs)
        panel_h = count * (self.tab_h + self.tab_gap) - self.tab_gap
        rounded_path(cr, x - 6, y - 8, self.sidebar_w + 12, panel_h + 16, 16)
        panel_grad = cairo.LinearGradient(x, y - 8, x, y + panel_h + 8)
        panel_grad.add_color_stop_rgba(0, *rgba(TEXT, 0.034))
        panel_grad.add_color_stop_rgba(1, *rgba(TEXT, 0.014))
        cr.set_source(panel_grad)
        cr.fill()
        rounded_path(cr, x - 6, y - 8, self.sidebar_w + 12, panel_h + 16, 16)
        cr.set_line_width(1)
        cr.set_source_rgba(*rgba(TEXT, 0.055))
        cr.stroke()

        active_ty = self.tab_rects[self.tab_index][1] if self.tab_rects else y
        if self.tab_indicator_y is None:
            self.tab_indicator_y = active_ty
        ind_y = self.tab_indicator_y

        # hover fill
        if (self.tab_hover is not None and 0 <= self.tab_hover < count
                and self.tab_hover != self.tab_index):
            tx, ty, tw, th = self.tab_rects[self.tab_hover]
            rounded_path(cr, tx, ty, tw, th, 12)
            cr.set_source_rgba(*rgba(TEXT, 0.035))
            cr.fill()

        # active pill glides between tabs
        rounded_path(cr, x, ind_y, self.sidebar_w, self.tab_h, 12)
        grad = cairo.LinearGradient(x, ind_y, x + self.sidebar_w, ind_y)
        grad.add_color_stop_rgba(0, *rgba(PINK, 0.19))
        grad.add_color_stop_rgba(0.62, *rgba(ORCHID, 0.105))
        grad.add_color_stop_rgba(1, *rgba(ORCHID, 0.025))
        cr.set_source(grad)
        cr.fill()
        rounded_path(cr, x, ind_y, self.sidebar_w, self.tab_h, 12)
        cr.set_line_width(1)
        cr.set_source_rgba(*rgba(PINK, 0.28))
        cr.stroke()
        cr.set_source_rgba(*rgba(PINK, 0.95))
        rounded_path(cr, x + 1, ind_y + 10, 3, self.tab_h - 20, 2)
        cr.fill()

        for index, tab in enumerate(self.tabs):
            tx, ty, tw, th = self.tab_rects[index]
            active = index == self.tab_index
            hover = index == self.tab_hover
            icon = tab["icon"]
            if icon:
                il = self.icon_layout(
                    icon, size=15.0,
                    color=PINK_HI_HEX if active else SOFT_HEX if hover else MUTED_HEX,
                )
                iw, ih = il.get_pixel_size()
                cr.move_to(tx + 15, ty + (th - ih) / 2)
                PangoCairo.show_layout(cr, il)
            name_color = TEXT_HEX if (active or hover) else MUTED_MID2_HEX
            name = self.make_layout(
                f'<span foreground="{name_color}" weight="{"bold" if active else "600"}">'
                f'{escape(tab["name"])}</span>',
                size=11.8,
            )
            _nw, nh = name.get_pixel_size()
            cr.move_to(tx + 42, ty + (th - nh) / 2)
            PangoCairo.show_layout(cr, name)

    def value_chip(self, cr, right_x, y, value, selected=False):
        lowered = value.lower()
        swatch = (
            len(value) == 7 and value.startswith("#")
            and all(ch in "0123456789abcdefABCDEF" for ch in value[1:])
        )
        if swatch:
            color = tuple(int(value[i:i + 2], 16) / 255 for i in (1, 3, 5))
            text = value
            luminance = (0.2126 * color[0] + 0.7152 * color[1]
                         + 0.0722 * color[2])
            text_color = color if luminance > 0.34 else TEXT
        elif lowered in ("on", "yes"):
            color, text = MINT, value.upper()
            text_color = color
        elif lowered in ("off", "no", "none"):
            color, text = MUTED, value.upper()
            text_color = color
        else:
            color, text = PEACH, value
            text_color = color
        layout = self.make_layout(
            f'<span foreground="#{int(text_color[0]*255):02x}'
            f'{int(text_color[1]*255):02x}'
            f'{int(text_color[2]*255):02x}" weight="bold">{escape(text)}</span>',
            size=9.6, family=MONO_FONT,
        )
        tw, th = layout.get_pixel_size()
        has_dot = lowered in ("on", "yes") or swatch
        chip_w = tw + (30 if has_dot else 18)
        chip_x = right_x - chip_w
        rounded_path(cr, chip_x, y, chip_w, 22, 7)
        cr.set_source_rgba(*rgba(color, 0.14 if has_dot else 0.07))
        cr.fill()
        rounded_path(cr, chip_x, y, chip_w, 22, 7)
        cr.set_line_width(1)
        cr.set_source_rgba(*rgba(color, 0.26 if has_dot else 0.15))
        cr.stroke()
        text_x = chip_x + (20 if has_dot else 9)
        if has_dot:
            cr.set_source_rgba(*rgba(color, 0.95))
            cr.arc(text_x - 8, y + 11, 2.8, 0, 2 * math.pi)
            cr.fill()
        cr.move_to(text_x, y + (22 - th) / 2)
        PangoCairo.show_layout(cr, layout)

def read_history(metric, limit=40):
    base = os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
    path = os.path.join(base, "hypr-sysstat")
    try:
        with open(path, encoding="ascii") as handle:
            rows = [line.split() for line in handle if line.strip()]
    except OSError:
        return []
    values = []
    index = 0 if metric == "cpu" else 1
    for fields in rows:
        try:
            values.append(int(fields[index]))
        except (IndexError, ValueError):
            continue
    return values[-limit:]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--menu", action="store_true")
    parser.add_argument("--launcher", action="store_true")
    parser.add_argument("--info", action="store_true")
    parser.add_argument("--tabs", action="store_true")
    parser.add_argument("--title", default="")
    parser.add_argument("--icon", default="")
    parser.add_argument("--subtitle", default="")
    parser.add_argument("--width", type=int, default=0)
    parser.add_argument("--chart", choices=("cpu", "ram"), default=None)
    parser.add_argument("--chart-label", default="")
    parser.add_argument("--chart-color", default="")
    parser.add_argument("--tab-index", type=int, default=0)
    args = parser.parse_args()

    lines = [] if args.launcher else sys.stdin.read().splitlines()
    if args.launcher:
        spec = {
            "mode": "menu",
            "launcher": True,
            "title": args.title or "Applications",
            "icon": args.icon or "󰀻",
            "subtitle": args.subtitle or "type to search · enter to launch",
            "rows": [],
            "width": args.width or 660,
            "tabs": False,
            "tab_index": 0,
        }
    elif args.menu:
        options = ("--help", "-h", "--version")
        if any(opt in sys.argv for opt in options):
            print("neonpanel menu")
            return 0
        spec = {
            "mode": "menu",
            "title": args.title or "Menu",
            "icon": args.icon,
            "subtitle": args.subtitle,
            "rows": lines,
            "width": args.width or (820 if args.tabs else 640),
            "tabs": args.tabs,
            "tab_index": args.tab_index,
        }
    else:
        chart = None
        if args.chart:
            values = read_history(args.chart, 40)
            chart = {
                "values": values,
                "label": args.chart_label or f"{args.chart.upper()} · LAST 2 MINUTES",
                "color": ORCHID if args.chart == "ram" else PINK,
            }
        spec = {
            "mode": "info",
            "title": args.title or "Details",
            "icon": args.icon,
            "subtitle": args.subtitle,
            "lines": lines,
            "chart": chart,
            "width": args.width or 700,
        }

    if GtkLayerShell is None:
        print("gtk-layer-shell is required", file=sys.stderr)
        return 1

    GLib.set_prgname("neonpanel")
    Gdk.set_program_class("neonpanel")
    panel = Panel(spec)
    Gtk.main()
    return 0


if __name__ == "__main__":
    sys.exit(main())
