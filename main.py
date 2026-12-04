#!/usr/bin/env python3
"""The Daily World - 3 December 2026 in one image (V3).

A dense newsprint front page drawn entirely in code: a tall dawn hero of
Kyiv, tiered top stories, a Hormuz panel strip, six regional columns and a
date-check footer.  Python standard library only, own PNG encoder, rendered
at 2x and downscaled, with a deterministic newsprint grain pass.
"""
import os
import struct
import zlib
from math import isqrt

# ---------------------------------------------------------------- constants
FW, FH = 1000, 1024          # final image size
SS = 2                       # supersampling factor
RW, RH = FW * SS, FH * SS    # render size
GRAIN_AMP = 13               # newsprint grain strength (final pixels)
GRAIN_BLOCK = 2              # grain block size in final pixels

PAPER = (243, 238, 227)
PAPER_DARK = (233, 226, 210)
INK = (22, 20, 18)
INK_SOFT = (52, 48, 44)
MAROON = (128, 30, 26)
RULE = (30, 28, 26)
BAND = (24, 22, 24)
WHITE = (245, 242, 235)
AMBER = (255, 196, 96)

buf = bytearray(RW * RH * 3)


class LCG:
    """Deterministic linear congruential generator (only randomness used)."""

    def __init__(self, seed):
        self.s = seed & 0x7FFFFFFF

    def next(self):
        self.s = (1103515245 * self.s + 12345) & 0x7FFFFFFF
        return self.s

    def rand(self, n):
        return self.next() % n

    def range(self, a, b):
        return a + self.next() % (b - a + 1)


# ---------------------------------------------------------------- drawing
def rect(x, y, w, h, c):
    """Filled rectangle in render coordinates."""
    if w <= 0 or h <= 0:
        return
    x0 = max(0, int(x)); y0 = max(0, int(y))
    x1 = min(RW, int(x + w)); y1 = min(RH, int(y + h))
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(c) * (x1 - x0)
    n = len(row)
    for yy in range(y0, y1):
        i = (yy * RW + x0) * 3
        buf[i:i + n] = row


def disc(cx, cy, r, c):
    """Filled disc in render coordinates."""
    cx = int(cx); cy = int(cy); r = int(r)
    if r <= 0:
        return
    for dy in range(-r, r + 1):
        yy = cy + dy
        if yy < 0 or yy >= RH:
            continue
        dx = isqrt(r * r - dy * dy)
        x0 = max(0, cx - dx); x1 = min(RW, cx + dx + 1)
        if x1 <= x0:
            continue
        row = bytes(c) * (x1 - x0)
        i = (yy * RW + x0) * 3
        buf[i:i + len(row)] = row


def disc_blend(cx, cy, r, c, alpha):
    """Disc alpha-blended over the current buffer (smoke, glow)."""
    cx = int(cx); cy = int(cy); r = int(r)
    if r <= 0:
        return
    cr, cg, cb = c
    ia = 1.0 - alpha
    for dy in range(-r, r + 1):
        yy = cy + dy
        if yy < 0 or yy >= RH:
            continue
        dx = isqrt(r * r - dy * dy)
        x0 = max(0, cx - dx); x1 = min(RW, cx + dx + 1)
        base = (yy * RW + x0) * 3
        for xx in range(x1 - x0):
            i = base + xx * 3
            buf[i] = int(buf[i] * ia + cr * alpha)
            buf[i + 1] = int(buf[i + 1] * ia + cg * alpha)
            buf[i + 2] = int(buf[i + 2] * ia + cb * alpha)


def vgrad(x, y, w, h, stops):
    """Vertical gradient; stops = [(pos0..1, colour), ...] in render coords."""
    x = int(x); y = int(y); w = int(w); h = int(h)
    for row in range(h):
        t = row / max(1, h - 1)
        for k in range(len(stops) - 1):
            p0, c0 = stops[k]
            p1, c1 = stops[k + 1]
            if p0 <= t <= p1:
                f = 0.0 if p1 == p0 else (t - p0) / (p1 - p0)
                c = (int(c0[0] + (c1[0] - c0[0]) * f),
                     int(c0[1] + (c1[1] - c0[1]) * f),
                     int(c0[2] + (c1[2] - c0[2]) * f))
                break
        else:
            c = stops[-1][1]
        rect(x, y + row, w, 1, c)


