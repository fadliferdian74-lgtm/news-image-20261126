#!/usr/bin/env python3
"""
The World on One Page — Thursday 26 November 2026 (kit-illustrated edition).
Same verified story set as render.py, rebuilt with rich flat SVG scenes:
every panel carries a layered vector illustration (sky -> mid -> foreground
-> tinted ground shadow), rendered through cairosvg and composited into the
broadsheet page at 2x. The world map is a dot grid decoded here from
Natural Earth 110m TopoJSON (public domain). Every story was first
reported on Thursday 26 November 2026 and is carried by at least two
independent sources, named on the page.
"""
import glob
import io
import json
import math
import os
import random
import sys

# cairosvg lives in the illustration kit's venv; PIL is the system python's.
for _p in glob.glob(os.path.expanduser(
        "~/workspace/news-image-kit/venv/lib/python3*/site-packages")):
    sys.path.insert(0, _p)
import cairosvg
from PIL import Image, ImageDraw, ImageFont

S = 2                       # page supersample factor
W, H = 1024 * S, 1024 * S   # final image 1024 x 1024

PAPER = (247, 242, 231)
PANEL = (255, 253, 246)
INK = (26, 23, 16)
MUTE = (96, 88, 72)
RULE = (216, 207, 184)
RED = (179, 49, 42)
GOLD = (150, 108, 32)
CHIP_C = (39, 75, 99)
CHIP_O = (107, 78, 18)

FD = "/usr/share/fonts/truetype"


def F(kind, size):
    paths = {
        "serif": f"{FD}/liberation/LiberationSerif-Regular.ttf",
        "serif_b": f"{FD}/liberation/LiberationSerif-Bold.ttf",
        "sans": f"{FD}/liberation/LiberationSans-Regular.ttf",
        "sans_b": f"{FD}/liberation/LiberationSans-Bold.ttf",
        "dejavu_b": f"{FD}/dejavu/DejaVuSerif-Bold.ttf",
    }
    return ImageFont.truetype(paths[kind], int(size * S))


img = Image.new("RGB", (W, H), PAPER)
d = ImageDraw.Draw(img, "RGBA")


def txt(x, y, s, font, fill=INK, anchor="la"):
    d.text((x * S, y * S), s, font=font, fill=fill, anchor=anchor)


def tw(s, font):
    return d.textlength(s, font=font) / S


def rect(x, y, w, h, fill=None, outline=None, width=1):
    box = [x * S, y * S, (x + w) * S, (y + h) * S]
    if fill:
        d.rectangle(box, fill=fill)
    if outline:
        d.rectangle(box, outline=outline, width=max(1, int(width * S)))


def line(x1, y1, x2, y2, fill=INK, width=1):
    d.line([x1 * S, y1 * S, x2 * S, y2 * S], fill=fill,
           width=max(1, int(width * S)))


def hline(x, y, w, fill=RULE, width=1):
    line(x, y, x + w, y, fill, width)


def wrap(s, font, maxw):
    words, lines, cur = s.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if tw(t, font) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines


def para(x, y, s, font, maxw, lh, fill=INK, max_lines=None):
    ls = wrap(s, font, maxw)
    if max_lines:
        ls = ls[:max_lines]
    for i, l in enumerate(ls):
        txt(x, y + i * lh, l, font, fill)
    return y + len(ls) * lh


def chip(x, y, label, sources, kind="C"):
    f1 = F("sans_b", 8.5)
    s = f"{label} · {sources}"
    w = tw(s, f1) + 10
    rect(x, y, w, 13, fill=CHIP_C if kind == "C" else CHIP_O)
    txt(x + 5, y + 2.2, s, f1, fill=(255, 255, 255))
    return w


def chip_w(label, sources):
    return tw(f"{label} · {sources}", F("sans_b", 8.5)) + 10


def num_badge(x, y, n, r=9):
    d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=RED)
    txt(x, y - 6.5, str(n), F("sans_b", 10), fill=(255, 255, 255), anchor="ma")


# ------------------------------------------------------------ SVG helpers
# Scenes are authored in a 400x300 canvas and slice-cropped to each art box.

def _f(v):
    return "%.1f" % v


def R(x, y, w, h, fill, op=1.0):
    return ('<rect x="%s" y="%s" width="%s" height="%s" fill="%s" opacity="%s"/>'
            % (_f(x), _f(y), _f(w), _f(h), fill, op))


def RR(x, y, w, h, r, fill, op=1.0):
    return ('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" '
            'opacity="%s"/>' % (_f(x), _f(y), _f(w), _f(h), _f(r), fill, op))


def C(cx, cy, r, fill, op=1.0):
    return '<circle cx="%s" cy="%s" r="%s" fill="%s" opacity="%s"/>' % (
        _f(cx), _f(cy), _f(r), fill, op)


def E(cx, cy, rx, ry, fill, op=1.0):
    return ('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="%s" opacity="%s"/>'
            % (_f(cx), _f(cy), _f(rx), _f(ry), fill, op))


def P(pts, fill, op=1.0):
    return '<polygon points="%s" fill="%s" opacity="%s"/>' % (
        " ".join("%s,%s" % (_f(x), _f(y)) for x, y in pts), fill, op)


def PA(dd, fill, stroke=None, sw=0, op=1.0):
    s = '<path d="%s" fill="%s" opacity="%s"' % (dd, fill, op)
    if stroke:
        s += (' stroke="%s" stroke-width="%s" stroke-linecap="round" '
              'stroke-linejoin="round"' % (stroke, sw))
    return s + "/>"


def L(x1, y1, x2, y2, stroke, sw=4, op=1.0):
    return ('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" '
            'stroke-width="%s" stroke-linecap="round" opacity="%s"/>'
            % (_f(x1), _f(y1), _f(x2), _f(y2), stroke, sw, op))


def T(x, y, s, size=20, fill="#f2ede0", anchor="middle", weight="bold"):
    from xml.sax.saxutils import escape
    return ('<text x="%s" y="%s" text-anchor="%s" font-family="DejaVu Sans, '
            'sans-serif" font-size="%s" font-weight="%s" fill="%s">%s</text>'
            % (_f(x), _f(y), anchor, size, weight, fill, escape(str(s))))


def grad(uid, top, bottom):
    return ('<defs><linearGradient id="%s" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0" stop-color="%s"/><stop offset="1" '
            'stop-color="%s"/></linearGradient></defs>'
            '<rect width="400" height="300" fill="url(#%s)"/>'
            % (uid, top, bottom, uid))


def gshadow(cx, cy, rx, ry, tint, op=0.30):
    return E(cx, cy, rx, ry, tint, op)


def puffs(cx, cy, r, color, seed=3, spread=2.6, op=0.9):
    rng = random.Random(seed)
    out = []
    for i in range(7):
        t = i / 6.0 - 0.5
        px = cx + t * r * spread
        py = cy + rng.uniform(-0.16, 0.16) * r - abs(t) * r * 0.22
        pr = r * rng.uniform(0.62, 1.05) * (1 - abs(t) * 0.25)
        out.append(C(px, py, pr, color, op))
    return "".join(out)


def flame(cx, base, w, h, fill):
    dd = ('M%s,%s C %s,%s %s,%s %s,%s C %s,%s %s,%s %s,%s Z'
          % (_f(cx - w / 2), _f(base), _f(cx - w / 2), _f(base - h * 0.45),
             _f(cx - w * 0.16), _f(base - h * 0.60), _f(cx + w * 0.14),
             _f(base - h), _f(cx + w * 0.36), _f(base - h * 0.58),
             _f(cx + w / 2), _f(base - h * 0.40), _f(cx + w / 2), _f(base)))
    return PA(dd, fill)


