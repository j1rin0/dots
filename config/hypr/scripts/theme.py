#!/usr/bin/env python3
"""Wallpaper-reactive theming for the Neon Dusk rice.

Samples the active hyprpaper wallpaper, picks hue families from its saturated
pixels and maps them into the Neon Dusk palette.  Blue / cyan-blue hues
(190deg-270deg) are always folded into the mint or orchid families, so the
generated UI stays explicitly blue-free while still echoing each wallpaper.

Outputs:
  ~/.config/hypr/state/palette.json   palette read at runtime by neonpalette.py
  ~/.config/hypr/state/palette.env    shell assignments for the scripts
  ~/.config/waybar/{style,extra,xmas}.css and config.jsonc
  ~/.config/wofi/*.css
  ~/.config/hypr/hyprlock.conf
  ~/.config/hypr/hyprland.lua         borders + shadow colour
  ~/.config/kitty/kitty.conf          terminal palette
  ~/.config/mako/config               notification colours
  ~/.config/fastfetch/config.jsonc    fetch text + recoloured festive Arch logo

Usage:
  theme.py [wallpaper] [--no-reload] [--quiet] [--print] [--dry-run]
"""
import argparse
import colorsys
import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from neonpalette import DEFAULTS  # noqa: E402

HOME = os.path.expanduser("~")
CONFIG = os.path.join(HOME, ".config")
STATE_DIR = os.path.join(CONFIG, "hypr", "state")
PALETTE_JSON = os.path.join(STATE_DIR, "palette.json")
PALETTE_ENV = os.path.join(STATE_DIR, "palette.env")
HYPRPAPER_CONF = os.path.join(CONFIG, "hypr", "hyprpaper.conf")

DEFAULT_PINK = 338.0
DEFAULT_ORCHID = 288.0
DEFAULT_PEACH = 29.0
DEFAULT_MINT = 172.0
DEFAULT_LIME = 127.0
DEFAULT_ROSE = 348.0

ROLE_ORDER = (
    "base", "base_top", "base_soft", "shadow", "deep",
    "pink", "orchid", "peach", "mint", "lime", "rose",
    "hot", "pink_hi", "yellow",
    "text", "white", "lavender", "soft",
    "muted_hi", "muted_mid", "muted_mid2", "muted",
    "muted_lo", "muted_lo2", "muted_lo3",
    "dim", "dim2", "line",
)

# Literals that appeared in the original stylesheets but are not canonical
# role values.  They are only used on the very first recolour pass.
FIRST_RUN_ALIASES = {
    "a08db8": "muted_mid",
    "9c88b8": "muted_mid2",
    "ffffff": "white",
    # kitty bright ANSI variants that shipped with the stock palette.
    "ff8b9c": "rose",
    "9af0a5": "lime",
    "ffec9e": "yellow",
    "d59bff": "orchid",
    "ff9ed6": "pink_hi",
    "8ff0e4": "mint",
}

TARGET_FILES = (
    "waybar/style.css",
    "waybar/extra.css",
    "waybar/xmas.css",
    "waybar/config.jsonc",
    "wofi/style.css",
    "wofi/calendar.css",
    "wofi/info.css",
    "wofi/wallpaper.css",
    "hypr/hyprlock.conf",
    "hypr/hyprland.lua",
    "kitty/kitty.conf",
    "mako/config",
    "fastfetch/config.jsonc",
    "fastfetch/art/arch-xmas.svg",
)


# ------------------------------------------------------------------ helpers --
def find_magick():
    for name in ("magick", "convert"):
        path = shutil.which(name)
        if path:
            return path
    for path in ("/usr/sbin/magick", "/usr/bin/magick", "/usr/bin/convert"):
        if os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return ""


def in_forbidden(h):
    h %= 360.0
    return 190.0 <= h < 270.0


def clamp_hue(h):
    """Keep accents out of the blue band: fold it to mint or orchid."""
    h %= 360.0
    if 190.0 <= h < 228.0:
        return 160.0 + (h - 190.0) * (22.0 / 38.0)
    if 228.0 <= h < 272.0:
        return 278.0 + (h - 228.0) * (44.0 / 44.0)
    return h


def hls_hex(h, l, s):
    r, g, b = colorsys.hls_to_rgb(
        (h % 360.0) / 360.0, max(0.0, min(1.0, l)), max(0.0, min(1.0, s))
    )
    return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))