# ---------------------------------------------------------------- font
# 5x7 bitmap font, rows joined by '/'.  Authored for this entry.
FONT = {
    "A": ".###./#...#/#...#/#####/#...#/#...#/#...#",
    "B": "####./#...#/#...#/####./#...#/#...#/####.",
    "C": ".####/#..../#..../#..../#..../#..../.####",
    "D": "####./#...#/#...#/#...#/#...#/#...#/####.",
    "E": "#####/#..../#..../####./#..../#..../#####",
    "F": "#####/#..../#..../####./#..../#..../#....",
    "G": ".####/#..../#..../#.###/#...#/#...#/.###.",
    "H": "#...#/#...#/#...#/#####/#...#/#...#/#...#",
    "I": "#####/..#../..#../..#../..#../..#../#####",
    "J": ".####/...#./...#./...#./...#./#..#./.##..",
    "K": "#...#/#..#./#.#../##.../#.#../#..#./#...#",
    "L": "#..../#..../#..../#..../#..../#..../#####",
    "M": "#...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#",
    "N": "#...#/##..#/##..#/#.#.#/#..##/#..##/#...#",
    "O": ".###./#...#/#...#/#...#/#...#/#...#/.###.",
    "P": "####./#...#/#...#/####./#..../#..../#....",
    "Q": ".###./#...#/#...#/#...#/#.#.#/#..#./.##.#",
    "R": "####./#...#/#...#/####./#.#../#..#./#...#",
    "S": ".####/#..../#..../.###./....#/....#/####.",
    "T": "#####/..#../..#../..#../..#../..#../..#..",
    "U": "#...#/#...#/#...#/#...#/#...#/#...#/.###.",
    "V": "#...#/#...#/#...#/#...#/#...#/.#.#./..#..",
    "W": "#...#/#...#/#...#/#.#.#/#.#.#/##.##/#...#",
    "X": "#...#/.#.#./..#../..#../..#../.#.#./#...#",
    "Y": "#...#/#...#/.#.#./..#../..#../..#../..#..",
    "Z": "#####/....#/...#./..#../.#.../#..../#####",
    "0": ".###./#...#/#..##/#.#.#/##..#/#...#/.###.",
    "1": "..#../.##../..#../..#../..#../..#../#####",
    "2": ".###./#...#/....#/..##./.#.../#..../#####",
    "3": ".###./#...#/....#/..##./....#/#...#/.###.",
    "4": "...#./..##./.#.#./#..#./#####/...#./...#.",
    "5": "#####/#..../####./....#/....#/#...#/.###.",
    "6": ".###./#..../#..../####./#...#/#...#/.###.",
    "7": "#####/....#/..#../..#../..#../..#../..#..",
    "8": ".###./#...#/#...#/.###./#...#/#...#/.###.",
    "9": ".###./#...#/#...#/.####/....#/....#/.###.",
    " ": "...../...../...../...../...../...../.....",
    ".": "...../...../...../...../...../.##../.##..",
    ",": "...../...../...../...../.##../.##../.#...",
    "'": ".##../.##../.#.../...../...../...../.....",
    "-": "...../...../...../#####/...../...../.....",
    ":": "...../.##../.##../...../.##../.##../.....",
    ";": "...../.##../.##../...../.##../.##../.#...",
    "!": "..#../..#../..#../..#../..#../...../..#..",
    "?": ".###./#...#/....#/..##./..#../...../..#..",
    "%": "##..#/##.#./....#/..#../.#.../#..../#..##",
    "$": "..#../.####/#.#../.###./..#.#/####./..#..",
    "/": "....#/....#/..#../..#../.#.../#..../#....",
    "(": "...#./..#../.#.../.#.../.#.../..#../...#.",
    ")": ".#.../..#../...#./...#./...#./..#../.#...",
    '"': ".#.#./.#.#./...../...../...../...../.....",
    "&": ".##../#..#./#.#../.#.../#.#.#/#..#./.##.#",
    "+": "...../..#../..#../#####/..#../..#../.....",
    "=": "...../...../#####/...../#####/...../.....",
    "*": "...../.#.#./..#../#####/..#../.#.#./.....",
    "_": "...../...../...../...../...../...../#####",
    "[": "..##./..#../..#../..#../..#../..#../..##.",
    "]": ".##../..#../..#../..#../..#../..#../.##..",
    "<": "....#/...#./..#../.#.../..#../...#./.....",
    ">": "#..../.#.../..#../...#./..#../.#.../.....",
}
GLYPHS = {ch: g.split("/") for ch, g in FONT.items()}
BLANK = GLYPHS[" "]