def star(cx, cy, ro, ri, n=12, rot=-90):
    pts = []
    for i in range(n * 2):
        r = ro if i % 2 == 0 else ri
        a = math.radians(rot + i * 180.0 / n)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def person(cx, base_y, h, color="#1a2332"):
    bw = h * 0.21
    hr = h * 0.115
    sy = base_y - h * 0.60
    body = ('M%s,%s L%s,%s A%s,%s 0 0 1 %s,%s L%s,%s Z'
            % (_f(cx - bw), _f(base_y), _f(cx - bw), _f(sy), _f(bw), _f(bw),
               _f(cx + bw), _f(sy), _f(cx + bw), _f(base_y)))
    return PA(body, color) + C(cx, sy - bw - hr * 0.55, hr, color)


def seated(cx, table_y, h, color="#1a2332"):
    bw = h * 0.30
    dome = ('M%s,%s A%s,%s 0 0 1 %s,%s Z'
            % (_f(cx - bw), _f(table_y), _f(bw), _f(bw * 0.92),
               _f(cx + bw), _f(table_y)))
    hr = h * 0.17
    return PA(dome, color) + C(cx, table_y - bw * 0.92 - hr * 0.62, hr, color)


def flagpole_flag(x, y_top, w, h, c1, c2=None):
    out = [L(x, y_top - 5, x, y_top + h + 34, "#1a2332", 3.5)]
    cloth = ('M%s,%s C %s,%s %s,%s %s,%s C %s,%s %s,%s %s,%s Z'
             % (_f(x), _f(y_top), _f(x + w * 0.32), _f(y_top - h * 0.22),
                _f(x + w * 0.68), _f(y_top + h * 0.20), _f(x + w),
                _f(y_top - h * 0.05), _f(x + w * 0.68), _f(y_top + h * 0.86),
                _f(x + w * 0.32), _f(y_top + h * 0.52), _f(x),
                _f(y_top + h * 0.68)))
    out.append(PA(cloth, c1))
    if c2:
        band = ('M%s,%s C %s,%s %s,%s %s,%s C %s,%s %s,%s %s,%s Z'
                % (_f(x), _f(y_top + h * 0.52), _f(x + w * 0.32),
                   _f(y_top + h * 0.34), _f(x + w * 0.68), _f(y_top + h * 0.68),
                   _f(x + w), _f(y_top + h * 0.55), _f(x + w * 0.68),
                   _f(y_top + h * 0.86), _f(x + w * 0.32), _f(y_top + h * 0.52),
                   _f(x), _f(y_top + h * 0.68)))
        out.append(PA(band, c2, op=0.95))
    return "".join(out)


def burst(cx, cy, scale=1.0):
    out = [P(star(cx, cy, 62 * scale, 31 * scale), "#e2703a"),
           P(star(cx, cy, 44 * scale, 22 * scale, rot=-74), "#f09a4e"),
           P(star(cx, cy, 27 * scale, 14 * scale, rot=-98), "#f7d774"),
           C(cx, cy, 11 * scale, "#fdf3d0")]
    rng = random.Random(int(cx + cy))
    for _ in range(10):
        a = rng.uniform(-0.4, math.pi + 0.4)
        r = rng.uniform(58, 80) * scale
        out.append(C(cx + r * math.cos(a), cy + r * math.sin(a) * 0.72,
                     rng.uniform(1.2, 2.4) * scale, "#f7d774", 0.9))
    return "".join(out)


# ------------------------------------------------------------ scenes (400x300)

def sc_ship():
    """1 - container ship under a pale sky, two-tone sea."""
    out = [grad("g1", "#dcebf2", "#f6efdd")]
    out.append(C(336, 44, 20, "#f2c14e", 0.85))
    out.append(puffs(84, 44, 13, "#ffffff", seed=21, op=0.95))
    out.append(puffs(268, 30, 10, "#ffffff", seed=22, op=0.9))
    out.append(R(0, 196, 400, 104, "#2f6f8f"))
    out.append(R(0, 240, 400, 60, "#27607e"))
    out.append(gshadow(200, 248, 158, 9, "#1d4e66", 0.45))
    out.append(P([(56, 198), (344, 198), (322, 238), (80, 238)], "#22314a"))
    out.append(P([(80, 238), (322, 238), (314, 249), (88, 249)], "#b33a2b"))
    out.append(R(56, 192, 288, 6, "#3a4f6e"))
    boxes = ["#c8553d", "#3d7ea6", "#d9a441", "#5b8c5a", "#7a5fa0", "#c8553d"]
    for row in range(3):
        y = 192 - (row + 1) * 24
        n = 5 if row < 2 else 4
        for i in range(n):
            x = 74 + i * 41 + (10 if row == 2 else 0)
            out.append(RR(x, y, 37, 21, 2, boxes[(i + row * 2) % 6]))
            out.append(R(x + 4, y + 3, 29, 3, "#ffffff", 0.18))
    out.append(R(292, 118, 34, 74, "#eef0ea"))
    out.append(R(292, 118, 34, 9, "#c8553d"))
    for wy in (134, 148, 162):
        out.append(R(297, wy, 24, 6, "#1a2332"))
    out.append(R(306, 104, 6, 14, "#1a2332"))
    foam = []
    for fx in range(8, 400, 24):
        foam.append('M%s,254 A12,5 0 0 1 %s,254' % (_f(fx), _f(fx + 24)))
    out.append(PA(" ".join(foam), "none", stroke="#dceef5", sw=3, op=0.8))
    return "".join(out)


def sc_summit_docs():
    """2 - two leaders at a table, documents, one text struck through in red."""
    out = [R(0, 0, 400, 300, "#e9dfc9"), R(0, 0, 400, 198, "#eee2c8"),
           R(0, 198, 400, 102, "#b39c72"), R(0, 192, 400, 6, "#c8b184")]
    out.append(R(26, 118, 348, 80, "#e2d2aa"))
    out.append(R(26, 118, 348, 5, "#cbb384"))
    out.append(flagpole_flag(196, 26, 52, 32, "#35507a", "#f7f2e7"))
    out.append(gshadow(200, 254, 176, 12, "#7d6440", 0.35))
    out.append(seated(128, 204, 92, "#1a2332"))
    out.append(seated(272, 204, 92, "#1a2332"))
    out.append(P([(48, 198), (352, 198), (374, 224), (26, 224)], "#7a4a35"))
    out.append(R(26, 224, 348, 26, "#5f3826"))
    out.append(R(26, 224, 348, 5, "#8a5a3b"))
    # documents on the tabletop
    for px in (86, 236):
        out.append(RR(px, 200, 62, 17, 2, "#fdfcf6", 0.97))
        for j in range(2):
            out.append(R(px + 7, 205 + j * 6, 48, 2.6, "#9aa2ac"))
    # red strike + added line on the right-hand document
    out.append(L(241, 214, 293, 203, "#b33a2b", 3))
    out.append(R(241, 215, 40, 3.2, "#b33a2b"))
    out.append(RR(112, 206, 22, 7, 2, "#f7f2e7", 0.95))
    out.append(RR(258, 206, 22, 7, 2, "#f7f2e7", 0.95))
    # pens
    out.append(L(160, 210, 172, 204, "#8a6a24", 2.5))
    out.append(L(238, 204, 226, 210, "#8a6a24", 2.5))
    return "".join(out)


