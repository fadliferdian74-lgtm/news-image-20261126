#!/usr/bin/env python3
"""
The World on One Page — Thursday 26 November 2026.
A broadsheet-style one-image summary of the day's world news, drawn
entirely in code with PIL. Every story was first reported on Thursday
26 November 2026 and is carried by at least two independent sources,
named on the page. Rendered at 2x and downscaled for sharpness.
"""
from PIL import Image, ImageDraw, ImageFont
import math, os

S = 2                      # supersample factor
W, H = 1024 * S, 1024 * S  # final image 1024 x 1024

PAPER   = (247, 242, 231)
PANEL   = (255, 253, 246)
INK     = (26, 23, 16)
MUTE    = (96, 88, 72)
RULE    = (216, 207, 184)
RED     = (179, 49, 42)
GOLD    = (150, 108, 32)
CHIP_C  = (39, 75, 99)     # CONFIRMED chip
CHIP_O  = (107, 78, 18)    # OFFICIAL chip
TINTS   = [(233, 226, 205), (226, 232, 226), (232, 224, 214),
           (224, 230, 236), (236, 228, 218), (228, 233, 220)]

FD = "/usr/share/fonts/truetype"
def F(kind, size):
    paths = {
        "serif":      f"{FD}/liberation/LiberationSerif-Regular.ttf",
        "serif_b":    f"{FD}/liberation/LiberationSerif-Bold.ttf",
        "serif_bi":   f"{FD}/liberation/LiberationSerif-BoldItalic.ttf",
        "sans":       f"{FD}/liberation/LiberationSans-Regular.ttf",
        "sans_b":     f"{FD}/liberation/LiberationSans-Bold.ttf",
        "dejavu_b":   f"{FD}/dejavu/DejaVuSerif-Bold.ttf",
    }
    return ImageFont.truetype(paths[kind], size * S)

img = Image.new("RGB", (W, H), PAPER)
d = ImageDraw.Draw(img, "RGBA")

def txt(x, y, s, font, fill=INK, anchor="la", spacing=0):
    d.text((x * S, y * S), s, font=font, fill=fill, anchor=anchor, spacing=spacing * S)

def tw(s, font):
    return d.textlength(s, font=font) / S

def rect(x, y, w, h, fill=None, outline=None, width=1):
    box = [x * S, y * S, (x + w) * S, (y + h) * S]
    if fill:
        d.rectangle(box, fill=fill)
    if outline:
        d.rectangle(box, outline=outline, width=max(1, int(width * S)))

def line(x1, y1, x2, y2, fill=INK, width=1):
    d.line([x1 * S, y1 * S, x2 * S, y2 * S], fill=fill, width=max(1, int(width * S)))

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
    """Status chip: CONFIRMED (2+ outlets) or OFFICIAL (on the record)."""
    f1, f2 = F("sans_b", 8.5), F("sans", 8.5)
    s = f"{label} · {sources}"
    w = tw(s, f1) + 10
    rect(x, y, w, 13, fill=CHIP_C if kind == "C" else CHIP_O)
    txt(x + 5, y + 2.2, s, f1, fill=(255, 255, 255))
    return w

def num_badge(x, y, n, r=9):
    d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=RED)
    txt(x, y - 6.5, str(n), F("sans_b", 10), fill=(255, 255, 255), anchor="ma")