def text_w(s, u):
    """Width in final pixels of string s at unit u (one font unit)."""
    return len(s) * 6 * u


def draw_text(x, y, s, u, colour, bold=False):
    """Draw string s with top-left at final (x, y); u = final px per unit.

    Returns the width drawn in final pixels.
    """
    ur = u * SS
    cx = x * SS
    cy = y * SS
    for ch in s.upper():
        g = GLYPHS.get(ch, BLANK)
        for gy in range(7):
            row = g[gy]
            y0 = cy + gy * ur
            for gx in range(5):
                if row[gx] == "#":
                    x0 = cx + gx * ur
                    rect(x0, y0, ur, ur, colour)
                    if bold:
                        rect(x0 + max(1.0, ur * 0.38), y0, ur, ur, colour)
        cx += 6 * ur
    return len(s) * 6 * u


def draw_text_r(x, y, s, u, colour, bold=False):
    """Right-aligned variant."""
    return draw_text(x - text_w(s, u), y, s, u, colour, bold)


def draw_text_c(x, y, s, u, colour, bold=False):
    """Centred variant."""
    return draw_text(x - text_w(s, u) / 2.0, y, s, u, colour, bold)


def wrap(s, u, maxw):
    """Greedy word wrap into lines fitting maxw final pixels."""
    words = s.split()
    lines = []
    cur = ""
    for w in words:
        t = (cur + " " + w).strip()
        if text_w(t, u) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_para(x, y, s, u, lh, colour, maxw, bold=False):
    """Wrapped paragraph; returns height used in final pixels."""
    lines = wrap(s, u, maxw)
    for i, ln in enumerate(lines):
        draw_text(x, y + i * lh, ln, u, colour, bold)
    return len(lines) * lh


# ---------------------------------------------------------------- hero
def draw_dome(cx, base_y, w, h, rng):
    """A gold onion dome with spire and cross, base at base_y (render px)."""
    gold = (206, 158, 52)
    gold_hi = (244, 208, 110)
    steps = 14
    for i in range(steps):
        t = i / steps
        r = (w / 2.0) * (0.25 + 0.75 * (1 - abs(t - 0.42) / 0.62))
        if t > 0.84:
            r = (w / 2.0) * 0.25 * (1 - (t - 0.84) / 0.16) + 2
        yy = base_y - t * h
        disc(cx, yy, r, gold)
        disc(cx - r * 0.34, yy, r * 0.55, gold_hi)
    rect(cx - 2, base_y - h - 26, 4, 28, gold_hi)
    disc(cx, base_y - h - 30, 6, gold_hi)
    rect(cx - 1.5, base_y - h - 52, 3, 20, gold_hi)
    rect(cx - 7, base_y - h - 45, 14, 3, gold_hi)