def sc_summit_flags():
    """3 - three delegations, flags behind, long table."""
    out = [R(0, 0, 400, 300, "#e7dcc2"), R(0, 0, 400, 198, "#ece0c4"),
           R(0, 198, 400, 102, "#b39c72"), R(0, 192, 400, 6, "#c8b184")]
    out.append(R(26, 120, 348, 78, "#dfcfa6"))
    out.append(R(26, 120, 348, 5, "#cbb384"))
    out.append(flagpole_flag(66, 30, 56, 34, "#3d7ea6", "#f2c14e"))
    out.append(flagpole_flag(176, 30, 56, 34, "#c8553d", "#f7f2e7"))
    out.append(flagpole_flag(286, 30, 56, 34, "#f7f2e7", "#c8553d"))
    out.append(gshadow(200, 254, 176, 12, "#7d6440", 0.35))
    for cx in (96, 200, 304):
        out.append(seated(cx, 204, 92, "#1a2332"))
    out.append(P([(44, 198), (356, 198), (378, 224), (22, 224)], "#7a4a35"))
    out.append(R(22, 224, 356, 26, "#5f3826"))
    out.append(R(22, 224, 356, 5, "#8a5a3b"))
    for cx in (96, 200, 304):
        out.append(RR(cx - 12, 206, 24, 7, 2, "#f7f2e7", 0.95))
        out.append(R(cx + 20, 200, 3.4, 8, "#d9e4e6"))
    return "".join(out)


def sc_airbase():
    """4 - dusk airfield: runway, parked jets, a strike burst over a hangar."""
    out = [grad("g4", "#463a5e", "#d98a54")]
    rng = random.Random(5)
    for _ in range(14):
        out.append(C(rng.uniform(6, 394), rng.uniform(4, 60),
                     rng.uniform(0.8, 1.5), "#ffffff", 0.55))
    out.append(puffs(268, 62, 24, "#57465e", seed=52, spread=2.6))
    out.append(puffs(330, 82, 19, "#6e5a6e", seed=53))
    # hangar + burst
    out.append(PA('M238,196 L238,150 A42,30 0 0 1 322,150 L322,196 Z', "#2c2440"))
    out.append(R(232, 192, 96, 8, "#241c33"))
    out.append(burst(292, 96, 0.92))
    # runway
    out.append(R(0, 216, 400, 84, "#241f31"))
    out.append(R(0, 210, 400, 8, "#3a3348"))
    for dx in range(14, 400, 42):
        out.append(R(dx, 250, 22, 4, "#e8e2d2", 0.85))
    # two jets on the apron
    for jx, jy, s in ((66, 196, 1.0), (150, 206, 0.8)):
        out.append(gshadow(jx + 26 * s, jy + 12 * s, 34 * s, 4 * s, "#171224", 0.5))
        out.append(P([(jx, jy), (jx + 46 * s, jy), (jx + 58 * s, jy + 4 * s),
                      (jx + 46 * s, jy + 8 * s), (jx, jy + 8 * s)], "#12101f"))
        out.append(P([(jx + 20 * s, jy), (jx + 30 * s, jy - 9 * s),
                      (jx + 34 * s, jy)], "#12101f"))
        out.append(P([(jx + 2 * s, jy), (jx - 5 * s, jy - 8 * s),
                      (jx + 7 * s, jy)], "#12101f"))
        out.append(C(jx + 38 * s, jy + 3 * s, 2.2 * s, "#f2c14e", 0.9))
    return "".join(out)


def sc_chart_up():
    """5 - dark exchange panel, rising bars + line, GDP label."""
    out = [R(0, 0, 400, 300, "#141d2c")]
    for gx in range(52, 400, 58):
        out.append(L(gx, 20, gx, 258, "#26334a", 2))
    for gy in (66, 122, 178):
        out.append(L(28, gy, 372, gy, "#26334a", 2))
    vals = [0.30, 0.44, 0.60, 0.86]
    for i, v in enumerate(vals):
        bh = 190 * v
        out.append(R(56 + i * 62, 258 - bh, 40, bh,
                     "#3d7ea6" if i < 3 else "#35b57a"))
    pts = [(52, 208), (128, 182), (204, 148), (276, 110), (334, 66)]
    dd = "M" + " L".join("%s,%s" % (_f(x), _f(y)) for x, y in pts)
    out.append(PA(dd, "none", stroke="#35b57a", sw=6))
    out.append(P([(336, 50), (336, 80), (308, 70)], "#35b57a"))
    out.append(C(334, 66, 6.5, "#35b57a"))
    out.append(C(334, 66, 3, "#f2ede0"))
    out.append(L(28, 258, 366, 258, "#3c4c68", 3))
    out.append(T(30, 44, "US GDP", 30, "#f2ede0", anchor="start"))
    out.append(T(364, 284, "Q3 · REVISED UP", 12, "#93a5bd", anchor="end",
                 weight="normal"))
    return "".join(out)


def sc_chart_dip():
    """6 - plunge and recovery: red down-leg, green snap-back, -1,100 tag."""
    out = [R(0, 0, 400, 300, "#141d2c")]
    for gx in range(52, 400, 58):
        out.append(L(gx, 20, gx, 258, "#26334a", 2))
    for gy in (66, 122, 178):
        out.append(L(28, gy, 372, gy, "#26334a", 2))
    pts = [(36, 84), (104, 108), (168, 218), (224, 186), (292, 118), (360, 92)]
    area = pts + [(360, 258), (36, 258)]
    out.append(P(area, "#e05a4e", 0.13))
    for i in range(len(pts) - 1):
        col = "#e05a4e" if i < 2 else "#35b57a"
        out.append(L(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], col, 6))
    out.append(C(168, 218, 8, "#e05a4e"))
    out.append(C(168, 218, 3.5, "#f2ede0"))
    out.append(C(360, 92, 6.5, "#35b57a"))
    out.append(RR(120, 234, 96, 24, 4, "#e05a4e"))
    out.append(T(168, 251, "-1,100 PTS", 14, "#ffffff"))
    out.append(L(28, 258, 372, 258, "#3c4c68", 3))
    out.append(T(30, 44, "DOW JONES", 26, "#f2ede0", anchor="start"))
    return "".join(out)