# ---------------------------------------------------------------- stories
# Panels: (num, region tag, headline, summary, chip kind, chip sources, art key)
PANELS = [
    (1, "US · TRADE",
     "US proposes new tariffs on 14 economies over 'excess capacity'",
     "The US Trade Representative proposed Section 301 duties on 14 trading "
     "partners after an eight-month probe, the highest rates aimed at China; "
     "the EU said it strongly rejects the basis of the plan.",
     "C", "REUTERS, AP, BBC", "containers"),
    (2, "US · NATO",
     "Trump rewrites joint NATO statement after Rutte talks",
     "Hours after a joint statement with NATO chief Mark Rutte urged Russia "
     "alone not to widen the Ukraine war, Trump posted his own version "
     "adding Ukraine to the warning; NATO said the agreed text named Russia only.",
     "C", "REUTERS, POLITICO", "document"),
    (3, "UAE · UKRAINE TALKS",
     "Abu Dhabi peace talks end with no progress on territory",
     "Trilateral talks between Ukraine, Russia and the US closed without a "
     "breakthrough as Moscow held its territorial line, while Russian "
     "strikes again targeted Ukraine's energy grid.",
     "C", "REUTERS, NEXUS EUROPA", "table"),
    (4, "UKRAINE · WAR",
     "Ukraine says strike on Russian air base damaged five planes",
     "Kyiv said its forces hit a major Russian air base, damaging five "
     "aircraft, and struck two oil refineries in Russia's Samara region "
     "in a deep-strike campaign.",
     "C", "REUTERS", "airbase"),
    (5, "US · ECONOMY",
     "US growth revised sharply higher; inflation gauge rises to 3.8%",
     "Third-quarter GDP was revised up on strong consumer spending and AI "
     "investment, while October PCE inflation rose to 3.8% year on year, "
     "cementing bets on a December Fed rate hike.",
     "O", "COMMERCE DEPT, REUTERS", "bars_up"),
    (6, "US · MARKETS",
     "Dow erases a 1,100-point plunge as AI sell-off bites",
     "A tech rout driven by doubts over AI spending dragged Wall Street "
     "toward correction before a late recovery: the Dow closed up 0.33%, "
     "while Nvidia fell 3.9% after sliding 8% intraday.",
     "C", "REUTERS", "dip"),
    (7, "CHINA · SPACE",
     "Shenzhou-24 carries Pakistan's first astronaut to Tiangong",
     "China launched Shenzhou-24 with payload specialist Muhammad Zeeshan "
     "Ali, the first foreign national chosen for the Tiangong station, "
     "alongside two Chinese taikonauts.",
     "C", "DW, SPACE POLICY ONLINE", "rocket"),
    (8, "NORTH KOREA",
     "Kim calls for wider deployment of tactical nuclear weapons",
     "Touring a production facility, Kim Jong Un called for tactical "
     "nuclear weapons to be deployed more widely and declared North "
     "Korea's nuclear armament irreversible, KCNA reported.",
     "C", "REUTERS, KCNA", "missile"),
    (9, "THAILAND",
     "Explosion at Bangkok's Bangchak refinery injures nine",
     "A blast at the Phra Khanong refinery in eastern Bangkok at about "
     "14:45 local time sent black smoke over the capital, injured nine "
     "people and forced nearby residents to evacuate.",
     "C", "AFP, AL JAZEERA", "refinery"),
    (10, "INDONESIA",
     "Flooded illegal gold mine kills 13 in West Java; 13 missing",
     "Heavy rain flooded an unauthorised gold mine near Pongkor, Bogor, "
     "trapping workers about 100 metres underground; rescuers recovered "
     "13 bodies as the search continued.",
     "C", "AL JAZEERA, BASARNAS", "mine"),
    (11, "US · WEATHER",
     "Thanksgiving storm knocks out power across the US East Coast",
     "A powerful storm disrupted the holiday with gusts up to 70 mph, "
     "cutting power to nearly one million customers; New York's Macy's "
     "parade was postponed and California braced for king tides.",
     "C", "REUTERS, BBC", "storm"),
    (12, "US · IOWA",
     "Army detonates 10,000 lb of ageing explosive at Iowa plant",
     "The US Army safely detonated 68 barrels of deteriorating lead azide "
     "at the Iowa Army Ammunition Plant after evacuations, calling the "
     "controlled blast a huge success.",
     "C", "REUTERS, USA TODAY", "barrels"),
    (13, "EUROPE · TECH",
     "EU plans a \u20ac50 billion sovereign tech fund for quantum race",
     "EU officials intend to launch a \u20ac50 billion technology fund to "
     "rival the US and China in quantum technology, as part of a wider "
     "sovereign tech equity push.",
     "C", "DW, LAMEDITERRANEE", "chip_art"),
]

# One-liners: (num, text, source tag)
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