def draw_hero(x0, y0, x1, y1):
    """Kyiv at dawn: tall scene, gradient sky, domes, burning Oasis mall,
    and a thick dark smoke column.  All coordinates final, scaled inside."""
    X0, Y0, X1, Y1 = x0 * SS, y0 * SS, x1 * SS, y1 * SS
    W = X1 - X0
    horizon = Y1 - 92
    rng = LCG(20261203)

    # sky
    vgrad(X0, Y0, W, horizon - Y0, [
        (0.00, (22, 24, 58)),
        (0.42, (58, 44, 94)),
        (0.68, (120, 62, 86)),
        (0.88, (196, 104, 70)),
        (1.00, (240, 160, 82)),
    ])
    # stars, fading as the sky lightens
    for _ in range(210):
        sx = X0 + rng.rand(int(W))
        sy = Y0 + rng.rand(int((horizon - Y0) * 0.52))
        f = 1.0 - (sy - Y0) / max(1.0, (horizon - Y0) * 0.52)
        c = (int(120 + 120 * f), int(120 + 115 * f), int(150 + 100 * f))
        rect(sx, sy, 2, 2, c)
    # sun glow, low on the horizon right of centre
    sunx = X0 + W * 0.70
    disc_blend(sunx, horizon - 16, 190, (255, 170, 88), 0.16)
    disc_blend(sunx, horizon - 16, 120, (255, 182, 96), 0.22)
    disc_blend(sunx, horizon - 16, 64, (255, 205, 125), 0.35)

    # far skyline
    fx = X0
    while fx < X1:
        bw = rng.range(46, 120)
        bh = rng.range(26, 120)
        rect(fx, horizon - bh, bw, bh, (40, 44, 74))
        fx += bw + rng.range(2, 14)
    # mid skyline
    mx = X0 - 10
    while mx < X1:
        bw = rng.range(56, 150)
        bh = rng.range(60, 205)
        rect(mx, horizon - bh, bw, bh, (27, 30, 52))
        mx += bw + rng.range(3, 16)
    # gold domes on the mid skyline, left of centre
    draw_dome(X0 + W * 0.285, horizon - 118, 74, 108, rng)
    draw_dome(X0 + W * 0.352, horizon - 96, 54, 82, rng)

    # ground band
    rect(X0, horizon, W, Y1 - horizon, (15, 16, 25))
    # near blocks
    nx = X0
    while nx < X1:
        bw = rng.range(60, 170)
        bh = rng.range(18, 74)
        rect(nx, horizon - bh + 26, bw, bh + (Y1 - horizon) - 26, (11, 12, 20))
        nx += bw + rng.range(4, 20)

    # the Oasis mall: a wide foreground block, right of centre
    mall_x = X0 + W * 0.545
    mall_w = W * 0.295
    mall_top = horizon - 148
    mall_h = (Y1 - 26) - mall_top
    rect(mall_x, mall_top, mall_w, mall_h, (34, 29, 36))
    rect(mall_x, mall_top, mall_w, 10, (52, 44, 50))
    # lit shopfront windows, jittered
    for r_ in range(4):
        for c_ in range(11):
            if rng.rand(5) == 0:
                continue
            wx = mall_x + 16 + c_ * (mall_w - 32) / 11 + rng.range(-4, 4)
            wy = mall_top + 84 + r_ * 30 + rng.range(-3, 3)
            rect(wx, wy, 13, 17, (255, 196, 104) if rng.rand(4) else (214, 226, 235))
    # the OASIS sign
    draw_text_c((mall_x + mall_w / 2) / SS, (mall_top + 12) / SS, "OASIS",
                2.6, (255, 214, 130), bold=True)
    draw_text_c((mall_x + mall_w / 2) / SS, (mall_top + 56) / SS,
                "SHOPPING CENTRE", 1.1, (226, 220, 205))

    # fire on the mall's right shoulder
    fire_x = mall_x + mall_w * 0.80
    fire_y = mall_top + 6
    disc_blend(fire_x, fire_y, 120, (255, 122, 30), 0.20)
    disc_blend(fire_x, fire_y, 74, (255, 150, 44), 0.30)
    frng = LCG(777)
    for i in range(16):
        fx2 = fire_x + frng.range(-52, 52)
        fh = frng.range(26, 74)
        fw = frng.range(9, 18)
        for k in range(6):
            t = k / 5.0
            rr = fw * (1 - t * 0.78)
            col = (255, 128, 30) if k < 2 else ((255, 176, 52) if k < 4 else (255, 224, 140))
            disc(fx2, fire_y - t * fh, rr, col)
    # sparks
    for _ in range(46):
        sx = fire_x + frng.range(-70, 70)
        sy = fire_y - frng.range(6, 120)
        rect(sx, sy, 3, 3, (255, 214, 130))

    # THE SMOKE COLUMN: thick, dark, defined - layered discs, dense core
    sx0 = fire_x - 6
    sy0 = fire_y - 26
    steps = 44
    for i in range(steps):
        t = i / (steps - 1)
        cy = sy0 - t * (sy0 - Y0 - 66)
        cx = sx0 - t * 120 + (rng.range(-9, 9))
        r = 20 + t * 88
        disc_blend(cx, cy, r, (74, 68, 80), 0.20)          # rim / edge body
        disc_blend(cx - r * 0.12, cy, r * 0.72, (44, 41, 52), 0.30)  # body
        disc_blend(cx - r * 0.10, cy, r * 0.45, (26, 24, 33), 0.34)  # dense core
    # a dark cap where the column leaves the fire
    disc_blend(sx0, sy0, 34, (24, 22, 30), 0.5)

    # hero frame + caption bar
    rect(X0, Y0, W, 3, INK)
    rect(X0, Y1 - 3, W, 3, INK)
    rect(X0, Y0, 3, Y1 - Y0, INK)
    rect(X1 - 3, Y0, 3, Y1 - Y0, INK)
    cap_y = Y1 - 40
    rect(X0 + 3, cap_y, W - 6, 37, (12, 12, 16))
    draw_text(x0 + 10, y0 + (cap_y - Y0) / SS + 4,
              "KYIV AT DAWN - THE OASIS CENTRE BURNS IN OBOLON AFTER THE NIGHT'S STRIKES",
              1.35, WHITE, bold=True)
    draw_text_r(x1 - 10, y0 + (cap_y - Y0) / SS + 4, "LEAD PICTURE", 1.35, AMBER, bold=True)