def sc_rocket():
    """7 - dawn launch: tower, plume, smoke banks, station module aloft."""
    out = [grad("g7", "#20365e", "#f0a35e")]
    rng = random.Random(7)
    for _ in range(22):
        out.append(C(rng.uniform(6, 394), rng.uniform(6, 110),
                     rng.uniform(0.8, 1.8), "#ffffff", 0.7))
    # Tiangong module, small in the dawn sky
    out.append(R(296, 52, 34, 15, "#d8dee2"))
    out.append(R(268, 56, 26, 7, "#35507a"))
    out.append(R(332, 56, 26, 7, "#35507a"))
    out.append(C(313, 59, 3.4, "#f2c14e"))
    out.append(R(0, 262, 400, 38, "#2c2340"))
    out.append(gshadow(200, 272, 128, 8, "#191430", 0.4))
    # launch tower
    out.append(R(140, 128, 9, 134, "#1a2332"))
    out.append(R(124, 128, 42, 8, "#1a2332"))
    out.append(R(149, 166, 20, 6, "#1a2332"))
    out.append(R(149, 202, 20, 6, "#1a2332"))
    # rocket
    cx = 204
    out.append(PA('M%s,58 C %s,84 %s,100 %s,118 L%s,196 L%s,196 L%s,118 '
                  'C %s,100 %s,84 %s,58 Z'
                  % (_f(cx), _f(cx - 20), _f(cx - 23), _f(cx - 23),
                     _f(cx - 23), _f(cx + 23), _f(cx + 23), _f(cx + 23),
                     _f(cx + 20), _f(cx)), "#f4ecd9"))
    out.append(PA('M%s,104 C %s,80 %s,66 %s,58 C %s,66 %s,80 %s,104 '
                  'C %s,96 %s,96 %s,104 Z'
                  % (_f(cx - 23), _f(cx - 18), _f(cx - 8), _f(cx),
                     _f(cx + 8), _f(cx + 18), _f(cx + 23), _f(cx + 10),
                     _f(cx - 10), _f(cx - 23)), "#b33a2b"))
    out.append(C(cx, 132, 10, "#c8b184"))
    out.append(C(cx, 132, 7.2, "#35507a"))
    out.append(C(cx, 129, 2.8, "#9fc3d9"))
    out.append(P([(cx - 23, 168), (cx - 44, 214), (cx - 23, 196),
                  (cx - 23, 182)], "#b33a2b"))
    out.append(P([(cx + 23, 168), (cx + 44, 214), (cx + 23, 196),
                  (cx + 23, 182)], "#b33a2b"))
    out.append(R(cx - 23, 188, 46, 8, "#1a2332"))
    out.append(flame(cx, 262, 56, 62, "#e2703a"))
    out.append(flame(cx, 258, 38, 50, "#f09a4e"))
    out.append(flame(cx, 252, 22, 36, "#f7d774"))
    out.append(puffs(118, 268, 24, "#b39a90", seed=11))
    out.append(puffs(292, 270, 26, "#cbb7a8", seed=12))
    out.append(puffs(204, 282, 30, "#8d7683", seed=13))
    return "".join(out)


def sc_missile():
    """8 - missile on a road transporter, crew figure for scale."""
    out = [grad("g8", "#e8e2cf", "#d9cdb2")]
    out.append(R(0, 236, 400, 64, "#a5936f"))
    out.append(R(0, 228, 400, 9, "#b7a67f"))
    out.append(gshadow(200, 244, 168, 10, "#7d6f52", 0.4))
    # launcher bed + supports
    out.append(R(52, 208, 268, 12, "#4c5548"))
    out.append(P([(86, 208), (104, 208), (96, 188), (80, 188)], "#3d463c"))
    out.append(P([(238, 208), (256, 208), (264, 188), (248, 188)], "#3d463c"))
    # missile body, nose to the right, slightly raised
    out.append(PA('M64,182 L286,168 A10,10 0 0 1 286,190 L64,196 '
                  'A14,12 0 0 1 64,182 Z', "#6e7263"))
    out.append(P([(286, 168), (330, 174), (338, 179), (330, 184), (286, 190)],
                 "#b33a2b"))
    out.append(R(120, 172, 10, 22, "#596052"))
    out.append(R(196, 169, 10, 22, "#596052"))
    out.append(P([(70, 182), (50, 164), (62, 162), (80, 176)], "#596052"))
    out.append(P([(70, 190), (50, 206), (62, 208), (80, 194)], "#596052"))
    # cab at the front
    out.append(R(322, 186, 46, 34, "#55604f"))
    out.append(P([(368, 192), (382, 200), (382, 220), (368, 220)], "#4c5548"))
    out.append(R(330, 192, 16, 11, "#9fc3d9"))
    out.append(R(322, 178, 8, 10, "#3d463c"))
    # wheels
    for wx in (84, 128, 252, 344):
        out.append(C(wx, 226, 13, "#23282a"))
        out.append(C(wx, 226, 6, "#8a8f84"))
    # crew figure + dust
    out.append(person(382, 244, 52, "#2c332a"))
    out.append(puffs(38, 232, 13, "#cbb894", seed=81, op=0.8))
    out.append(puffs(70, 240, 10, "#cbb894", seed=82, op=0.7))
    return "".join(out)


def sc_refinery():
    """9 - refinery: banded stacks, tanks, pipe bridge, one stack alight."""
    out = [grad("g9", "#e8d9b8", "#d9c9a8")]
    out.append(R(0, 246, 400, 54, "#9a8a68"))
    out.append(R(0, 238, 400, 9, "#b3a37e"))
    out.append(gshadow(200, 256, 168, 9, "#7d6f52", 0.35))
    # storage tanks
    for tx in (252, 322):
        out.append(R(tx, 182, 58, 64, "#e3dcc8"))
        out.append(E(tx + 29, 182, 29, 7, "#f2ecd9"))
        out.append(R(tx, 202, 58, 8, "#b33a2b"))
        out.append(R(tx, 182, 6, 64, "#cfc4a6"))
    # banded stacks
    for sx, sy, sh in ((56, 104, 142), (106, 84, 162), (156, 116, 130)):
        out.append(R(sx, sy, 19, sh, "#efe6d0"))
        by = sy + 10
        while by < sy + sh - 8:
            out.append(R(sx, by, 19, 10, "#c8553d"))
            by += 27
        out.append(R(sx - 2, sy - 7, 23, 8, "#4a3f30"))
        out.append(puffs(sx + 10, sy - 20, 12, "#d8cbb2", seed=sx, op=0.9))
    # the tall stack burns
    out.append(flame(115, 66, 30, 44, "#e2703a"))
    out.append(flame(115, 64, 19, 32, "#f09a4e"))
    out.append(flame(115, 62, 10, 20, "#f7d774"))
    out.append(puffs(150, 44, 17, "#6e6258", seed=91, spread=2.2, op=0.85))
    out.append(puffs(196, 58, 14, "#7d7268", seed=92, spread=2.0, op=0.8))
    # pipe bridge + shed
    out.append(R(48, 198, 150, 7, "#8a7a5c"))
    out.append(R(52, 205, 5, 41, "#8a7a5c"))
    out.append(R(190, 205, 5, 41, "#8a7a5c"))
    out.append(R(206, 216, 34, 30, "#b3a37e"))
    out.append(P([(206, 216), (240, 216), (233, 205), (213, 205)], "#8a7a5c"))
    return "".join(out)


def sc_mine():
    """10 - hillside gold mine: dark adit, rain, flood water rising."""
    out = [grad("g10", "#8fa0ae", "#c9c2ac")]
    # rain field
    rng = random.Random(10)
    for gx in range(10, 396, 22):
        for gy in (26, 74, 122):
            x = gx + rng.uniform(-5, 5)
            y = gy + rng.uniform(-9, 9)
            out.append(L(x, y, x - 6, y + 20, "#d7e4ec", 2.6, 0.55))
    # hill mass
    out.append(PA('M0,300 L0,196 C 90,120 150,84 226,80 C 300,84 356,128 '
                  '400,176 L400,300 Z', "#8a7a52"))
    out.append(PA('M0,300 L0,232 C 110,178 260,168 400,214 L400,300 Z',
                  "#77683f"))
    # spoil heap + headframe timbers
    out.append(P([(96, 236), (150, 236), (136, 210), (110, 210)], "#6b5c36"))
    out.append(L(238, 118, 238, 168, "#4a3f30", 6))
    out.append(L(292, 118, 292, 168, "#4a3f30", 6))
    out.append(L(232, 118, 298, 118, "#4a3f30", 6))
    out.append(L(238, 168, 292, 126, "#4a3f30", 4))
    out.append(L(292, 168, 238, 126, "#4a3f30", 4))
    # the adit: dark arch mouth with timber frame
    out.append(PA('M196,238 L196,176 A34,30 0 0 1 264,176 L264,238 Z', "#241d12"))
    out.append(PA('M206,238 L206,182 A24,22 0 0 1 254,182 L254,238 Z', "#120e07"))
    out.append(R(188, 168, 84, 9, "#5f4c2c"))
    out.append(R(188, 168, 9, 70, "#5f4c2c"))
    out.append(R(263, 168, 9, 70, "#5f4c2c"))
    out.append(C(230, 196, 3.4, "#f2c14e", 0.95))   # a lamp still burning
    # flood water over the bottom
    out.append(R(0, 252, 400, 48, "#4d7186"))
    out.append(R(0, 252, 400, 7, "#6d93a8"))
    for wx in range(16, 400, 52):
        out.append(PA('M%s,272 A13,5 0 0 1 %s,272'
                      % (_f(wx), _f(wx + 26)), "none", stroke="#a9c6de",
                      sw=2.6, op=0.75))
        out.append(PA('M%s,288 A13,5 0 0 1 %s,288'
                      % (_f(wx + 18), _f(wx + 44)), "none", stroke="#a9c6de",
                      sw=2.6, op=0.6))
    out.append(R(196, 246, 68, 8, "#39566a", 0.65))  # adit sill under water
    return "".join(out)