def hex_hls(value):
    value = value.lstrip("#")
    r, g, b = (int(value[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return h * 360.0, l, s


def hex_rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def pretty_name(path):
    stem = os.path.splitext(os.path.basename(path))[0]
    stem = re.sub(r"^\d+[-_]", "", stem)
    words = re.split(r"[-_\s]+", stem)
    return " ".join(w.capitalize() for w in words if w) or "Wallpaper"


def family_of(h):
    h %= 360.0
    if h >= 325.0 or h < 18.0:
        return "pink", (h if h >= 325.0 else h + 360.0)
    if h < 62.0:
        return "warm", h
    if h < 155.0:
        return "lime", h
    if h < 210.0:
        return "mint", h
    return "orchid", h


def map_mint(raw_mean):
    # Raw teal/cyan mean in [155, 210); keep it mint/teal, never cyan-blue.
    if raw_mean >= 205.0:
        return 178.0
    return max(160.0, min(184.0, raw_mean))


def map_orchid(raw_mean):
    # Raw blue/violet mean in [210, 325); the blue half folds into violet.
    if raw_mean < 270.0:
        return 282.0 + (raw_mean - 210.0) * (10.0 / 60.0)
    return 290.0 + (raw_mean - 270.0) * (26.0 / 55.0)


def current_wallpaper():
    try:
        result = subprocess.run(
            ["hyprctl", "hyprpaper", "listactive"],
            capture_output=True, text=True, timeout=2,
        )
        for line in result.stdout.splitlines():
            path = line.split(":", 1)[1].strip() if ":" in line else ""
            if path and os.path.isfile(path):
                return path
    except (OSError, subprocess.SubprocessError):
        pass
    try:
        with open(HYPRPAPER_CONF, "r", encoding="utf-8") as fh:
            for line in fh:
                match = re.match(r"^\s*path\s*=\s*(.+?)\s*$", line)
                if match and os.path.isfile(match.group(1)):
                    return match.group(1)
    except OSError:
        pass
    return ""


# ---------------------------------------------------------------- sampling ---
def sample_wallpaper(path, magick):
    raw = subprocess.run(
        [magick, path, "-auto-orient", "-resize", "96x54!", "-depth", "8", "rgb:-"],
        capture_output=True, check=True, timeout=15,
    ).stdout
    fam = {name: [0.0, 0.0] for name in ("pink", "warm", "lime", "mint", "orchid")}
    total = 0.0
    for i in range(0, len(raw) - 2, 3):
        r, g, b = raw[i] / 255.0, raw[i + 1] / 255.0, raw[i + 2] / 255.0
        h, l, s = colorsys.rgb_to_hls(r, g, b)
        if not (0.08 < l < 0.95 and s > 0.16):
            continue
        weight = s * (1.0 - abs(l - 0.55) * 0.7)
        if l < 0.22:
            weight *= 0.6  # dark background pixels carry less of the vibe
        name, hh = family_of(h * 360.0)
        fam[name][0] += weight
        fam[name][1] += weight * hh
        total += weight
    return fam, total


def build_palette(fam, total):
    info = {}
    for name, (weight, weighted_hue) in fam.items():
        mean = (weighted_hue / weight) if weight > 0 else 0.0
        info[name] = {
            "weight": weight,
            "share": (weight / total) if total else 0.0,
            "mean": mean,
        }
    present = {k: v for k, v in info.items() if v["share"] >= 0.02}
    if not present:
        present = {"pink": {"weight": 1.0, "share": 1.0, "mean": DEFAULT_PINK}}
    top_name = max(present, key=lambda k: present[k]["share"])
    top_share = present[top_name]["share"]

    def has(name, frac=0.0):
        return name in present and present[name]["share"] >= frac * top_share

    # --- accent hue choices ------------------------------------------------
    if has("pink", 0.30):
        pink_h = present["pink"]["mean"]
        if pink_h > 360.0:
            pink_h -= 360.0
        if pink_h >= 330.0:
            pink_h = 330.0 + (pink_h - 330.0) * 0.85
        pink_src = "pink"
    elif top_name == "warm" or has("warm", 0.20):
        pink_h = max(22.0, min(52.0, present["warm"]["mean"]))
        pink_src = "warm"
    elif top_name == "orchid":
        # Pull the cool wallpaper hue round into the magenta-pink family.
        mapped = map_orchid(present["orchid"]["mean"])
        pink_h = max(312.0, min(350.0, 312.0 + (mapped - 282.0) * (38.0 / 34.0)))
        pink_src = "orchid-shift"
    else:
        pink_h = DEFAULT_PINK
        pink_src = "fallback"

    orchid_h = map_orchid(present["orchid"]["mean"]) if has("orchid") else DEFAULT_ORCHID
    peach_h = max(24.0, min(56.0, present["warm"]["mean"])) if has("warm") else DEFAULT_PEACH
    mint_h = map_mint(present["mint"]["mean"]) if has("mint") else DEFAULT_MINT
    lime_h = max(88.0, min(150.0, present["lime"]["mean"])) if has("lime") else DEFAULT_LIME
    if "pink" in present:
        rose_h = present["pink"]["mean"]
        if rose_h > 360.0:
            rose_h -= 360.0
        rose_h = max(340.0, min(360.0, rose_h))
    else:
        rose_h = DEFAULT_ROSE

    if pink_src == "pink":
        hot_h = clamp_hue(pink_h + 10.0)
    elif abs(pink_h - orchid_h) < 180.0:
        hot_h = clamp_hue((pink_h + orchid_h) / 2.0)
    else:
        hot_h = clamp_hue(pink_h + 12.0)

    # Base plum follows the dominant warmth / violet of the wallpaper.
    if top_name in ("warm", "pink") or pink_src == "warm":
        anchor = pink_h
    elif top_name == "orchid":
        anchor = orchid_h
    elif has("pink"):
        anchor = pink_h
    else:
        anchor = 276.0
    if anchor < 60.0:
        anchor += 360.0  # warm hues sit clockwise from plum
    base_h = max(268.0, min(314.0, 276.0 + (anchor - 276.0) * 0.30))
    text_h = (base_h + 6.0) % 360.0

    c = {
        "base": hls_hex(base_h, 0.095, 0.30),
        "base_top": hls_hex(base_h, 0.148, 0.32),
        "base_soft": hls_hex(base_h, 0.125, 0.31),
        "shadow": hls_hex(base_h, 0.045, 0.34),
        "deep": hls_hex(base_h, 0.043, 0.38),
        "pink": hls_hex(pink_h, 0.68, 0.86),
        "orchid": hls_hex(orchid_h, 0.74, 0.86),
        "peach": hls_hex(peach_h, 0.68, 0.95),
        "mint": hls_hex(mint_h, 0.70, 0.72),
        "lime": hls_hex(lime_h, 0.69, 0.68),
        "rose": hls_hex(rose_h, 0.71, 0.90),
        "hot": hls_hex(hot_h, 0.73, 0.94),
        "pink_hi": hls_hex(pink_h, 0.74, 0.88),
        "yellow": hls_hex((peach_h + 14.0) % 360.0, 0.77, 0.92),
        "text": hls_hex(text_h, 0.955, 0.72),
        "white": hls_hex(text_h, 0.98, 0.80),
        "lavender": hls_hex(base_h + 6.0, 0.925, 0.80),
        "soft": hls_hex(base_h + 3.0, 0.85, 0.52),
        "muted_hi": hls_hex(base_h, 0.80, 0.34),
        "muted_mid": hls_hex(base_h + 2.0, 0.66, 0.24),
        "muted_mid2": hls_hex(base_h + 1.0, 0.70, 0.25),
        "muted": hls_hex(base_h, 0.56, 0.23),
        "muted_lo": hls_hex(base_h + 1.0, 0.50, 0.22),
        "muted_lo2": hls_hex(base_h, 0.46, 0.25),
        "muted_lo3": hls_hex(base_h + 2.0, 0.42, 0.30),
        "dim": hls_hex(base_h, 0.36, 0.25),
        "dim2": hls_hex(base_h, 0.23, 0.30),
        "line": hls_hex(base_h, 0.31, 0.30),
    }
    hues = {
        "pink": round(pink_h, 1),
        "orchid": round(orchid_h, 1),
        "peach": round(peach_h, 1),
        "mint": round(mint_h, 1),
        "lime": round(lime_h, 1),
        "base": round(base_h, 1),
        "top": top_name,
        "pink_source": pink_src,
        "shares": {
            k: round(v["share"], 3)
            for k, v in sorted(info.items(), key=lambda kv: -kv[1]["share"])
        },
    }
    return c, hues


def validate_palette(colors):
    leaks = []
    for role, value in colors.items():
        h, l, s = hex_hls(value)
        # low-saturation neutrals are fine; accents must stay out of blue
        if s > 0.12 and in_forbidden(h):
            leaks.append((role, value, round(h, 1)))
    return leaks


# ----------------------------------------------------------- file rewriting --
def _replace_colors(text, old_colors, new_colors):
    old_hex = {}
    for role, value in old_colors.items():
        old_hex[value.lstrip("#").lower()] = role
    # Also recognise the stock Neon Dusk literals, so a stylesheet that was
    # reset to defaults by the installer still maps cleanly onto the roles.
    for role, value in DEFAULTS.items():
        old_hex.setdefault(value.lstrip("#").lower(), role)
    for alias, role in FIRST_RUN_ALIASES.items():
        old_hex.setdefault(alias, role)

    old_dec = {}
    for role, value in old_colors.items():
        old_dec[hex_rgb(value)] = role
    for role, value in DEFAULTS.items():
        old_dec.setdefault(hex_rgb(value), role)

    def new_for_role(role):
        return new_colors.get(role)

    def sub_hash(match):
        role = old_hex.get(match.group(1).lower())
        if not role:
            return match.group(0)
        alpha = match.group(2) or ""
        return "#" + new_for_role(role).lstrip("#") + alpha.lower()

    def sub_rgba_hex(match):
        role = old_hex.get(match.group(2).lower())
        if not role:
            return match.group(0)
        alpha = (match.group(3) or "").lower()
        return match.group(1) + new_for_role(role).lstrip("#") + alpha + ")"

    def sub_dec(match):
        rgb = (int(match.group(2)), int(match.group(4)), int(match.group(6)))
        role = old_dec.get(rgb)
        if not role:
            return match.group(0)
        r, g, b = hex_rgb(new_for_role(role))
        return f"{match.group(1)}{r}, {g}, {b}"

    def sub_argb(match):
        alpha = match.group(1).lower()
        role = old_hex.get(match.group(2).lower())
        if not role:
            return match.group(0)
        return "0x" + alpha + new_for_role(role).lstrip("#")

    text = re.sub(r"#([0-9a-fA-F]{6})([0-9a-fA-F]{2})?(?![0-9a-fA-F])", sub_hash, text)
    text = re.sub(
        r"(?i)(rgba?\()([0-9a-f]{6})([0-9a-f]{2})?\)", sub_rgba_hex, text
    )
    text = re.sub(
        r"(?i)(rgba?\(\s*)(\d{1,3})(\s*,\s*)(\d{1,3})(\s*,\s*)(\d{1,3})(?=\s*[,)])",
        sub_dec, text,
    )
    text = re.sub(r"0x([0-9a-fA-F]{2})([0-9a-fA-F]{6})(?![0-9a-fA-F])", sub_argb, text)
    return text


def recolour_files(old_colors, new_colors, quiet=False):
    changed = []
    for rel in TARGET_FILES:
        path = os.path.join(CONFIG, rel)
        try:
            with open(path, "r", encoding="utf-8") as fh:
                before = fh.read()
        except OSError:
            continue
        after = _replace_colors(before, old_colors, new_colors)
        if after != before:
            try:
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(after)
                changed.append(rel)
            except OSError as exc:
                if not quiet:
                    print(f"theme: could not write {path}: {exc}", file=sys.stderr)
    return changed


# ------------------------------------------------------------------ outputs --
def load_old_colors():
    colors = dict(DEFAULTS)
    try:
        with open(PALETTE_JSON, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        raw = data.get("colors") if isinstance(data, dict) else None
        if isinstance(raw, dict):
            for role in DEFAULTS:
                value = raw.get(role)
                if isinstance(value, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", value):
                    colors[role] = value.lower()
    except (OSError, ValueError):
        pass
    return colors


def write_state(path, colors, hues, wallpaper):
    os.makedirs(STATE_DIR, exist_ok=True)
    payload = {
        "version": 1,
        "source": os.path.basename(wallpaper),
        "path": wallpaper,
        "title": pretty_name(wallpaper),
        "family": hues.get("top", ""),
        "pink_source": hues.get("pink_source", ""),
        "generated": int(time.time()),
        "colors": colors,
        "hues": hues,
    }
    tmp = PALETTE_JSON + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
        fh.write("\n")
    os.replace(tmp, PALETTE_JSON)

    lines = [
        "# Generated by theme.py from " + os.path.basename(wallpaper) + " — do not edit.",
        f"THEME_SOURCE='{os.path.basename(wallpaper)}'",
        f"THEME_TITLE='{pretty_name(wallpaper)}'",
        f"THEME_FAMILY='{hues.get('top', '')}'",
        f"THEME_PINK_SOURCE='{hues.get('pink_source', '')}'",
    ]
    for role in ROLE_ORDER:
        lines.append(f"{role.upper()}='{colors[role]}'")
    tmp = PALETTE_ENV + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    os.replace(tmp, PALETTE_ENV)


def render_fastfetch_logo(quiet=False):
    """Re-render fastfetch's festive Arch logo PNG from the recoloured SVG."""
    svg = os.path.join(CONFIG, "fastfetch", "art", "arch-xmas.svg")
    png = os.path.join(CONFIG, "fastfetch", "art", "arch-xmas.png")
    if not os.path.isfile(svg):
        return
    rsvg = shutil.which("rsvg-convert")
    magick = find_magick()
    if rsvg:
        cmd = [rsvg, "-w", "512", "-h", "512", svg, "-o", png]
    elif magick:
        cmd = [magick, "-background", "none", svg, png]
    else:
        return
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       timeout=15, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        if not quiet:
            print(f"theme: could not render festive Arch logo: {exc}", file=sys.stderr)


def reload_clients(changed, palette_changed=True, quiet=False):
    # Re-read regenerated waybar CSS / module formats in the running bar.
    if any(rel.startswith("waybar/") for rel in changed) and shutil.which("pkill"):
        subprocess.run(["pkill", "-USR2", "-x", "waybar"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # Re-evaluate hyprland.lua so window borders pick up the new palette.
    if "hypr/hyprland.lua" in changed and shutil.which("hyprctl"):
        subprocess.run(["hyprctl", "reload"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # Open kitty windows pick up the new terminal colours on SIGUSR1.
    if "kitty/kitty.conf" in changed and shutil.which("pkill"):
        subprocess.run(["pkill", "-USR1", "-x", "kitty"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # Mako reloads its config through makoctl (or SIGHUP as a fallback).
    if "mako/config" in changed:
        if shutil.which("makoctl"):
            subprocess.run(["makoctl", "reload"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif shutil.which("pkill"):
            subprocess.run(["pkill", "-HUP", "-x", "mako"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # Desktop widget cards cache their colours per process; restart if live.
    widgets = os.path.join(HERE, "desktop-widgets.sh")
    if palette_changed and os.path.isfile(widgets) and os.access(widgets, os.X_OK):
        subprocess.run([widgets, "reload"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# --------------------------------------------------------------------- main --
def main(argv=None):
    parser = argparse.ArgumentParser(description="Derive the Neon Dusk palette from a wallpaper")
    parser.add_argument("wallpaper", nargs="?", help="wallpaper image (default: active hyprpaper)")
    parser.add_argument("--no-reload", action="store_true", help="do not signal waybar/hyprland")
    parser.add_argument("--quiet", action="store_true", help="suppress the summary line")
    parser.add_argument("--print", dest="print_only", action="store_true", help="print palette JSON and exit")
    parser.add_argument("--dry-run", action="store_true", help="compute colours without writing")
    args = parser.parse_args(argv)

    magick = find_magick()
    if not magick:
        print("theme: ImageMagick not found", file=sys.stderr)
        return 1
    wallpaper = args.wallpaper or current_wallpaper()
    if not wallpaper or not os.path.isfile(wallpaper):
        if not args.quiet:
            print("theme: no wallpaper found", file=sys.stderr)
        return 1

    try:
        fam, total = sample_wallpaper(wallpaper, magick)
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"theme: could not sample {wallpaper}: {exc}", file=sys.stderr)
        return 1
    colors, hues = build_palette(fam, total)
    leaks = validate_palette(colors)
    if leaks:
        # Defensive: the generator should never emit a blue accent.
        print(f"theme: refusing blue palette ({leaks})", file=sys.stderr)
        return 1

    if args.print_only:
        print(json.dumps({
            "source": os.path.basename(wallpaper),
            "title": pretty_name(wallpaper),
            "colors": colors,
            "hues": hues,
        }, indent=2))
        return 0

    old_colors = load_old_colors()
    if args.dry_run:
        if not args.quiet:
            print(f"{pretty_name(wallpaper)} ({os.path.basename(wallpaper)}): "
                  f"pink={colors['pink']} orchid={colors['orchid']} base={colors['base']}")
        return 0

    palette_changed = old_colors != colors
    write_state(PALETTE_JSON, colors, hues, wallpaper)
    changed = recolour_files(old_colors, colors, quiet=args.quiet)
    if "fastfetch/art/arch-xmas.svg" in changed:
        render_fastfetch_logo(quiet=args.quiet)
    if not args.no_reload:
        reload_clients(changed, palette_changed=palette_changed, quiet=args.quiet)
    if not args.quiet:
        print(f"theme: {pretty_name(wallpaper)} → accent {colors['pink']}, "
              f"secondary {colors['orchid']}, base {colors['base']} "
              f"({len(changed)} files recoloured)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