# ---------------------------------------------------------------- hormuz
def draw_hormuz(x, y, w, h):
    """Schematic Strait of Hormuz panel (final coords)."""
    X, Y, W, H = x * SS, y * SS, w * SS, h * SS
    rect(X, Y, W, H, (23, 62, 72))                       # water
    land = (203, 182, 138)
    # Arabia (top-left) and Iran (bottom-right) as chunky coast masses
    rect(X, Y, W * 0.52, H * 0.34, land)
    rect(X, Y, W * 0.30, H * 0.52, land)
    disc(X + W * 0.50, Y + H * 0.30, 16, land)
    rect(X + W * 0.60, Y + H * 0.66, W * 0.40, H * 0.34, land)
    rect(X + W * 0.74, Y + H * 0.50, W * 0.26, H * 0.50, land)
    disc(X + W * 0.62, Y + H * 0.70, 14, land)
    # dashed tanker route through the strait
    rng = LCG(4242)
    for i in range(9):
        t = i / 8.0
        dx = X + W * (0.16 + 0.62 * t)
        dy = Y + H * (0.72 - 0.30 * t)
        rect(dx, dy, 9, 3, (240, 238, 228))
    # sea mine, spiked disc
    mxp, myp = X + W * 0.44, Y + H * 0.52
    disc(mxp, myp, 8, (16, 16, 18))
    for a in range(8):
        import math
        ex = mxp + int(13 * math.cos(a * math.pi / 4))
        ey = myp + int(13 * math.sin(a * math.pi / 4))
        rect(min(mxp, ex), min(myp, ey), max(2, abs(ex - mxp)), max(2, abs(ey - myp)), (16, 16, 18))
    # tanker with a fire at its stern
    tx, ty = X + W * 0.60, Y + H * 0.40
    rect(tx, ty, 64, 9, (18, 18, 22))
    rect(tx + 8, ty - 8, 20, 8, (18, 18, 22))
    rect(tx + 44, ty - 6, 10, 6, (200, 60, 40))
    disc_blend(tx + 58, ty - 8, 17, (255, 130, 36), 0.55)
    disc(tx + 58, ty - 10, 6, (255, 200, 110))
    rect(X, Y, W, 2, INK); rect(X, Y + H - 2, W, 2, INK)
    rect(X, Y, 2, H, INK); rect(X + W - 2, Y, 2, H, INK)


# ---------------------------------------------------------------- content
TOP_STORIES = [
    ("AP - CONFIRMED", "SYRIA'S NAVY CHIEF KILLED IN SAUDI ARABIA",
     "Three other officers died; Houthi missile debris wounded four in Riyadh."),
    ("REUTERS - CONFIRMED", "NVIDIA'S HUANG CONTRADICTED ON CHIPS",
     "Huang told senators Nvidia chips reach China illicitly; his top lawyer contradicted him."),
    ("REUTERS - CONFIRMED", "BITCOIN PLUNGES 14% TO A TWO-YEAR LOW",
     "The crypto market slipped below $2 trillion in a day as AI shares fell on Wall Street."),
    ("REUTERS - CONFIRMED", "SENATE VOTES TO RELEASE THE EPSTEIN FILES",
     "The Senate voted unanimously for the Epstein Files Act II; the House backed it 419-4."),
]