def sc_storm():
    """11 - storm over rooftops: slate clouds, slanting rain, two bolts."""
    out = [grad("g11", "#46536c", "#232c40")]
    out.append(R(0, 258, 400, 42, "#141d2c"))
    for hx, hw, hh in ((16, 76, 30), (124, 96, 40), (252, 76, 26), (332, 60, 34)):
        out.append(P([(hx - 6, 262), (hx + hw / 2, 262 - hh),
                      (hx + hw + 6, 262)], "#141d2c"))
        out.append(R(hx, 262 - hh + 12, hw, 44, "#141d2c"))
        out.append(C(hx + hw * 0.32, 268, 2.6, "#f2c14e", 0.95))
        out.append(C(hx + hw * 0.68, 276, 2.6, "#f2c14e", 0.8))
    out.append(R(0, 288, 400, 12, "#2c3a52"))
    out.append(E(104, 293, 40, 3, "#54677f", 0.7))
    out.append(E(292, 294, 48, 3, "#54677f", 0.7))
    rng = random.Random(9)
    for gx in range(10, 396, 17):
        for gy in (126, 172, 218):
            x = gx + rng.uniform(-4, 4)
            y = gy + rng.uniform(-8, 8)
            out.append(L(x, y, x - 6, y + 20, "#a9c6de", 2.6, 0.6))
    out.append(puffs(96, 58, 30, "#5d6c86", seed=31, spread=2.2))
    out.append(puffs(232, 44, 35, "#667691", seed=32, spread=2.2))
    out.append(puffs(334, 64, 26, "#5d6c86", seed=33, spread=2.0))
    out.append(puffs(160, 80, 31, "#333f55", seed=34, spread=2.4))
    out.append(puffs(302, 88, 27, "#333f55", seed=35, spread=2.2))
    out.append(P([(208, 96), (182, 158), (198, 158), (172, 218),
                  (214, 142), (196, 142), (222, 96)], "#f7d774"))
    out.append(P([(318, 104), (302, 144), (314, 144), (296, 184),
                  (328, 132), (312, 132), (330, 104)], "#f7d774", 0.75))
    return "".join(out)


def sc_barrels():
    """12 - ordnance barrels in a yard, controlled burst behind."""
    out = [grad("g12", "#5d5470", "#c99a68")]
    out.append(puffs(238, 56, 24, "#57465e", seed=55, spread=2.6, op=0.9))
    out.append(R(0, 240, 400, 60, "#6e6250"))
    out.append(R(0, 232, 400, 9, "#84765e"))
    out.append(burst(246, 128, 1.05))
    # fence posts behind the barrels
    for fx in range(24, 400, 44):
        out.append(R(fx, 196, 5, 40, "#4a4238"))
    out.append(R(0, 204, 400, 4, "#4a4238"))
    out.append(R(0, 220, 400, 4, "#4a4238"))
    # barrels, front row
    for bx, by, bw, bh in ((52, 168, 56, 74), (122, 178, 50, 64),
                           (298, 182, 48, 60)):
        out.append(gshadow(bx + bw / 2, by + bh + 4, bw * 0.62, 5, "#4c4234", 0.4))
        out.append(R(bx, by, bw, bh, "#7d6642"))
        out.append(E(bx + bw / 2, by, bw / 2, 6, "#97835c"))
        out.append(R(bx, by + bh * 0.30, bw, 6, "#5f4c2c"))
        out.append(R(bx, by + bh * 0.62, bw, 6, "#5f4c2c"))
        out.append(R(bx, by + bh * 0.44, bw, 7, "#b33a2b"))
        out.append(R(bx + 4, by, 5, bh, "#ffffff", 0.14))
    out.append(person(196, 246, 54, "#2c2620"))
    return "".join(out)


def sc_chip():
    """13 - sovereign tech: circuit board, gold traces, euro chip."""
    out = [grad("g13", "#17452f", "#1e5a3c")]
    # circuit traces: right-angled gold runs with node dots
    traces = [
        [(8, 40), (92, 40), (92, 84), (140, 84)],
        [(8, 250), (70, 250), (70, 206), (138, 206)],
        [(392, 56), (316, 56), (316, 96), (262, 96)],
        [(392, 236), (330, 236), (330, 200), (264, 200)],
        [(52, 8), (52, 60)], [(356, 292), (356, 244)],
        [(150, 292), (150, 238)], [(238, 8), (238, 56)],
    ]
    for tr in traces:
        dd = "M" + " L".join("%s,%s" % (_f(x), _f(y)) for x, y in tr)
        out.append(PA(dd, "none", stroke="#c9a84c", sw=3.4, op=0.85))
        ex, ey = tr[-1]
        out.append(C(ex, ey, 5, "#c9a84c", 0.9))
        out.append(C(ex, ey, 2.2, "#f7e7bd"))
    out.append(E(200, 150, 108, 88, "#f2c14e", 0.16))   # glow
    # pins
    for i in range(5):
        px = 152 + i * 24
        out.append(R(px, 84, 9, 18, "#c9a84c"))
        out.append(R(px, 198, 9, 18, "#c9a84c"))
    for i in range(4):
        py = 108 + i * 24
        out.append(R(128, py, 18, 9, "#c9a84c"))
        out.append(R(254, py, 18, 9, "#c9a84c"))
    # chip body
    out.append(RR(146, 102, 108, 96, 8, "#22314a"))
    out.append(RR(146, 102, 108, 96, 8, "none"))
    out.append(RR(158, 114, 84, 72, 5, "#2e4258"))
    out.append(T(200, 168, "\u20ac", 56, "#f7e7bd"))
    out.append(T(200, 226, "EU TECH FUND", 11, "#cfe3d4", weight="normal"))
    return "".join(out)


SCENES = {1: sc_ship, 2: sc_summit_docs, 3: sc_summit_flags, 4: sc_airbase,
          5: sc_chart_up, 6: sc_chart_dip, 7: sc_rocket, 8: sc_missile,
          9: sc_refinery, 10: sc_mine, 11: sc_storm, 12: sc_barrels,
          13: sc_chip}


def scene_png(num, bw, bh):
    """Render scene `num` slice-cropped from the 400x300 canvas to bw x bh px."""
    inner = SCENES[num]()
    a = bw / float(bh)
    if a > 400.0 / 300.0:
        vh = 400.0 / a
        vb = "0 %s 400 %s" % (_f((300 - vh) / 2), _f(vh))
    else:
        vw = 300.0 * a
        vb = "%s 0 %s 300" % (_f((400 - vw) / 2), _f(vw))
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
           'viewBox="%s" preserveAspectRatio="none">%s</svg>'
           % (bw, bh, vb, inner))
    raw = cairosvg.svg2png(bytestring=svg.encode("utf-8"),
                           output_width=bw, output_height=bh)
    return Image.open(io.BytesIO(raw)).convert("RGB")


