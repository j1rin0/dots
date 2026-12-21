#!/usr/bin/env python3
"""Shared palette accessor for the Neon Dusk scripts.

``theme.py`` samples the active wallpaper and writes the derived colours to
``~/.config/hypr/state/palette.json``.  Every cairo/python tool imports this
module instead of hard-coding hex values, so switching wallpaper restyles the
whole desktop.  Missing or malformed state falls back to stock Neon Dusk, so
the scripts keep working on a fresh checkout before the first theme run.
"""
import json
import os

# Stock Neon Dusk roles.  These values also mirror the original literals that
# lived in the scripts/CSS before the palette became wallpaper-reactive.
DEFAULTS = {
    "base": "#17111f",
    "base_top": "#22192e",
    "base_soft": "#1e1629",
    "shadow": "#0e0a14",
    "deep": "#0a0610",
    "pink": "#ff5c9e",
    "orchid": "#c77dff",
    "peach": "#ffa657",
    "mint": "#6ee7d8",
    "lime": "#7ee787",
    "rose": "#ff6b81",
    "hot": "#ff79c6",
    "pink_hi": "#ff7ab5",
    "yellow": "#ffe08a",
    "text": "#f7edff",
    "white": "#fff7ff",
    "lavender": "#e8d9ff",
    "soft": "#d8c5ee",
    "muted_hi": "#cbb8e0",
    "muted_mid": "#a48cc2",
    "muted_mid2": "#a795bd",
    "muted": "#8e7aa6",
    "muted_lo": "#7d6a96",
    "muted_lo2": "#6f5c86",
    "muted_lo3": "#9480ad",
    "dim": "#5a486f",
    "dim2": "#3a2a4d",
    "line": "#4d3866",
}

STATE_FILE = os.path.join(
    os.path.expanduser("~"), ".config", "hypr", "state", "palette.json"
)

RELEASE_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "release.conf"
)


def _load_release():
    info = {
        "RELEASE_VERSION": "2.2",
        "RELEASE_NAME": "Blue Christmas",
        "RELEASE_TAB": "Blue Christmas · v2.2",
    }
    try:
        with open(RELEASE_FILE, "r", encoding="utf-8") as fh:
            lines = fh.read().splitlines()
    except OSError:
        return info
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key in info and value:
            info[key] = value
    return info


RELEASE = _load_release()


def _load():
    colors = dict(DEFAULTS)
    meta = {"source": "", "title": "", "family": "", "generated": 0}
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return colors, meta
    if not isinstance(data, dict):
        return colors, meta
    raw = data.get("colors")
    if isinstance(raw, dict):
        for key in DEFAULTS:
            value = raw.get(key)
            if (
                isinstance(value, str)
                and len(value) == 7
                and value.startswith("#")
                and all(ch in "0123456789abcdefABCDEF" for ch in value[1:])
            ):
                colors[key] = value.lower()
    for key in meta:
        value = data.get(key)
        if isinstance(value, (str, int)):
            meta[key] = value
    return colors, meta


COLORS, META = _load()


def hex_of(name, fallback=None):
    """Return the ``#rrggbb`` value for a palette role."""
    value = COLORS.get(name)
    if value:
        return value
    if fallback:
        return fallback
    return DEFAULTS.get(name, "#f7edff")


def rgb255(name):
    """Return an (r, g, b) tuple in 0..255 for QML/GTK style strings."""
    value = hex_of(name).lstrip("#")
    return (int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))


def rgb(name, alpha=1.0):
    """Return a cairo-friendly (r, g, b, alpha) tuple in 0..1."""
    r, g, b = rgb255(name)
    return (r / 255.0, g / 255.0, b / 255.0, alpha)


def rgb3(name):
    """Return a cairo-friendly (r, g, b) tuple in 0..1."""
    r, g, b, _ = rgb(name)
    return (r, g, b)


if __name__ == "__main__":
    for role, value in COLORS.items():
        print(f"{role}={value}")