# (head, body, label)
REGIONS = [
    ("EUROPE", [
        ("GERMANY SUMMONS MOSCOW ENVOY", "Berlin summons Russia's envoy over the damaged Kyiv embassy.", "CONFIRMED"),
        ("DENMARK-FRANCE NUCLEAR PACT", "Frederiksen and Macron sign a declaration on deterrence.", "CONFIRMED"),
        ("'MACRON-BURNHAM CALL' IS FAKE", "A viral claim of a call with Manchester's mayor is fabricated.", "CLAIM"),
        ("UK TO BAN RANSOM PAYMENTS", "Hospitals, schools and councils barred from paying ransomware gangs.", "CONFIRMED"),
        ("VATICAN PANEL FAULTS CHURCH", "Report faults efforts to help survivors of clergy sexual abuse.", "CONFIRMED"),
        ("FRANCE POVERTY AT 20-YEAR HIGH", "5.6 million people in metropolitan France now live in poverty.", "REPORTED"),
        ("UK ARRESTS TWO OVER IRAN LINKS", "Police arrest two in London over help for Iran's spies.", "REPORTED"),
    ]),
    ("AFRICA", [
        ("UN GUESTHOUSE HIT IN DARFUR", "Drone strike on aid workers' lodging in Nyala condemned by UN.", "CONFIRMED"),
        ("UAE QUITS SUDAN MEDIATION", "Abu Dhabi walks away from talks to end Sudan's war.", "CONFIRMED"),
        ("UN SEEKS $2.88BN FOR THE HORN", "Guterres warns of famine in Sudan, South Sudan and Somalia.", "CONFIRMED"),
    ]),
    ("MIDDLE EAST", [
        ("GAZA TENTS FLOODED BY STORMS", "Winter storms flood 20,000+ shelters; families face the cold.", "CONFIRMED"),
        ("500 US TROOPS FOR GAZA FORCE", "First troops could deploy within 60 days, officials say.", "REPORTED"),
        ("ISRAEL COALITION SHIFTS", "Six lawmakers break from Bennett's camp.", "CONFIRMED"),
        ("BEIRUT ROADS BLOCKED", "Protesters rally a third day as a Hezbollah case hits court.", "CONFIRMED"),
        ("US SANCTIONS PAKISTAN NETWORK", "Treasury cuts UBL's UAE branches over Iran evasion.", "CONFIRMED"),
    ]),
    ("CLIMATE, SCIENCE & TECH", [
        ("HOTTEST NOVEMBER ON RECORD", "Copernicus: 2.05C above pre-industrial. November data, reported today.", "CONFIRMED"),
        ("STRONGEST EL NINO SINCE 1950", "WMO: the record event nears its peak and runs into 2027.", "FORECAST"),
        ("MORE FOOD, MORE HUNGER", "FAO: farm output up 62% since 2000, yet 545 million went hungry.", "CONFIRMED"),
        ("ENCRYPTION ALARM SOUNDED", "Big Tech and the NSA urge post-quantum encryption.", "CONFIRMED"),
    ]),
    ("ASIA-PACIFIC", [
        ("INDIA EXPANDS PARLIAMENT", "Rajya Sabha votes to enlarge parliament, redraw map by 17%.", "REPORTED"),
        ("KIM ENDS CHINA STATE VISIT", "Kim tours Tianjin's industry after talks with Xi Jinping.", "CONFIRMED"),
        ("NEPAL DECLARES 3,915 DEAD", "August's flood toll finalised, including 623 foreigners.", "CONFIRMED"),
        ("SEOUL COURT UPHOLDS SENTENCE", "Five-year term for South Korea's former first lady stands.", "REPORTED"),
        ("CHINA SHOWS STEALTH JET", "AUC unveils a light fighter in crewed and uncrewed versions.", "REPORTED"),
        ("37 DEAD IN PAPUA UNREST", "Deaths mount in West Papua as unrest spreads.", "REPORTED"),
        ("MYANMAR JUNTA BOMBS HOSPITALS", "Reuters counts 144 junta airstrikes on hospitals and schools.", "REPORTED"),
        ("MALAYSIA ACQUITS MUHYIDDIN", "Ex-PM cleared of a sedition charge after a royal pardon.", "CONFIRMED"),
        ("HASINA RETURN DELAYED", "Bangladesh's ex-PM says extradition row delays her return.", "REPORTED"),
    ]),
    ("AMERICAS", [
        ("COURT SCEPTICAL ON RIFLE BANS", "Justices question state bans on powerful semiautomatic rifles.", "CONFIRMED"),
        ("DOORDASH DEAL CALLED 'ILLEGAL'", "Four Senate Democrats urge the DOJ to probe the $17bn takeover.", "CONFIRMED"),
        ("CANADA MISSES CLIMATE GOAL", "PM Carney concedes the 2030 emissions target will be missed.", "CONFIRMED"),
        ("GONZALEZ HEADS HOME", "Venezuela's opposition leader to return from exile in Spain.", "REPORTED"),
        ("AMAZON FIRE WARNING", "Brazil warns the rainforest faces worsening wildfires.", "REPORTED"),
        ("PARAGUAY EX-FIRST LADY CHARGED", "Prosecutors file a $350,000 money-laundering case.", "REPORTED"),
        ("HAITI OPENS NEW HOSPITAL", "Public hospital opens after gang violence shut the main one.", "REPORTED"),
    ]),
]
COL_SECTIONS = [[0, 3], [4, 1], [2, 5]]   # region indexes per column, load-balanced