# ------------------------------------------------------------ world map
# Own TopoJSON decode: delta arcs -> lon/lat rings (Natural Earth, public domain).

def load_land_rings():
    topo = json.load(open(os.path.expanduser(
        "~/workspace/news-image-kit/data/land-110m.json")))
    sx, sy = topo["transform"]["scale"]
    tx, ty = topo["transform"]["translate"]
    arcs = []
    for arc in topo["arcs"]:
        pts, qx, qy = [], 0, 0
        for dx, dy in arc:
            qx += dx
            qy += dy
            pts.append((tx + sx * qx, ty + sy * qy))
        arcs.append(pts)

    def arc_pts(i):
        return list(arcs[i]) if i >= 0 else list(reversed(arcs[~i]))

    rings = []

    def walk(coords):
        if isinstance(coords[0], int):
            ring = []
            for i in coords:
                pts = arc_pts(i)
                if ring and pts and ring[-1] == pts[0]:
                    pts = pts[1:]
                ring.extend(pts)
            rings.append(ring)
        else:
            for part in coords:
                walk(part)

    walk(topo["objects"]["land"]["geometries"][0]["arcs"])
    return rings


def _in_ring(lon, lat, ring):
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > lat) != (yj > lat):
            if lon < xi + (lat - yi) / (yj - yi) * (xj - xi):
                inside = not inside
        j = i
    return inside


def land_dots(step_lon=4.0, step_lat=6.4, lat_top=80.0, lat_bot=-56.0):
    rings = load_land_rings()
    boxes = []
    for r in rings:
        xs = [p[0] for p in r]
        ys = [p[1] for p in r]
        boxes.append((min(xs), min(ys), max(xs), max(ys), r))
    dots = []
    row = 0
    lat = lat_top - step_lat / 2
    while lat > lat_bot:
        lon = -180.0 + (step_lon / 2 if row % 2 else 0.0)
        while lon < 180.0:
            hit = False
            for x0, y0, x1, y1, r in boxes:
                if x0 <= lon <= x1 and y0 <= lat <= y1 and _in_ring(lon, lat, r):
                    hit = not hit
            if hit:
                dots.append((lon, lat))
            lon += step_lon
        lat -= step_lat
        row += 1
    return dots


# ------------------------------------------------------------ stories
# (num, region tag, headline, summary, chip kind, chip sources) — verbatim
# from the verified set in render.py.
PANELS = [
    (1, "US · TRADE",
     "US proposes new tariffs on 14 economies over 'excess capacity'",
     "The US Trade Representative proposed Section 301 duties on 14 trading "
     "partners after an eight-month probe, the highest rates aimed at China; "
     "the EU said it strongly rejects the basis of the plan.",
     "C", "REUTERS, AP, BBC"),
    (2, "US · NATO",
     "Trump rewrites joint NATO statement after Rutte talks",
     "Hours after a joint statement with NATO chief Mark Rutte urged Russia "
     "alone not to widen the Ukraine war, Trump posted his own version "
     "adding Ukraine to the warning; NATO said the agreed text named Russia only.",
     "C", "REUTERS, POLITICO"),
    (3, "UAE · UKRAINE TALKS",
     "Abu Dhabi peace talks end with no progress on territory",
     "Trilateral talks between Ukraine, Russia and the US closed without a "
     "breakthrough as Moscow held its territorial line, while Russian "
     "strikes again targeted Ukraine's energy grid.",
     "C", "REUTERS, NEXUS EUROPA"),
    (4, "UKRAINE · WAR",
     "Ukraine says strike on Russian air base damaged five planes",
     "Kyiv said its forces hit a major Russian air base, damaging five "
     "aircraft, and struck two oil refineries in Russia's Samara region "
     "in a deep-strike campaign.",
     "C", "REUTERS"),
    (5, "US · ECONOMY",
     "US growth revised sharply higher; inflation gauge rises to 3.8%",
     "Third-quarter GDP was revised up on strong consumer spending and AI "
     "investment, while October PCE inflation rose to 3.8% year on year, "
     "cementing bets on a December Fed rate hike.",
     "O", "COMMERCE DEPT, REUTERS"),
    (6, "US · MARKETS",
     "Dow erases a 1,100-point plunge as AI sell-off bites",
     "A tech rout driven by doubts over AI spending dragged Wall Street "
     "toward correction before a late recovery: the Dow closed up 0.33%, "
     "while Nvidia fell 3.9% after sliding 8% intraday.",
     "C", "REUTERS"),
    (7, "CHINA · SPACE",
     "Shenzhou-24 carries Pakistan's first astronaut to Tiangong",
     "China launched Shenzhou-24 with payload specialist Muhammad Zeeshan "
     "Ali, the first foreign national chosen for the Tiangong station, "
     "alongside two Chinese taikonauts.",
     "C", "DW, SPACE POLICY ONLINE"),
    (8, "NORTH KOREA",
     "Kim calls for wider deployment of tactical nuclear weapons",
     "Touring a production facility, Kim Jong Un called for tactical "
     "nuclear weapons to be deployed more widely and declared North "
     "Korea's nuclear armament irreversible, KCNA reported.",
     "C", "REUTERS, KCNA"),
    (9, "THAILAND",
     "Explosion at Bangkok's Bangchak refinery injures nine",
     "A blast at the Phra Khanong refinery in eastern Bangkok at about "
     "14:45 local time sent black smoke over the capital, injured nine "
     "people and forced nearby residents to evacuate.",
     "C", "AFP, AL JAZEERA"),
    (10, "INDONESIA",
     "Flooded illegal gold mine kills 13 in West Java; 13 missing",
     "Heavy rain flooded an unauthorised gold mine near Pongkor, Bogor, "
     "trapping workers about 100 metres underground; rescuers recovered "
     "13 bodies as the search continued.",
     "C", "AL JAZEERA, BASARNAS"),
    (11, "US · WEATHER",
     "Thanksgiving storm knocks out power across the US East Coast",
     "A powerful storm disrupted the holiday with gusts up to 70 mph, "
     "cutting power to nearly one million customers; New York's Macy's "
     "parade was postponed and California braced for king tides.",
     "C", "REUTERS, BBC"),
    (12, "US · IOWA",
     "Army detonates 10,000 lb of ageing explosive at Iowa plant",
     "The US Army safely detonated 68 barrels of deteriorating lead azide "
     "at the Iowa Army Ammunition Plant after evacuations, calling the "
     "controlled blast a huge success.",
     "C", "REUTERS, USA TODAY"),
    (13, "EUROPE · TECH",
     "EU plans a \u20ac50 billion sovereign tech fund for quantum race",
     "EU officials intend to launch a \u20ac50 billion technology fund to "
     "rival the US and China in quantum technology, as part of a wider "
     "sovereign tech equity push.",
     "C", "DW, LAMEDITERRANEE"),
]

