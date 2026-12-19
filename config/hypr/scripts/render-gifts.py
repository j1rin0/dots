#!/usr/bin/env python3
"""Render Neon Dusk gift-box workspace badges (normal + Christmas)."""
import math
import os
import sys

import cairo

W, H = 128, 112  # displayed at 32x28 logical px (4x asset)


def rgba(hexstr, alpha=1.0):
    hexstr = hexstr.lstrip("#")
    return (
        int(hexstr[0:2], 16) / 255,
        int(hexstr[2:4], 16) / 255,
        int(hexstr[4:6], 16) / 255,
        alpha,
    )


def rounded(cr, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


def lin(x0, y0, x1, y1, c0, c1, a0=1.0, a1=1.0):
    g = cairo.LinearGradient(x0, y0, x1, y1)
    g.add_color_stop_rgba(0, *rgba(c0, a0))
    g.add_color_stop_rgba(1, *rgba(c1, a1))
    return g


PALETTES = {
    "normal": {
        "box": ("#ff5ca2", "#b82f78"),
        "box_edge": "#ff9ccb",
        "lid": ("#ff86bb", "#d84396"),
        "ribbon": ("#ffd58f", "#ff9f5a"),
        "ribbon_edge": "#ffe9c4",
        "bow": ("#ffc078", "#ff7a59"),
        "bow_dark": "#d94d7f",
        "glow": "#ff5c9e",
        "plate": ("#2a1838", "#1b1028"),
        "plate_border": "#c77dff",
        "plate_border_a": 0.48,
        "glow_a": 0.0,
    },
    "xmas": {
        "box": ("#f04a5e", "#a51931"),
        "box_edge": "#ff8a98",
        "lid": ("#ff6d7f", "#c9273f"),
        "ribbon": ("#8ff09c", "#2fae62"),
        "ribbon_edge": "#c8ffd0",
        "bow": ("#ffe08a", "#ffb347"),
        "bow_dark": "#2f8f52",
        "glow": "#ff6b81",
        "plate": ("#1f2a1f", "#121b16"),
        "plate_border": "#ffd86b",
        "plate_border_a": 0.52,
        "glow_a": 0.0,
    },
}

# (box dim, box alpha, plate dim, plate alpha, glow, border alpha)
MODES = {
    "idle":   dict(dim=0.78, alpha=1.0, plate_dim=0.72, glow=0.0, border_a=0.40),
    "hover":  dict(dim=0.94, alpha=1.0, plate_dim=0.86, glow=0.55, border_a=0.62),
    "active": dict(dim=1.00, alpha=1.0, plate_dim=1.00, glow=1.0, border_a=0.95),
    "empty":  dict(dim=0.34, alpha=0.72, plate_dim=0.50, glow=0.0, border_a=0.22),
}


def dim_color(hexstr, dim):
    """Blend a color toward the base plum to de-emphasize idle/empty gifts."""
    r = int(hexstr[1:3], 16) / 255
    g = int(hexstr[3:5], 16) / 255
    b = int(hexstr[5:7], 16) / 255
    br, bg, bb = 0.090, 0.067, 0.122
    # mix toward base, then scale a touch of saturation back down
    nr = br + (r - br) * dim
    ng = bg + (g - bg) * dim
    nb = bb + (b - bb) * dim
    return "#{:02x}{:02x}{:02x}".format(int(nr * 255), int(ng * 255), int(nb * 255))


def bow_loop(cr, cx, cy, sx, sy, grad, edge):
    cr.save()
    cr.translate(cx, cy)
    cr.scale(sx, sy)
    cr.new_sub_path()
    cr.move_to(0, 0)
    cr.curve_to(-0.45, -1.45, -1.75, -1.55, -1.72, -0.55)
    cr.curve_to(-1.70, 0.28, -0.80, 0.42, 0, 0)
    cr.close_path()
    cr.restore()
    cr.set_source(grad)
    cr.fill_preserve()
    cr.set_source_rgba(*rgba(edge, 0.55))
    cr.set_line_width(1.4)
    cr.stroke()


def render(name, palette_name, mode):
    pal = PALETTES[palette_name]
    m = MODES[mode]
    dim = m["dim"]
    alpha = m["alpha"]

    box0 = dim_color(pal["box"][0], dim)
    box1 = dim_color(pal["box"][1], dim)
    box_edge = dim_color(pal["box_edge"], min(1.0, dim + 0.08))
    lid0 = dim_color(pal["lid"][0], dim)
    lid1 = dim_color(pal["lid"][1], dim)
    rib0 = dim_color(pal["ribbon"][0], min(1.0, dim + 0.06))
    rib1 = dim_color(pal["ribbon"][1], min(1.0, dim + 0.02))
    rib_edge = dim_color(pal["ribbon_edge"], min(1.0, dim + 0.1))
    bow0 = dim_color(pal["bow"][0], min(1.0, dim + 0.08))
    bow1 = dim_color(pal["bow"][1], min(1.0, dim + 0.02))

    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(surface)
    cr.set_source_rgba(0, 0, 0, 0)
    cr.paint()
    cr.push_group()

    # soft outer glow for active / hover
    glow = m["glow"]
    if glow > 0:
        gr = cairo.RadialGradient(64, 60, 12, 64, 60, 60)
        gr.add_color_stop_rgba(0, *rgba(pal["glow"], 0.34 * glow))
        gr.add_color_stop_rgba(0.6, *rgba(pal["glow"], 0.12 * glow))
        gr.add_color_stop_rgba(1, *rgba(pal["glow"], 0.0))
        cr.set_source(gr)
        cr.rectangle(0, 0, W, H)
        cr.fill()

    # ---- bow (behind the lid edge a little) ----
    bow_grad = lin(24, 0, 104, 26, bow0, bow1)
    bow_dark = dim_color(pal["bow_dark"], dim)
    bow_loop(cr, 64, 19, 27, 13, bow_grad, bow_dark)      # left loop
    bow_loop(cr, 64, 19, -27, 13, bow_grad, bow_dark)     # right loop
    # knot
    cr.save()
    cr.translate(64, 18)
    cr.scale(7.5, 8.5)
    cr.arc(0, 0, 1, 0, math.tau)
    cr.restore()
    cr.set_source(lin(56, 10, 72, 26, rib0, bow1))
    cr.fill_preserve()
    cr.set_source_rgba(*rgba(bow_dark, 0.55))
    cr.set_line_width(1.3)
    cr.stroke()

    # ---- box body ----
    bx, by, bw, bh, br = 17, 44, 94, 62, 7
    cr.save()
    rounded(cr, bx, by, bw, bh, br)
    cr.clip()
    cr.set_source(lin(bx, by, bx + bw * 0.25, by + bh, box0, box1))
    cr.paint()
    # right/bottom shading
    shade = cairo.LinearGradient(bx + 40, 0, bx + bw, 0)
    shade.add_color_stop_rgba(0, 0, 0, 0, 0)
    shade.add_color_stop_rgba(1, 0, 0, 0, 0.26)
    cr.set_source(shade)
    cr.paint()
    # vertical ribbon
    cr.set_source(lin(55, 0, 73, 0, rib0, rib1))
    cr.rectangle(56, by, 16, bh)
    cr.fill()
    cr.set_source_rgba(*rgba(rib_edge, 0.45))
    cr.rectangle(59.5, by, 1.6, bh)
    cr.fill()
    # horizontal ribbon low on the body
    cr.set_source(lin(0, 82, 0, 92, rib0, rib1))
    cr.rectangle(bx, 82, bw, 10)
    cr.fill()
    cr.set_source_rgba(*rgba(rib_edge, 0.35))
    cr.rectangle(bx, 83.2, bw, 1.3)
    cr.fill()
    # top inner highlight on body
    cr.set_source_rgba(1, 1, 1, 0.16)
    cr.rectangle(bx, by, bw, 2)
    cr.fill()
    cr.restore()
    rounded(cr, bx, by, bw, bh, br)
    cr.set_line_width(1.6)
    cr.set_source_rgba(*rgba(box_edge, 0.55))
    cr.stroke()

    # ---- lid ----
    lx, ly, lw, lh, lr = 11, 24, 106, 22, 6
    cr.save()
    rounded(cr, lx, ly, lw, lh, lr)
    cr.clip()
    cr.set_source(lin(lx, ly, lx + lw * 0.2, ly + lh, lid0, lid1))
    cr.paint()
    cr.set_source(lin(64, 0, lx + lw, 0, rib0, rib1, 1.0, 0.0))
    cr.rectangle(64, ly, lw, lh)
    cr.fill()
    # ribbon across the lid
    cr.set_source(lin(54, 0, 74, 0, rib0, rib1))
    cr.rectangle(55, ly, 18, lh)
    cr.fill()
    cr.set_source_rgba(*rgba(rib_edge, 0.55))
    cr.rectangle(59, ly, 1.8, lh)
    cr.fill()
    cr.set_source_rgba(1, 1, 1, 0.22)
    cr.rectangle(lx, ly, lw, 2)
    cr.fill()
    cr.restore()
    rounded(cr, lx, ly, lw, lh, lr)
    cr.set_line_width(1.6)
    cr.set_source_rgba(*rgba(box_edge, 0.62))
    cr.stroke()

    # ---- number plate / gift tag ----
    px, py, pw, ph, pr = 27, 35, 74, 48, 11
    plate0 = dim_color(pal["plate"][0], m["plate_dim"])
    plate1 = dim_color(pal["plate"][1], m["plate_dim"])
    rounded(cr, px, py, pw, ph, pr)
    cr.set_source(lin(px, py, px, py + ph, plate0, plate1, 0.94, 0.94))
    cr.fill_preserve()
    cr.set_line_width(2.0)
    cr.set_source_rgba(*rgba(pal["plate_border"], m["border_a"]))
    cr.stroke()
    # tiny top highlight on the plate
    rounded(cr, px + 2.5, py + 2.5, pw - 5, ph - 5, pr - 2)
    cr.set_line_width(1)
    cr.set_source_rgba(1, 1, 1, 0.07 + 0.06 * m["glow"])
    cr.stroke()

    cr.pop_group_to_source()
    cr.paint_with_alpha(alpha)
    out = os.path.join(sys.argv[1], name)
    surface.write_to_png(out)
    print("wrote", out)


def main():
    outdir = sys.argv[1]
    os.makedirs(outdir, exist_ok=True)
    for pal in ("normal", "xmas"):
        for mode in ("idle", "hover", "active", "empty"):
            fname = f"gift-{mode}.png" if pal == "normal" else f"gift-xmas-{mode}.png"
            render(fname, pal, mode)


if __name__ == "__main__":
    main()