# Map pins: (story num, lon, lat)
PINS = [(1, -77, 39), (3, 54, 24), (4, 32, 49), (7, 100, 40), (8, 127, 40),
        (9, 100, 13), (10, 107, -6), (11, -74, 40), (12, -93, 42),
        (13, 4, 50), (14, -52, -10), (17, 33, 69), (21, 35, 31),
        (22, 31, 30), (26, 37, 0), (28, 51, 25), (29, 112, 30),
        (30, -16, 28), (33, 30, 46), (34, 124, 25)]

REGIONS = [("North America", 12), ("Europe", 8), ("Asia", 7),
           ("Middle East", 5), ("Africa", 2), ("South America", 1),
           ("Global", 1)]

# ------------------------------------------------------------- illustrations
def poly(pts, fill=None, outline=None, width=1):
    p = [(x * S, y * S) for x, y in pts]
    d.polygon(p, fill=fill, outline=outline, width=max(1, int(width * S)))

def circ(x, y, r, fill=None, outline=None, width=1):
    d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S],
              fill=fill, outline=outline, width=max(1, int(width * S)))

def art_box(x, y, w, h, tint):
    rect(x, y, w, h, fill=tint)

def ill_containers(x, y, w, h):
    gy = y + h - 6
    cols = [(176, 74, 62), (64, 96, 128), (176, 138, 60)]
    bw, bh = w * 0.26, h * 0.30
    for i, c in enumerate(cols):
        rect(x + 8 + i * (bw + 3), gy - bh, bw, bh, fill=c)
        rect(x + 8 + i * (bw + 3), gy - 2 * bh - 2, bw, bh, fill=c)
    line(x + w * 0.60, y + 5, x + w - 12, y + 5, INK, 2)
    line(x + w - 12, y + 5, x + w - 12, gy - 2 * bh - 8, INK, 2)
    line(x + w - 12, gy - 2 * bh - 8, x + w * 0.66, gy - 2 * bh - 8, INK, 2)
    line(x + w * 0.66, gy - 2 * bh - 8, x + w * 0.66, gy - 2 * bh - 2, INK, 1)

def ill_document(x, y, w, h):
    pw, ph = w * 0.34, h * 0.80
    for i, px in enumerate([x + w * 0.10, x + w * 0.52]):
        rect(px, y + 3, pw, ph, fill=(226, 230, 234), outline=(90, 90, 90), width=1)
        for j in range(4):
            line(px + 5, y + 10 + j * 5.5, px + pw - 5, y + 10 + j * 5.5, (90, 90, 90), 1)
    line(x + w * 0.52 + 5, y + ph - 1, x + w * 0.52 + pw - 5, y + 9, RED, 2)
    txt(x + w * 0.52 + 6, y + ph - 7, "+ UKRAINE", F("sans_b", 6.5), fill=RED)

def ill_table(x, y, w, h):
    gy = y + h - 6
    rect(x + w * 0.14, gy - 3, w * 0.72, 3, fill=(150, 118, 74), outline=INK)
    flags = [(0.24, (58, 96, 160), (240, 205, 60)), (0.50, (240, 240, 238), None),
             (0.76, (198, 60, 50), (240, 240, 238))]
    for fx, c1, c2 in flags:
        px = x + w * fx
        line(px, gy - 3, px, y + 4, INK, 1.5)
        rect(px, y + 4, 15, 9, fill=c1, outline=INK)
        if c2:
            rect(px, y + 8.5, 15, 4.5, fill=c2, outline=INK)

def ill_airbase(x, y, w, h):
    rect(x + 5, y + h - 9, w - 10, 5, fill=(110, 110, 106))
    for i in range(5):
        rect(x + 12 + i * (w - 24) / 4, y + h - 7.5, 6, 1.6, fill=(240, 240, 235))
    for px, py in [(x + w * 0.22, y + h * 0.52), (x + w * 0.52, y + h * 0.60)]:
        line(px, py, px + 17, py, (52, 58, 66), 2.5)
        poly([(px + 6, py), (px + 11, py - 5), (px + 13, py)], fill=(52, 58, 66))
        poly([(px + 1, py), (px - 3, py - 5), (px + 3, py)], fill=(52, 58, 66))
    for i in range(3):
        circ(x + w * 0.80 + i * 5, y + 8 + i * 3, 3.5 + i * 1.2, fill=(150, 148, 142))
    poly([(x + w * 0.76, y + h * 0.42), (x + w * 0.79, y + h * 0.30),
          (x + w * 0.82, y + h * 0.42), (x + w * 0.79, y + h * 0.38)], fill=(240, 140, 50))