ONELINERS = [
    (14, "US proposes extra tariffs on Brazil, including a 10% duty on finished aircraft", "REUTERS"),
    (15, "S&P puts Nvidia on downgrade watch after CEO Huang's reinstatement", "REUTERS, S&P"),
    (16, "Poland urges NATO to shoot down Russian missiles over Ukraine", "DW"),
    (17, "Governor of Russia's Murmansk region held in pre-trial detention in graft probe", "REUTERS"),
    (18, "North Korea expels head of Swiss diplomatic office in sanctions row", "DW"),
    (19, "UN rights chief warns of growing risk of crimes against Palestinians in West Bank", "UN, REUTERS"),
    (20, "Amnesty urges ICC to investigate Gaza births policy as possible genocide", "AMNESTY, WIRES"),
    (21, "Israeli judges recommend dropping the most serious charges against Netanyahu", "REUTERS, AFP"),
    (22, "Egypt detains driver over Giza tanker inferno; MPs demand accountability", "REUTERS, AP"),
    (23, "Second federal judge blocks Trump's newest birthright-citizenship order", "REUTERS, AP"),
    (24, "Judge declines to extend ban on taxpayer-funded ads promoting Trump", "AP"),
    (25, "Ground-radar outage delays flights at Chicago O'Hare, FAA says", "REUTERS"),
    (26, "Kenyan cult leader serving 200 years convicted on new cruelty charges", "REUTERS"),
    (27, "Gukesh opens world chess title defence with a 38-move draw against Sindarov", "DW"),
    (28, "Sooryavanshi, 15, smashes List A record with a 28-ball century for India A", "DW"),
    (29, "China's industrial profit growth is the fastest in five months, official data show", "REUTERS, NBS"),
    (30, "Migrant arrivals in Spain's Canary Islands break the single-day record", "REUTERS, EFE"),
    (31, "US approves $622m European-funded F-16 support sale for Ukraine", "REUTERS, AP"),
    (32, "US appeals court lets administration keep freezing global health funds", "REUTERS, AP"),
    (33, "Russia attacks grain ships near Odesa as Kyiv shopping centre is hit", "REUTERS, AFP"),
    (34, "Japan orders Chinese vessels out of disputed Senkaku Islands waters", "KYODO, WIRES"),
    (35, "Global temperatures top 2\u00b0C above pre-industrial for six straight days, a first", "COPERNICUS"),
    (36, "Romania charges opposition leader George Simion with inciting election violence", "REUTERS, AFP"),
]

TIMELINE = [
    ("00:40", "KCNA: Kim orders wider tactical nuclear deployment"),
    ("02:05", "Shenzhou-24 lifts off for Tiangong station"),
    ("04:20", "Trump\u2013Rutte statement row erupts"),
    ("07:45", "Blast rocks Bangchak refinery, Bangkok"),
    ("13:30", "US GDP revised up; PCE at 3.8%"),
    ("14:30", "Section 301 tariff plan published"),
    ("17:30", "Abu Dhabi talks close, no progress"),
    ("21:00", "Dow closes up after erasing 1,100 pts"),
]

NUMBERS = [
    ("14", "economies face proposed US Section 301 tariffs"),
    ("$622m", "F-16 support sale for Ukraine approved"),
    ("3.8%", "October PCE inflation, year on year"),
    ("1,100", "Dow points erased, then recovered"),
    ("31", "killed in Giza tanker fire; driver held Thu"),
    ("13", "miners dead in West Java flood"),
]

DATE_LEFT_OUT = [
    "Iran says two tankers hit mines in Hormuz \u2014 Wed 25 Nov",
    "FCC clears SpaceX's million-satellite Starmind plan \u2014 Wed 25 Nov",
    "Giza tanker blast kills 31 \u2014 Wed 25 Nov; Thursday's news was the arrest (story 22)",
    "Duran Duran's Andy Taylor dies at 65 \u2014 Wed 25 Nov",
]
DATE_NOT_YET = [
    "Nvidia chief Jensen Huang testifies to the US Senate \u2014 3 Dec",
    "NATO foreign ministers meet in Brussels \u2014 2 Dec",
    "Dangote refinery shares list in Lagos \u2014 1 Dec",
]

# Map pins: (story num, lon, lat) — nudged where neighbours collide.
PINS = [(1, -84, 43), (3, 54, 24), (4, 32, 49), (7, 100, 40), (8, 127, 40),
        (9, 100, 13), (10, 107, -6), (11, -70, 36), (12, -96, 46),
        (13, 4, 50), (14, -52, -10), (17, 33, 69), (21, 38, 34),
        (22, 29, 27), (26, 37, 0), (28, 51, 25), (29, 112, 30),
        (30, -16, 28), (33, 30, 46), (34, 124, 25)]

REGIONS = [("North America", 12), ("Europe", 8), ("Asia", 7),
           ("Middle East", 5), ("Africa", 2), ("South America", 1),
           ("Global", 1)]

# ------------------------------------------------------------ layout
MX = 26
CW = 1024 - 2 * MX


def masthead():
    txt(MX, 8, "THE WORLD ON ONE PAGE", F("sans_b", 11), fill=RED)
    txt(MX + CW, 8, "36 STORIES · 6 CONTINENTS · EVERY ONE FROM THIS THURSDAY",
        F("sans_b", 9), fill=MUTE, anchor="ra")
    txt(MX + CW / 2, 21, "Thursday 26 November 2026", F("dejavu_b", 37),
        fill=INK, anchor="ma")
    hline(MX, 68, CW, INK, 2.5)
    hline(MX, 71.5, CW, INK, 1)


def strip_label(x, y, h, l1, l2):
    rect(x, y, 84, h, fill=RED)
    txt(x + 42, y + h / 2 - 11, l1, F("sans_b", 9.5), fill=(255, 255, 255),
        anchor="ma")
    txt(x + 42, y + h / 2 + 1, l2, F("sans_b", 9.5), fill=(255, 255, 255),
        anchor="ma")


def strip_timeline(y):
    strip_label(MX, y, 44, "THE DAY", "IN UTC")
    x0 = MX + 92
    colw = (CW - 92) / len(TIMELINE)
    for i, (tme, ev) in enumerate(TIMELINE):
        x = x0 + i * colw
        if i:
            line(x - 5, y + 2, x - 5, y + 40, RULE, 1)
        txt(x, y, tme, F("sans_b", 10.5), fill=INK)
        para(x, y + 14, ev, F("sans", 8), colw - 9, 10, fill=MUTE, max_lines=3)
    hline(MX, y + 48, CW, RULE, 1)
    return y + 52


def strip_numbers(y):
    strip_label(MX, y, 42, "THE DAY", "IN NUMBERS")
    x0 = MX + 92
    colw = (CW - 92) / len(NUMBERS)
    for i, (num, lab) in enumerate(NUMBERS):
        x = x0 + i * colw
        if i:
            line(x - 5, y + 2, x - 5, y + 38, RULE, 1)
        txt(x, y, num, F("serif_b", 17), fill=INK)
        para(x, y + 21, lab, F("sans", 7.8), colw - 9, 9.5, fill=MUTE,
             max_lines=2)
    hline(MX, y + 46, CW, RULE, 1)
    return y + 50


def paste_scene(num, x, y, w, h):
    tile = scene_png(num, int(w * S * 2), int(h * S * 2))
    tile = tile.resize((int(w * S), int(h * S)), Image.LANCZOS)
    img.paste(tile, (int(x * S), int(y * S)))
    rect(x, y, w, h, outline=(188, 178, 152), width=1)