# ---------------------------------------------------------------- compose
def draw_item(x, y, head, body, label, colw):
    """Run-in brief: bold head, body, maroon label.  Returns height used."""
    u = 1.0
    lh = 9.2
    words = []
    for w in head.split():
        words.append((w, True, INK))
    words.append(("-", False, INK))
    for w in body.split():
        words.append((w, False, INK))
    words.append(("[" + label + "]", True, MAROON))
    cx = x
    cy = y
    space = 6 * u
    for w, bold, col in words:
        ww = text_w(w, u)
        if cx > x and cx + ww > x + colw:
            cx = x
            cy += lh
        draw_text(cx, cy, w, u, col, bold)
        cx += ww + space
    return (cy - y) + lh + 2


def draw_region(x, y, name, items, colw):
    draw_text(x, y, name, 1.5, INK, bold=True)
    rect(x * SS, (y + 11) * SS, colw * SS, 2, RULE)
    cy = y + 15
    for head, body, label in items:
        cy += draw_item(x, cy, head, body, label, colw)
    return cy


def compose():
    rect(0, 0, RW, RH, PAPER)
    M = 24                      # margin, final px
    CW = FW - 2 * M             # content width

    # ---- masthead
    draw_text_c(FW / 2, 8, "THE DAILY WORLD", 6.0, INK, bold=True)
    rect(M * SS, 56 * SS, CW * SS, 3, RULE)
    rect(M * SS, 61 * SS, CW * SS, 1, RULE)
    draw_text(M, 66, "THURSDAY, 3 DECEMBER 2026", 1.4, INK, bold=True)
    draw_text_c(FW / 2, 66, "41 STORIES - ALL FROM ONE DAY", 1.4, INK)
    draw_text_r(FW - M, 66, "EVERY STORY LABELLED", 1.4, INK, bold=True)

    # ---- hero (a full third of the page height)
    draw_hero(M, 82, FW - M, 82 + 312)

    # ---- lead headline + key-fact strip
    hy = 402
    draw_text(M, hy, "RUSSIA BATTERS KYIV - OASIS MALL HIT,", 3.2, INK, bold=True)
    draw_text(M, hy + 25, "AT LEAST 24 DEAD ACROSS UKRAINE", 3.2, INK, bold=True)
    sy = hy + 54
    rect(M * SS, sy * SS, CW * SS, 24 * SS, BAND)
    draw_text(M + 10, sy + 6, "4 DEAD AT THE MALL - 53 INJURED IN KYIV - GERMAN EMBASSY DAMAGED",
              1.5, WHITE, bold=True)
    draw_text_r(FW - M - 10, sy + 6, "[CONFIRMED]", 1.5, AMBER, bold=True)

    # ---- top stories, four columns
    ty = sy + 32
    colw4 = (CW - 3 * 14) / 4.0
    for i, (kick, head, body) in enumerate(TOP_STORIES):
        x = M + i * (colw4 + 14)
        draw_text(x, ty, kick, 1.05, MAROON, bold=True)
        draw_para(x, ty + 11, head, 1.6, 13.5, INK, colw4, bold=True)
        draw_para(x, ty + 38, body, 1.18, 10.5, INK_SOFT, colw4)
    rect(M * SS, (ty + 74) * SS, CW * SS, 2, RULE)

    # ---- Hormuz strip: map left, story right
    py = ty + 82
    draw_hormuz(M, py, 208, 54)
    tx = M + 222
    draw_text(tx, py, "TANKER AFIRE IN THE STRAIT OF HORMUZ", 1.6, INK, bold=True)
    draw_text(tx, py + 15, "[CLAIM - IRAN'S REVOLUTIONARY GUARD]", 1.05, MAROON, bold=True)
    draw_para(tx, py + 27, "Iran's Guard says a tanker struck a sea mine on an "
              "'unauthorised' route through the strait. The claim is asserted, not proven.",
              1.18, 10.5, INK_SOFT, FW - M - tx)
    rect(M * SS, (py + 60) * SS, CW * SS, 2, RULE)

    # ---- regional columns
    ry = py + 68
    colw = (CW - 2 * 16) / 3.0
    ends = []
    for ci, sec_ids in enumerate(COL_SECTIONS):
        x = M + ci * (colw + 16)
        cy = ry
        for si in sec_ids:
            name, items = REGIONS[si]
            cy = draw_region(x, cy, name, items, colw)
            cy += 3
        ends.append(cy)
    if os.environ.get("DAILY_DEBUG"):
        print("column ends:", ends, "footer starts:", 966)

    # ---- footer: in numbers, date check, legend
    fy = 966
    rect(M * SS, fy * SS, CW * SS, 22 * SS, BAND)
    draw_text(M + 10, fy + 5,
              "IN NUMBERS: 24+ DEAD - 53 INJURED IN KYIV - 419-4 EPSTEIN VOTE - BITCOIN -14% - $2.88BN FOR THE HORN - 3,915 DEAD IN NEPAL",
              1.28, WHITE, bold=True)
    by = fy + 28
    rect(M * SS, by * SS, 618 * SS, 28 * SS, PAPER_DARK)
    rect(M * SS, by * SS, 618 * SS, 1 * SS, RULE)
    draw_para(M + 8, by + 3,
              "DATE CHECK - LEFT OUT, NOT 3 DECEMBER: WARREN BUFFETT'S DEATH (ANNOUNCED 1 DEC), "
              "JAPAN'S 1 DEC SCIENCE AND FOOTBALL RESULTS, THE NBA'S EUROPE PLAN (2 DEC).",
              1.12, 9.5, INK, 602)
    draw_para(M + 634, by + 3,
              "LABELS: CONFIRMED = WIRE-VERIFIED. REPORTED = SINGLE SOURCE. "
              "CLAIM = ASSERTED, NOT PROVEN. FORECAST = A PREDICTION.",
              1.12, 9.5, INK, CW - 634)