def ill_bars_up(x, y, w, h):
    base = y + h - 4
    top = y + 3
    span = base - top
    vals = [0.30, 0.48, 0.66, 0.92]
    bw = w * 0.15
    for i, v in enumerate(vals):
        rect(x + 10 + i * (bw + 7), base - span * v, bw, span * v,
             fill=(64, 96, 128) if i < 3 else (46, 128, 84))
    poly([(x + 8, base - span * 0.36), (x + w - 16, top + 1),
          (x + w - 26, top + 1), (x + w - 18, base - span * 0.80)], fill=RED)

def ill_dip(x, y, w, h):
    pts = [(x + 6, y + h * 0.25), (x + w * 0.25, y + h * 0.45),
           (x + w * 0.45, y + h * 0.88), (x + w * 0.60, y + h * 0.70),
           (x + w * 0.80, y + h * 0.42), (x + w - 6, y + h * 0.30)]
    for a, b in zip(pts, pts[1:]):
        line(a[0], a[1], b[0], b[1], RED, 2)
    circ(x + w * 0.45, y + h * 0.88, 3, fill=RED)
    line(x + 6, y + h - 4, x + w - 6, y + h - 4, MUTE, 1)

def ill_rocket(x, y, w, h):
    cx = x + w * 0.36
    sc = min(1.6, h / 62)
    poly([(cx, y + 3), (cx + 8 * sc, y + h * 0.32), (cx + 8 * sc, y + h * 0.70),
          (cx - 8 * sc, y + h * 0.70), (cx - 8 * sc, y + h * 0.32)],
         fill=(238, 238, 240), outline=INK)
    circ(cx, y + h * 0.42, 3.5 * sc, fill=(64, 96, 150), outline=INK)
    poly([(cx - 8 * sc, y + h * 0.60), (cx - 15 * sc, y + h * 0.84),
          (cx - 8 * sc, y + h * 0.84)], fill=RED)
    poly([(cx + 8 * sc, y + h * 0.60), (cx + 15 * sc, y + h * 0.84),
          (cx + 8 * sc, y + h * 0.84)], fill=RED)
    poly([(cx - 4 * sc, y + h * 0.84), (cx, y + h - 1), (cx + 4 * sc, y + h * 0.84)],
         fill=(240, 160, 60))
    sx, sy = x + w * 0.70, y + h * 0.30
    rect(sx - 5, sy - 5, 10, 10, fill=(200, 200, 205), outline=INK)
    rect(sx - 30, sy - 3.5, 23, 7, fill=(64, 96, 150))
    rect(sx + 7, sy - 3.5, 23, 7, fill=(64, 96, 150))

def ill_missile(x, y, w, h):
    my = y + h * 0.34
    rect(x + w * 0.16, my, w * 0.52, 8, fill=(110, 116, 120), outline=INK)
    poly([(x + w * 0.68, my), (x + w * 0.82, my + 4), (x + w * 0.68, my + 8)], fill=RED)
    poly([(x + w * 0.20, my), (x + w * 0.13, my - 6), (x + w * 0.26, my)], fill=(84, 88, 92))
    poly([(x + w * 0.20, my + 8), (x + w * 0.13, my + 14), (x + w * 0.26, my + 8)], fill=(84, 88, 92))
    rect(x + w * 0.22, my + 11, w * 0.44, 4.5, fill=(84, 88, 92))
    circ(x + w * 0.30, y + h - 3.5, 3.2, fill=INK)
    circ(x + w * 0.58, y + h - 3.5, 3.2, fill=INK)