def panel_text(tx0, ty, twd, st, hf_size, hlh, sf_size, slh,
               head_max, summ_max, chip_y):
    num, region, head, summ, kind, srcs = st
    label = "CONFIRMED" if kind == "C" else "OFFICIAL"
    num_badge(tx0 + 8, ty + 6, num)
    txt(tx0 + 21, ty, region, F("sans_b", 8), fill=RED)
    hy = ty + 11
    hf = F("serif_b", hf_size)
    for l in wrap(head, hf, twd)[:head_max]:
        txt(tx0, hy, l, hf, fill=INK)
        hy += hlh
    sy = hy + 1
    sf = F("sans", sf_size)
    ls = wrap(summ, sf, twd)
    if len(ls) > summ_max:
        ls = ls[:summ_max]
        ls[-1] = ls[-1].rstrip(".,") + "\u2026"
    for l in ls:
        txt(tx0, sy, l, sf, fill=(52, 48, 40))
        sy += slh
    chip(tx0, chip_y, label, srcs, kind)


def panel_lead(x, y, w, h, st):
    rect(x, y, w, h, fill=PANEL, outline=RULE, width=1)
    paste_scene(st[0], x + 6, y + 6, 224, h - 12)
    panel_text(x + 242, y + 8, w - 242 - 10, st, 15, 16.5, 9.6, 11.8,
               3, 5, y + h - 19)


def panel_wide(x, y, w, h, st):
    rect(x, y, w, h, fill=PANEL, outline=RULE, width=1)
    paste_scene(st[0], x + 6, y + 6, 158, h - 12)
    panel_text(x + 176, y + 8, w - 176 - 10, st, 12.5, 13.5, 9, 10.8,
               3, 4, y + h - 19)


def panel_grid(x, y, w, h, st):
    rect(x, y, w, h, fill=PANEL, outline=RULE, width=1)
    paste_scene(st[0], x + 5, y + 5, 114, h - 10)
    panel_text(x + 127, y + 5, w - 127 - 6, st, 10.8, 11.8, 8.4, 9.6,
               3, 3, y + h - 18)


def map_panel(x, y, w, h):
    rect(x, y, w, h, fill=PANEL, outline=RULE, width=1)
    txt(x + 7, y + 5, "WHERE IT HAPPENED", F("sans_b", 8.5), fill=RED)
    mx, my, mw, mh = x + 6, y + 16, w - 12, 72
    rect(mx, my, mw, mh, fill=(228, 233, 236))

    def proj(lon, lat):
        return (mx + (lon + 180) / 360 * mw, my + (80 - lat) / 136 * mh)

    for lon, lat in land_dots():
        px, py = proj(lon, lat)
        r = 1.5
        d.ellipse([(px - r) * S, (py - r) * S, (px + r) * S, (py + r) * S],
                  fill=(125, 143, 163))
    for num, lon, lat in PINS:
        px, py = proj(lon, lat)
        d.polygon([(px * S, (py + 3) * S), ((px - 4.6) * S, (py - 4) * S),
                   ((px + 4.6) * S, (py - 4) * S)], fill=RED)
        d.ellipse([(px - 5.2) * S, (py - 14.4) * S, (px + 5.2) * S,
                   (py - 4) * S], fill=RED, outline=INK, width=max(1, S // 2))
        txt(px, py - 13.6, str(num), F("sans_b", 6.5), fill=(255, 255, 255),
            anchor="ma")
    counts = " · ".join(f"{n} {c}" for n, c in REGIONS)
    para(x + 7, y + h - 19, counts, F("sans", 7.5), w - 14, 9, fill=MUTE,
         max_lines=2)


def panels_block(y):
    gap = 6
    lead_h = 140
    panel_lead(MX, y, 566, lead_h, PANELS[0])
    panel_wide(MX + 566 + gap, y, CW - 566 - gap, lead_h, PANELS[1])
    y += lead_h + gap
    rowh = 110
    colw = (CW - 2 * gap) / 3
    for r in range(3):
        for c in range(3):
            panel_grid(MX + c * (colw + gap), y, colw, rowh,
                       PANELS[2 + r * 3 + c])
        y += rowh + gap
    panel_grid(MX, y, colw, rowh, PANELS[11])
    panel_grid(MX + colw + gap, y, colw, rowh, PANELS[12])
    map_panel(MX + 2 * (colw + gap), y, colw, rowh)
    return y + rowh


def also_block(y):
    txt(MX, y, "ALSO ON THURSDAY 26 NOVEMBER", F("sans_b", 9.5), fill=RED)
    hline(MX, y + 13, CW, RULE, 1)
    y += 18
    gap = 14
    colw = (CW - 2 * gap) / 3
    per = 8
    f1 = F("sans", 8.8)
    ft = F("sans_b", 7)
    for c in range(3):
        x = MX + c * (colw + gap)
        yy = y
        for num, text_, src in ONELINERS[c * per:(c + 1) * per]:
            d.ellipse([x * S, (yy + 1) * S, (x + 11) * S, (yy + 12) * S],
                      fill=GOLD)
            txt(x + 5.5, yy + 2.2, str(num), F("sans_b", 7),
                fill=(255, 255, 255), anchor="ma")
            avail = colw - 15
            tagw = tw(src, ft) + 5
            ls = wrap(text_, f1, avail)[:2]
            while ls and tw(ls[-1], f1) + tagw > avail:
                words = ls[-1].split()
                if len(words) <= 1:
                    ls[-1] = words[0][:max(1, len(words[0]) - 2)] if words else ""
                    break
                ls[-1] = " ".join(words[:-1])
            for i, l in enumerate(ls):
                txt(x + 14, yy + i * 9.8, l, f1, fill=(52, 48, 40))
            ly = yy + (len(ls) - 1) * 9.8
            txt(x + 14 + tw(ls[-1], f1) + 4, ly, src, ft, fill=MUTE)
            yy += 19
    return y + per * 19


def date_check(y):
    rect(MX, y, CW, 38, fill=(243, 236, 218), outline=GOLD, width=1)
    txt(MX + 8, y + 4, "DATE CHECK", F("sans_b", 9), fill=RED)
    txt(MX + 76, y + 4, "Left out on purpose \u2014 first reported Wednesday 25 November:",
        F("sans_b", 8.5), fill=INK)
    s = "  ·  ".join(DATE_LEFT_OUT)
    para(MX + 8, y + 15, s, F("sans", 8), 596, 9.5, fill=(52, 48, 40),
         max_lines=2)
    rx = MX + 628
    line(rx - 8, y + 4, rx - 8, y + 34, GOLD, 1)
    txt(rx, y + 4, "Not yet, by Thursday's end:", F("sans_b", 8.5), fill=INK)
    s2 = "  ·  ".join(DATE_NOT_YET)
    para(rx, y + 15, s2, F("sans", 8), CW - 628 - 8, 9.5, fill=(52, 48, 40),
         max_lines=2)
    return y + 40


def footer(y):
    hline(MX, y, CW, INK, 1.5)
    txt(MX, y + 4, "Every story first reported Thu 26 Nov 2026.",
        F("sans_b", 8.5), fill=INK)
    txt(MX + 205, y + 4,
        "CONFIRMED = two or more outlets   OFFICIAL = on the record",
        F("sans", 8.5), fill=MUTE)
    txt(MX + CW, y + 4,
        "Sources: Reuters, AP, AFP, BBC, DW, Al Jazeera, KCNA, UN, Politico, USA Today",
        F("sans", 8.5), fill=MUTE, anchor="ra")


def main():
    masthead()
    y = strip_timeline(78)
    y = strip_numbers(y + 2)
    y = panels_block(y + 2)
    y = also_block(y + 6)
    y = date_check(y + 2)
    footer(y + 2)
    out = img.resize((1024, 1024), Image.LANCZOS)
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "entry.png")
    out.save(path, "JPEG", quality=90)
    print("wrote entry.png", os.path.getsize(path), "bytes")


if __name__ == "__main__":
    main()