# ---------------------------------------------------------------- output
def downscale_and_grain():
    """2x2 box downscale, then a deterministic newsprint grain pass."""
    out = bytearray(FW * FH * 3)
    for oy in range(FH):
        r0 = (oy * SS) * RW * 3
        for ox in range(FW):
            i0 = r0 + (ox * SS) * 3
            i1 = i0 + RW * 3
            o = (oy * FW + ox) * 3
            for ch in range(3):
                out[o + ch] = (buf[i0 + ch] + buf[i0 + 3 + ch] +
                               buf[i1 + ch] + buf[i1 + 3 + ch]) // 4
    rng = LCG(987654321)
    half = GRAIN_AMP
    for by in range(0, FH, GRAIN_BLOCK):
        for bx in range(0, FW, GRAIN_BLOCK):
            n = rng.range(-half, half)
            if n == 0:
                continue
            for yy in range(by, min(FH, by + GRAIN_BLOCK)):
                base = (yy * FW + bx) * 3
                for xx in range(GRAIN_BLOCK):
                    if bx + xx >= FW:
                        break
                    o = base + xx * 3
                    for ch in range(3):
                        v = out[o + ch] + n
                        out[o + ch] = 0 if v < 0 else (255 if v > 255 else v)
    return out


def encode_png(px):
    raw = bytearray()
    stride = FW * 3
    prev = bytearray(stride)
    for yy in range(FH):
        row = px[yy * stride:(yy + 1) * stride]
        filt = bytearray(stride)
        for i in range(stride):
            filt[i] = (row[i] - prev[i]) & 0xFF
        raw.append(2)  # Up filter
        raw += filt
        prev = row
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", FW, FH, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def main():
    compose()
    px = downscale_and_grain()
    data = encode_png(px)
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        os.makedirs(outdir, exist_ok=True)
        path = os.path.join(outdir, "entry.png")
        with open(path, "wb") as f:
            f.write(data)
    except OSError:
        os.makedirs("out", exist_ok=True)
        path = os.path.join("out", "entry.png")
        with open(path, "wb") as f:
            f.write(data)
    print("wrote", path, len(data), "bytes")


if __name__ == "__main__":
    main()