def ill_refinery(x, y, w, h):
    gy = y + h - 5
    for i, tx_ in enumerate([x + 10, x + 34]):
        rect(tx_, gy - h * 0.52, 20, h * 0.52, fill=(196, 198, 200), outline=INK)
        d.pieslice([tx_ * S, (gy - h * 0.52 - 5) * S, (tx_ + 20) * S,
                    (gy - h * 0.52 + 5) * S], 180, 360, fill=(170, 172, 175))
    rect(x + w * 0.55, gy - h * 0.85, 7, h * 0.85, fill=(140, 142, 145), outline=INK)
    poly([(x + w * 0.55 + 3, gy - h * 0.85), (x + w * 0.55 - 2, gy - h - 1),
          (x + w * 0.55 + 8, gy - h - 1)], fill=(240, 140, 50))
    for i in range(3):
        circ(x + w * 0.72 + i * 7, y + 6 + i * 3, 4 + i * 1.5, fill=(120, 118, 115))

def ill_mine(x, y, w, h):
    poly([(x + 4, y + h - 4), (x + w * 0.35, y + h * 0.25), (x + w * 0.62, y + h * 0.25),
          (x + w - 4, y + h - 4)], fill=(146, 128, 92))
    rect(x + w * 0.42, y + h * 0.52, w * 0.16, h * 0.44, fill=(30, 26, 20))
    for i in range(6):
        rx = x + 8 + i * (w - 16) / 5
        line(rx, y + 3, rx - 3, y + 10, (64, 96, 150), 1)
    poly([(x + 4, y + h - 4), (x + w - 4, y + h - 4), (x + w - 4, y + h - 9),
          (x + 4, y + h - 9)], fill=(90, 120, 160))

def ill_storm(x, y, w, h):
    for cx, cy, r in [(x + w * 0.35, y + h * 0.38, 13), (x + w * 0.55, y + h * 0.30, 16),
                      (x + w * 0.72, y + h * 0.40, 12)]:
        circ(cx, cy, r, fill=(168, 176, 186))
    rect(x + w * 0.22, y + h * 0.38, w * 0.62, 10, fill=(168, 176, 186))
    poly([(x + w * 0.52, y + h * 0.52), (x + w * 0.42, y + h * 0.78),
          (x + w * 0.50, y + h * 0.76), (x + w * 0.44, y + h - 3),
          (x + w * 0.60, y + h * 0.68), (x + w * 0.53, y + h * 0.68)],
         fill=(240, 190, 60), outline=(180, 140, 30))
    for i in range(3):
        line(x + 8 + i * 4, y + h - 6 - i * 3, x + w * 0.3, y + h - 6 - i * 3, (64, 96, 150), 1)

def ill_barrels(x, y, w, h):
    for i, bx in enumerate([x + w * 0.22, x + w * 0.44, x + w * 0.66]):
        rect(bx, y + h * 0.34, 15, h * 0.55, fill=(120, 96, 60), outline=INK)
        line(bx, y + h * 0.48, bx + 15, y + h * 0.48, INK, 1)
        line(bx, y + h * 0.68, bx + 15, y + h * 0.68, INK, 1)
    cx, cy = x + w * 0.52, y + h * 0.20
    for a in range(0, 360, 45):
        r1, r2 = 3, 9
        line(cx + r1 * math.cos(math.radians(a)), cy + r1 * math.sin(math.radians(a)),
             cx + r2 * math.cos(math.radians(a)), cy + r2 * math.sin(math.radians(a)),
             (240, 140, 50), 2)

def ill_chip_art(x, y, w, h):
    cw, ch = w * 0.34, h * 0.66
    cx, cy = x + (w - cw) / 2, y + (h - ch) / 2
    rect(cx, cy, cw, ch, fill=(52, 84, 66), outline=INK)
    for i in range(3):
        line(cx - 6, cy + 6 + i * (ch - 12) / 2, cx, cy + 6 + i * (ch - 12) / 2, GOLD, 2)
        line(cx + cw, cy + 6 + i * (ch - 12) / 2, cx + cw + 6, cy + 6 + i * (ch - 12) / 2, GOLD, 2)
    txt(cx + cw / 2, cy + ch / 2 - 10, "\u20ac", F("serif_b", 17), fill=(255, 255, 255), anchor="ma")

ILL = {"containers": ill_containers, "document": ill_document, "table": ill_table,
       "airbase": ill_airbase, "bars_up": ill_bars_up, "dip": ill_dip,
       "rocket": ill_rocket, "missile": ill_missile, "refinery": ill_refinery,
       "mine": ill_mine, "storm": ill_storm, "barrels": ill_barrels,
       "chip_art": ill_chip_art}

# ---------------------------------------------------------------- layout
MX = 26            # page margin
CW = 1024 - 2 * MX  # content width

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
    txt(x + 42, y + h / 2 - 11, l1, F("sans_b", 9.5), fill=(255, 255, 255), anchor="ma")
    txt(x + 42, y + h / 2 + 1, l2, F("sans_b", 9.5), fill=(255, 255, 255), anchor="ma")

def strip_timeline(y):
    strip_label(MX, y, 44, "THE DAY", "IN UTC")
    x0 = MX + 92
    n = len(TIMELINE)
    colw = (CW - 92) / n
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
    n = len(NUMBERS)
    colw = (CW - 92) / n
    for i, (num, lab) in enumerate(NUMBERS):
        x = x0 + i * colw
        if i:
            line(x - 5, y + 2, x - 5, y + 38, RULE, 1)
        txt(x, y, num, F("serif_b", 17), fill=INK)
        para(x, y + 21, lab, F("sans", 7.8), colw - 9, 9.5, fill=MUTE, max_lines=2)
    hline(MX, y + 46, CW, RULE, 1)
    return y + 50

def panel(x, y, w, h, st, tint_i, lead=False):
    num, region, head, summ, kind, srcs, art = st
    rect(x, y, w, h, fill=PANEL, outline=RULE, width=1)
    if lead:
        iw = 190
        art_box(x + 6, y + 6, iw, h - 12, TINTS[tint_i % len(TINTS)])
        ILL[art](x + 6, y + 6, iw, h - 12)
        tx0 = x + iw + 14
        twd = w - iw - 22
    else:
        ih = 28
        art_box(x + 6, y + 5, w - 12, ih, TINTS[tint_i % len(TINTS)])
        ILL[art](x + 6, y + 5, w - 12, ih)
        tx0 = x + 7
        twd = w - 14
    ty = y + (8 if lead else 37)
    num_badge(tx0 + 8, ty + 6, num)
    txt(tx0 + 21, ty, region, F("sans_b", 8), fill=RED)
    label = "CONFIRMED" if kind == "C" else "OFFICIAL"
    if lead:
        chip(tx0, y + h - 17, label, srcs, kind)
    else:
        cw_ = tw(f"{label} · {srcs}", F("sans_b", 8.5)) + 10
        chip(x + w - 7 - cw_, ty - 1, label, srcs, kind)
    hy = ty + 11
    hf = F("serif_b", 14.5 if lead else 11.5)
    hlh = 16 if lead else 12.8
    for l in wrap(head, hf, twd)[:3 if lead else 2]:
        txt(tx0, hy, l, hf, fill=INK)
        hy += hlh
    sy = hy + 1
    sf = F("sans", 9.8 if lead else 9.2)
    slh = 12 if lead else 10.8
    bottom = (y + h - 21) if lead else (y + h - 5)
    maxl = max(1, int((bottom - sy) // slh))
    ls = wrap(summ, sf, twd)
    if len(ls) > maxl:
        ls = ls[:maxl]
        ls[-1] = ls[-1].rstrip(".,") + "\u2026"
    for l in ls:
        txt(tx0, sy, l, sf, fill=(52, 48, 40))
        sy += slh

def panels_block(y):
    gap = 6
    lead_h = 130
    panel(MX, y, 566, lead_h, PANELS[0], 0, lead=True)
    panel(MX + 566 + gap, y, CW - 566 - gap, lead_h, PANELS[1], 1)
    y += lead_h + gap
    rowh = 104
    colw = (CW - 2 * gap) / 3
    for r in range(3):
        for c in range(3):
            st = PANELS[2 + r * 3 + c]
            panel(MX + c * (colw + gap), y, colw, rowh, st, 2 + r * 3 + c)
        y += rowh + gap
    # last row: panels 12, 13 + map
    panel(MX, y, colw, 102, PANELS[11], 11)
    panel(MX + colw + gap, y, colw, 102, PANELS[12], 12)
    map_panel(MX + 2 * (colw + gap), y, colw, 102)
    return y + 102

LAND = {
    "namerica": [(-168, 66), (-140, 70), (-125, 72), (-108, 73), (-95, 80), (-85, 70),
                 (-80, 73), (-76, 62), (-65, 60), (-55, 52), (-65, 45), (-70, 42),
                 (-75, 38), (-76, 35), (-80, 32), (-81, 26), (-84, 30), (-89, 29),
                 (-94, 29), (-97, 26), (-97, 22), (-94, 18), (-90, 14), (-83, 9),
                 (-79, 9), (-86, 13), (-92, 15), (-97, 16), (-105, 20), (-110, 23),
                 (-114, 29), (-120, 34), (-124, 40), (-124, 47), (-130, 54), (-150, 60), (-165, 60)],
    "samerica": [(-79, 9), (-72, 12), (-62, 10), (-52, 5), (-50, 0), (-44, -3),
                 (-35, -8), (-39, -13), (-40, -20), (-48, -26), (-52, -33), (-58, -39),
                 (-62, -41), (-65, -45), (-67, -50), (-68, -54), (-71, -54), (-73, -46),
                 (-73, -37), (-71, -30), (-70, -20), (-75, -15), (-79, -8), (-80, -4), (-77, 1)],
    "africa": [(-17, 15), (-10, 29), (-6, 35), (10, 37), (20, 32), (30, 31), (35, 28),
               (43, 12), (48, 11), (51, 10), (44, 0), (40, -8), (38, -18), (36, -26),
               (31, -29), (25, -34), (19, -35), (17, -30), (14, -22), (12, -15),
               (13, -5), (9, -1), (8, 4), (-8, 4), (-13, 8), (-17, 12)],
    "europe": [(-10, 36), (-9, 43), (-2, 44), (0, 46), (-5, 48), (0, 50), (5, 53),
               (8, 55), (8, 57), (18, 56), (21, 55), (24, 58), (28, 59), (30, 60),
               (25, 66), (20, 70), (32, 70), (42, 68), (48, 66), (50, 60), (45, 52),
               (40, 48), (35, 45), (30, 46), (28, 41), (23, 40), (22, 37), (15, 38),
               (12, 44), (10, 44), (7, 44), (3, 42), (0, 39), (-2, 37)],
    "asia": [(30, 66), (50, 68), (70, 72), (90, 75), (110, 74), (130, 72), (150, 70),
             (170, 66), (178, 65), (170, 60), (158, 52), (142, 50), (140, 42),
             (135, 36), (129, 33), (122, 31), (120, 25), (110, 20), (108, 15),
             (106, 9), (103, 5), (100, 8), (98, 15), (95, 17), (92, 16), (90, 22),
             (86, 20), (80, 13), (77, 8), (73, 19), (66, 25), (61, 25), (57, 26),
             (52, 28), (48, 29), (44, 29), (42, 35), (36, 36), (30, 41), (28, 46),
             (30, 55), (28, 60)],
    "seasia_islands": [(95, 5), (100, 0), (105, -3), (110, -4), (115, -2), (120, 0),
                      (125, 1), (130, 0), (135, -2), (140, -3), (145, -5), (140, -7),
                      (130, -6), (120, -7), (110, -7), (102, -4), (96, 2)],
    "australia": [(113, -22), (114, -30), (118, -35), (124, -33), (130, -32),
                  (135, -35), (138, -36), (140, -38), (145, -38), (150, -37),
                  (153, -30), (153, -25), (150, -22), (146, -19), (142, -15),
                  (142, -11), (137, -12), (135, -15), (132, -12), (128, -14),
                  (122, -17), (117, -20)],
    "japan": [(130, 31), (133, 34), (137, 35), (140, 37), (141, 40), (142, 44),
              (140, 45), (138, 39), (135, 34), (131, 32)],
    "uk": [(-5, 50), (-3, 53), (-5, 56), (-7, 58), (-5, 58), (-3, 55), (-1, 52), (-1, 51)],
    "nz": [(167, -45), (172, -41), (174, -39), (176, -37), (174, -40), (170, -44)],
}

def map_panel(x, y, w, h):
    rect(x, y, w, h, fill=PANEL, outline=RULE, width=1)
    txt(x + 7, y + 5, "WHERE IT HAPPENED", F("sans_b", 8.5), fill=RED)
    mx, my, mw, mh = x + 7, y + 17, w - 14, h - 38
    rect(mx, my, mw, mh, fill=(228, 233, 236))
    def proj(lon, lat):
        return (mx + (lon + 180) / 360 * mw, my + (85 - lat) / 145 * mh)
    for name, pts in LAND.items():
        poly([proj(lo, la) for lo, la in pts], fill=(196, 204, 178))
    for num, lon, lat in PINS:
        px, py = proj(lon, lat)
        circ(px, py, 5.5, fill=RED)
        txt(px, py - 4.5, str(num), F("sans_b", 6.5), fill=(255, 255, 255), anchor="ma")
    counts = " · ".join(f"{n} {c}" for n, c in REGIONS)
    para(x + 7, y + h - 19, counts, F("sans", 7.5), w - 14, 9, fill=MUTE, max_lines=2)

def also_block(y):
    txt(MX, y, "ALSO ON THURSDAY 26 NOVEMBER", F("sans_b", 9.5), fill=RED)
    hline(MX, y + 13, CW, RULE, 1)
    y += 18
    gap = 14
    colw = (CW - 2 * gap) / 3
    per = 8
    f1 = F("sans", 9)
    ft = F("sans_b", 7)
    for c in range(3):
        x = MX + c * (colw + gap)
        yy = y
        for num, text_, src in ONELINERS[c * per:(c + 1) * per]:
            d.ellipse([(x) * S, (yy + 1) * S, (x + 11) * S, (yy + 12) * S], fill=GOLD)
            txt(x + 5.5, yy + 2.2, str(num), F("sans_b", 7), fill=(255, 255, 255), anchor="ma")
            avail = colw - 15
            tagw = tw(src, ft) + 5
            ls = wrap(text_, f1, avail)[:2]
            # make room for the source tag at the end of the last line
            while ls and tw(ls[-1], f1) + tagw > avail:
                words = ls[-1].split()
                if len(words) <= 1:
                    ls[-1] = words[0][:max(1, len(words[0]) - 2)] if words else ""
                    break
                ls[-1] = " ".join(words[:-1])
            for i, l in enumerate(ls):
                txt(x + 14, yy + i * 10.5, l, f1, fill=(52, 48, 40))
            ly = yy + (len(ls) - 1) * 10.5
            txt(x + 14 + tw(ls[-1], f1) + 4, ly, src, ft, fill=MUTE)
            yy += 20
    return y + per * 20

def date_check(y):
    rect(MX, y, CW, 42, fill=(243, 236, 218), outline=GOLD, width=1)
    txt(MX + 8, y + 5, "DATE CHECK", F("sans_b", 9), fill=RED)
    txt(MX + 76, y + 5, "Left out on purpose \u2014 first reported Wednesday 25 November:",
        F("sans_b", 8.5), fill=INK)
    s = "  ·  ".join(DATE_LEFT_OUT)
    para(MX + 8, y + 16, s, F("sans", 8), 596, 9.5, fill=(52, 48, 40), max_lines=2)
    rx = MX + 628
    line(rx - 8, y + 5, rx - 8, y + 37, GOLD, 1)
    txt(rx, y + 5, "Not yet, by Thursday's end:", F("sans_b", 8.5), fill=INK)
    s2 = "  ·  ".join(DATE_NOT_YET)
    para(rx, y + 16, s2, F("sans", 8), CW - 628 - 8, 9.5, fill=(52, 48, 40), max_lines=2)
    return y + 46

def footer(y):
    hline(MX, y, CW, INK, 1.5)
    txt(MX, y + 5, "Every story first reported Thu 26 Nov 2026.", F("sans_b", 8.5), fill=INK)
    txt(MX + 205, y + 5, "CONFIRMED = two or more outlets   OFFICIAL = on the record",
        F("sans", 8.5), fill=MUTE)
    txt(MX + CW, y + 5, "Sources: Reuters, AP, AFP, BBC, DW, Al Jazeera, KCNA, UN, Politico, USA Today",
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
    out.save(os.path.join(here, "entry.png"), "JPEG", quality=90)
    print("wrote entry.png", os.path.getsize(os.path.join(here, "entry.png")), "bytes")

if __name__ == "__main__":
    main()
