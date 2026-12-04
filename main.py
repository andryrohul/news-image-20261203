#!/usr/bin/env python3
"""THE DAILY WORLD - one-image summary of Thursday 3 December 2026.
Fresh V2 build: richer dawn-Kyiv hero, Hormuz map, markets panel,
38 date-checked stories. Python standard library only; own PNG encoder.
Renders at 2x and downscales (supersampling). Deterministic (LCG only).
"""
import os, struct, zlib

SS = 2                      # supersampling factor
FW, FH = 1000, 1024         # final size
W, H = FW * SS, FH * SS     # render size

# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def blend(self, x, y, c, a):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            p = self.px
            p[i] = int(p[i] + (c[0] - p[i]) * a)
            p[i + 1] = int(p[i + 1] + (c[1] - p[i + 1]) * a)
            p[i + 2] = int(p[i + 2] + (c[2] - p[i + 2]) * a)

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def vgrad(self, x, y, w, h, stops):
        """Vertical gradient; stops = [(pos0..1, colour), ...]."""
        for yy in range(y, y + h):
            t = (yy - y) / max(1, h - 1)
            for k in range(len(stops) - 1):
                p0, c0 = stops[k]
                p1, c1 = stops[k + 1]
                if p0 <= t <= p1:
                    f = 0.0 if p1 == p0 else (t - p0) / (p1 - p0)
                    c = tuple(int(c0[i] + (c1[i] - c0[i]) * f) for i in range(3))
                    break
            else:
                c = stops[-1][1]
            self.rect(x, yy, w, 1, c)

    def disc(self, cx, cy, r, c, a=1.0):
        for yy in range(cy - r, cy + r + 1):
            dy = yy - cy
            rem = r * r - dy * dy
            if rem < 0:
                continue
            dx = int(rem ** 0.5)
            for xx in range(cx - dx, cx + dx + 1):
                if a >= 1.0:
                    self.set(xx, yy, c)
                else:
                    self.blend(xx, yy, c, a)

    def soft_disc(self, cx, cy, r, c, a):
        """Radial-falloff disc for glows and smoke."""
        if r <= 0:
            return
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d2 = (xx - cx) ** 2 + (yy - cy) ** 2
                if d2 < r * r:
                    f = 1.0 - (d2 ** 0.5) / r
                    self.blend(xx, yy, c, a * f * f)

    def line(self, x0, y0, x1, y1, c, th=2, a=1.0):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        r = max(0, th // 2)
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i // n
            y = y0 + (y1 - y0) * i // n
            if r == 0:
                if a >= 1.0:
                    self.set(x, y, c)
                else:
                    self.blend(x, y, c, a)
            else:
                self.disc(x, y, r, c, a)

    def poly(self, pts, c, a=1.0):
        ys = [p[1] for p in pts]
        for yy in range(min(ys), max(ys) + 1):
            xs = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    xs.append(x0 + (yy - y0) * (x1 - x0) // (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                for xx in range(xs[i], xs[i + 1] + 1):
                    if a >= 1.0:
                        self.set(xx, yy, c)
                    else:
                        self.blend(xx, yy, c, a)

# ---------------------------------------------------------------- rng
class LCG:
    def __init__(self, seed):
        self.s = seed
    def next(self, n):
        self.s = (self.s * 1103515245 + 12345) & 0x7FFFFFFF
        return self.s % n

# ---------------------------------------------------------------- font (5x7)
_F = {
 'A': "01110 10001 10001 11111 10001 10001 10001",
 'B': "11110 10001 10001 11110 10001 10001 11110",
 'C': "01110 10001 10000 10000 10000 10001 01110",
 'D': "11100 10010 10001 10001 10001 10010 11100",
 'E': "11111 10000 10000 11110 10000 10000 11111",
 'F': "11111 10000 10000 11110 10000 10000 10000",
 'G': "01110 10001 10000 10111 10001 10001 01111",
 'H': "10001 10001 10001 11111 10001 10001 10001",
 'I': "01110 00100 00100 00100 00100 00100 01110",
 'J': "00111 00010 00010 00010 00010 10010 01100",
 'K': "10001 10010 10100 11000 10100 10010 10001",
 'L': "10000 10000 10000 10000 10000 10000 11111",
 'M': "10001 11011 10101 10101 10001 10001 10001",
 'N': "10001 11001 10101 10011 10001 10001 10001",
 'O': "01110 10001 10001 10001 10001 10001 01110",
 'P': "11110 10001 10001 11110 10000 10000 10000",
 'Q': "01110 10001 10001 10001 10101 10010 01101",
 'R': "11110 10001 10001 11110 10100 10010 10001",
 'S': "01111 10000 10000 01110 00001 00001 11110",
 'T': "11111 00100 00100 00100 00100 00100 00100",
 'U': "10001 10001 10001 10001 10001 10001 01110",
 'V': "10001 10001 10001 10001 10001 01010 00100",
 'W': "10001 10001 10001 10101 10101 10101 01010",
 'X': "10001 01010 00100 00100 00100 01010 10001",
 'Y': "10001 01010 00100 00100 00100 00100 00100",
 'Z': "11111 00001 00010 00100 01000 10000 11111",
 '0': "01110 10001 10011 10101 11001 10001 01110",
 '1': "00100 01100 00100 00100 00100 00100 01110",
 '2': "01110 10001 00001 00010 00100 01000 11111",
 '3': "11111 00010 00100 00010 00001 10001 01110",
 '4': "00010 00110 01010 10010 11111 00010 00010",
 '5': "11111 10000 11110 00001 00001 10001 01110",
 '6': "00110 01000 10000 11110 10001 10001 01110",
 '7': "11111 00001 00010 00100 01000 01000 01000",
 '8': "01110 10001 10001 01110 10001 10001 01110",
 '9': "01110 10001 10001 01111 00001 00010 01100",
 ' ': "00000 00000 00000 00000 00000 00000 00000",
 '.': "00000 00000 00000 00000 00000 01100 01100",
 ',': "00000 00000 00000 00000 01100 00100 01000",
 "'": "00100 00100 01000 00000 00000 00000 00000",
 '-': "00000 00000 00000 01110 00000 00000 00000",
 '%': "11001 11010 00010 00100 01000 01011 10011",
 '$': "00100 01111 10100 01110 00101 11110 00100",
 ':': "00000 01100 01100 00000 01100 01100 00000",
 ';': "00000 01100 01100 00000 01100 00100 01000",
 '!': "00100 00100 00100 00100 00100 00000 00100",
 '?': "01110 10001 00001 00110 00100 00000 00100",
 '(': "00010 00100 01000 01000 01000 00100 00010",
 ')': "01000 00100 00010 00010 00010 00100 01000",
 '&': "01100 10010 10100 01000 10101 10010 01101",
 '/': "00001 00010 00010 00100 01000 01000 10000",
 '+': "00000 00100 00100 01110 00100 00100 00000",
 '°': "01100 10010 10010 01100 00000 00000 00000",
 '·': "00000 00000 00000 01100 01100 00000 00000",
 '"': "01010 01010 00000 00000 00000 00000 00000",
 '*': "00000 00100 10101 01110 10101 00100 00000",
 '#': "01010 01010 11111 01010 11111 01010 01010",
 '@': "01110 10001 10111 10101 10110 10000 01110",
 '=': "00000 00000 01110 00000 01110 00000 00000",
}
FONT = {k: v.split() for k, v in _F.items()}

def text_w(s, u):
    return len(s) * 6 * u

def draw_text(cv, x, y, s, u, c, bold=False, align='l', a=1.0):
    s = s.upper()
    w = text_w(s, u)
    if align == 'c':
        x -= w // 2
    elif align == 'r':
        x -= w
    for ch in s:
        g = FONT.get(ch, FONT[' '])
        for r in range(7):
            row = g[r]
            for col in range(5):
                if row[col] == '1':
                    cv.rect(x + col * u, y + r * u, u, u, c) if a >= 1.0 else \
                        _blend_rect(cv, x + col * u, y + r * u, u, c, a)
                    if bold:
                        cv.rect(x + col * u + max(1, u // 2), y + r * u, u, u, c) if a >= 1.0 else \
                            _blend_rect(cv, x + col * u + max(1, u // 2), y + r * u, u, c, a)
        x += 6 * u
    return w

def _blend_rect(cv, x, y, u, c, a):
    for yy in range(y, y + u):
        for xx in range(x, x + u):
            cv.blend(xx, yy, c, a)

def wrap(s, u, maxw):
    words = s.upper().split()
    lines, cur = [], ''
    for wd in words:
        t = wd if not cur else cur + ' ' + wd
        if text_w(t, u) <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines

# ---------------------------------------------------------------- colours
PAPER = (246, 241, 228)
INK = (22, 20, 18)
RED = (168, 30, 26)
GREY = (92, 86, 76)
RULE = (40, 36, 30)

cv = Canvas(W, H, PAPER)
rng = LCG(20261203)

def X(v):
    return int(v * SS)

# ================================================================ masthead
cv.rect(0, X(6), W, X(3), INK)
draw_text(cv, W // 2, X(14), "THE DAILY WORLD", 15, INK, bold=True, align='c')
cv.rect(0, X(62), W, X(2), INK)
cv.rect(0, X(66), W, X(6), INK)
# dateline bar (inverted)
cv.rect(0, X(76), W, X(21), INK)
draw_text(cv, X(14), X(82), "THURSDAY 3 DECEMBER 2026", 3, PAPER, bold=True)
draw_text(cv, W // 2, X(82), "THE WORLD'S NEWS OF ONE DAY, ON ONE PAGE", 3, PAPER, align='c')
draw_text(cv, W - X(14), X(82), "GLOBAL EDITION · NO. 338", 3, PAPER, align='r')

# ================================================================ lead text
draw_text(cv, X(14), X(104), "UKRAINE WAR · THIRD STRAIGHT DAY OF STRIKES", 3, RED, bold=True)
draw_text(cv, X(14), X(120), "RUSSIAN STRIKES BATTER KYIV -", 8, INK, bold=True)
draw_text(cv, X(14), X(150), "SHOPPING CENTRE HIT, AT LEAST 24 DEAD", 8, INK, bold=True)
draw_text(cv, X(14), X(190),
          "Missiles and drones hit the capital before dawn and set the Oasis mall ablaze in Obolon.",
          3, GREY)
cv.rect(0, X(206), W, X(2), RULE)

# ================================================================ hero: dawn Kyiv
HX, HY, HW, HH = 0, X(210), W, X(216)
# sky gradient: deep indigo -> violet -> amber horizon
cv.vgrad(HX, HY, HW, HH, [(0.0, (16, 20, 52)), (0.35, (52, 44, 92)),
                          (0.62, (122, 74, 96)), (0.82, (214, 122, 62)),
                          (1.0, (240, 168, 84))])
# stars fading toward horizon
for i in range(240):
    sx = rng.next(HW)
    sy = HY + rng.next(int(HH * 0.5))
    fade = 1.0 - (sy - HY) / (HH * 0.55)
    if fade > 0.15:
        cv.blend(sx, sy, (235, 238, 255), 0.55 * fade)
        if i % 5 == 0:
            cv.blend(sx + 1, sy, (235, 238, 255), 0.3 * fade)
# dawn glow, left of centre
GX, GY = HX + int(HW * 0.34), HY + int(HH * 0.86)
for r, a in ((300, 0.10), (210, 0.14), (130, 0.20), (70, 0.30)):
    cv.soft_disc(GX, GY, r, (255, 196, 110), a)
cv.disc(GX, GY, 17, (255, 224, 150))
cv.disc(GX, GY, 11, (255, 240, 200))

def skyline(ybase, colour, seed, hmin, hmax, step):
    r = LCG(seed)
    x = -10
    while x < HW:
        bw = step + r.next(step)
        bh = hmin + r.next(hmax - hmin)
        cv.rect(x, ybase - bh, bw, bh, colour)
        if r.next(3) == 0:  # rooftop notch / antenna
            cv.rect(x + bw // 3, ybase - bh - 8, 3, 8, colour)
        x += bw + r.next(14)

HOR = HY + HH  # horizon / ground line
# far layer
skyline(HOR - X(58), (58, 56, 96), 11, X(18), X(46), X(16))
# river band with dawn reflection
cv.vgrad(0, HOR - X(58), HW, X(26), [(0.0, (96, 74, 92)), (1.0, (52, 44, 74))])
for i in range(160):
    rx = rng.next(HW)
    ry = HOR - X(56) + rng.next(X(22))
    ln = 4 + rng.next(16)
    cv.line(rx, ry, rx + ln, ry, (255, 190, 110), 1, 0.35)
# mid layer
skyline(HOR - X(30), (34, 32, 58), 23, X(24), X(66), X(20))

def dome(cx, base, wdt, colour, gold):
    """Church dome: drum + onion bulb + spire + cross."""
    cv.rect(cx - wdt // 4, base - X(16), wdt // 2, X(16), colour)
    cv.poly([(cx - wdt // 2, base - X(14)), (cx - wdt // 3, base - X(34)),
             (cx, base - X(48)), (cx + wdt // 3, base - X(34)),
             (cx + wdt // 2, base - X(14))], gold)
    cv.line(cx, base - X(48), cx, base - X(60), gold, 3)
    cv.line(cx - X(4), base - X(55), cx + X(4), base - X(55), gold, 3)
    cv.blend(cx - wdt // 6, base - X(30), (255, 240, 190), 0.5)

GOLD = (198, 152, 52)
dome(int(HW * 0.16), HOR - X(30), X(52), (34, 32, 58), GOLD)
dome(int(HW * 0.225), HOR - X(30), X(38), (34, 32, 58), (178, 134, 44))
# near layer
skyline(HOR, (16, 15, 26), 37, X(16), X(52), X(24))
dome(int(HW * 0.60), HOR, X(64), (16, 15, 26), GOLD)
# lit windows in near blocks
for i in range(130):
    wx = rng.next(HW)
    wy = HOR - X(46) + rng.next(X(40))
    cv.blend(wx, wy, (255, 205, 120), 0.75)
# the Oasis mall, right side: long block, sign, fire, smoke
MX, MY = int(HW * 0.70), HOR - X(64)
MW, MH = int(HW * 0.27), X(64)
cv.rect(MX, MY, MW, MH, (24, 22, 34))
cv.rect(MX, MY, MW, X(5), (52, 48, 66))
for i in range(26):  # mall windows, some blown dark
    wx = MX + X(6) + (i % 13) * X(19)
    wy = MY + X(12) + (i // 13) * X(16)
    cv.rect(wx, wy, X(11), X(9), (240, 190, 110) if i % 4 else (10, 10, 14))
draw_text(cv, MX + MW // 2, MY + X(24), "OASIS", 5, (250, 246, 235), bold=True, align='c')
# smoke plume: layered soft discs rising and drifting left
sm = LCG(99)
for i in range(46):
    t = i / 46.0
    cx = MX + int(MW * 0.62) - int(t * HW * 0.17) + sm.next(14) - 7
    cy = MY - int(t * HH * 0.66) - sm.next(8)
    r = int(X(13) + t * X(38))
    tone = 52 + int(t * 48) + sm.next(12)
    cv.soft_disc(cx, cy, r, (tone, tone - 4, tone - 2), 0.52)
    cv.soft_disc(cx, cy, r // 2, (30, 28, 34), 0.40)
# fire at the mall roof: halo, layered flames, bright core
FX, FY = MX + int(MW * 0.62), MY + X(2)
for r, a in ((X(46), 0.16), (X(30), 0.24), (X(18), 0.34)):
    cv.soft_disc(FX, FY, r, (255, 140, 40), a)
fl = LCG(7)
for i in range(26):
    fx = FX - X(16) + fl.next(X(32))
    fh = X(8) + fl.next(X(22))
    cv.poly([(fx - X(3), FY), (fx, FY - fh), (fx + X(3), FY)], (255, 120 + fl.next(80), 30))
cv.disc(FX, FY - X(4), X(6), (255, 226, 150))
for i in range(24):  # sparks
    sx = FX - X(22) + rng.next(X(44))
    sy = FY - X(6) - rng.next(X(30))
    cv.blend(sx, sy, (255, 190, 90), 0.8)
# foreground ground + street lights
cv.rect(0, HOR, HW, HY + HH - HOR, (12, 11, 18))
for i in range(30):
    lx = rng.next(HW)
    cv.blend(lx, HOR + X(3) + rng.next(X(4)), (255, 210, 130), 0.8)
cv.rect(0, HY, W, X(2), INK)
cv.rect(0, HY + HH, W, X(2), INK)

# caption + key-fact strip
draw_text(cv, X(14), X(430),
          "KYIV - Dawn over Obolon: smoke rises from the Oasis mall after Thursday's strike.",
          2, GREY)
cv.rect(0, X(444), W, X(24), INK)
draw_text(cv, W // 2, X(451),
          "24 KILLED ACROSS UKRAINE · 4 DEAD AT THE MALL · 53 INJURED IN KYIV · EMBASSY DAMAGED",
          3, PAPER, bold=True, align='c')

# ================================================================ content helpers
COLX = [X(14), X(341), X(668)]
COLW = X(318)
BODYU, HEADU = 2, 3
BLH = 17             # body line pitch, SS px
HLH = 24

def story_block(head, body, label, src, head_u=HEADU):
    """Return list of draw ops as (kind, text, u, colour, bold) lines."""
    lines = []
    for ln in wrap(head, head_u, COLW):
        lines.append(('h', ln, head_u))
    txt = body + '  ' + label + (' - ' + src if src else '')
    for ln in wrap(txt, BODYU, COLW):
        lines.append(('b', ln, BODYU))
    return lines

def block_h(lines):
    h = 0
    for kind, _, _ in lines:
        h += HLH if kind == 'h' else BLH
    return h

def draw_block(x, y, lines):
    for kind, ln, u in lines:
        if kind == 'h':
            draw_text(cv, x, y + 2, ln, u, INK, bold=True)
            y += HLH
        else:
            draw_text(cv, x, y + 2, ln, u, INK)
            y += BLH
    return y

# ================================================================ top stories row
TOP = [
 ("SYRIA NAVY CHIEF KILLED IN SAUDI ARABIA",
  "The commander and three other officers died; debris from an intercepted Houthi missile wounded four in Riyadh.",
  "CONFIRMED", "AP"),
 ("NVIDIA CHIEF: CHIPS REACH CHINA ILLICITLY",
  "Jensen Huang told senators he believes Nvidia's AI chips reach China illicitly; his top lawyer contradicted him.",
  "CONFIRMED", "Reuters"),
 ("SENATE UNANIMOUS FOR EPSTEIN FILES RELEASE",
  "The Epstein Files Transparency Act II passed without one objection, a day after the House backed it 419-4.",
  "CONFIRMED", "Reuters"),
]
y = X(476)
tops = [story_block(*t) for t in TOP]
for i, blk in enumerate(tops):
    draw_block(COLX[i], y, blk)
top_h = max(block_h(b) for b in tops)
y += top_h + X(6)
cv.rect(X(14), y, W - X(28), X(1), RULE)
y += X(8)

# ================================================================ panels row: Hormuz + markets
PANEL_H = X(96)
# --- Hormuz map panel
PX0, PY0, PW = X(14), y, X(478)
cv.rect(PX0, PY0, PW, PANEL_H, (178, 205, 224))
cv.vgrad(PX0, PY0, PW, PANEL_H, [(0.0, (168, 198, 220)), (1.0, (140, 178, 205))])
LAND = (226, 214, 178)
# Iran (north shore)
cv.poly([(PX0, PY0), (PX0 + PW, PY0), (PX0 + PW, PY0 + X(24)),
         (PX0 + X(400), PY0 + X(31)), (PX0 + X(336), PY0 + X(27)),
         (PX0 + X(306), PY0 + X(39)), (PX0 + X(268), PY0 + X(45)),
         (PX0 + X(214), PY0 + X(34)), (PX0 + X(150), PY0 + X(25)),
         (PX0 + X(58), PY0 + X(19)), (PX0, PY0 + X(25))], LAND)
# Arabia (south shore) with Musandam tip
cv.poly([(PX0, PY0 + PANEL_H), (PX0, PY0 + X(65)), (PX0 + X(120), PY0 + X(58)),
         (PX0 + X(198), PY0 + X(54)), (PX0 + X(252), PY0 + X(47)),
         (PX0 + X(272), PY0 + X(60)), (PX0 + X(306), PY0 + X(71)),
         (PX0 + X(384), PY0 + X(68)), (PX0 + PW, PY0 + X(78)),
         (PX0 + PW, PY0 + PANEL_H)], LAND)
for i in range(7):  # coastal shading ticks
    cv.line(PX0 + X(30 + i * 60), PY0 + X(24), PX0 + X(44 + i * 60), PY0 + X(29),
            (198, 182, 146), 2)
# dashed tanker route through the strait
rt = LCG(5)
for i in range(16):
    t = i / 16.0
    rx = PX0 + X(28) + int(t * X(420))
    ry = PY0 + X(47) + int((t - 0.5) * X(8))
    cv.disc(rx, ry, 2, (30, 60, 110))
# sea mine on the route
MNX, MNY = PX0 + X(268), PY0 + X(45)
cv.disc(MNX, MNY, X(4), (24, 24, 28))
for dx, dy in ((0, -7), (0, 7), (-7, 0), (7, 0), (-5, -5), (5, 5), (-5, 5), (5, -5)):
    cv.line(MNX, MNY, MNX + dx, MNY + dy, (24, 24, 28), 2)
# tanker with flame
TKX, TKY = PX0 + X(300), PY0 + X(50)
cv.poly([(TKX, TKY), (TKX + X(34), TKY), (TKX + X(28), TKY + X(8)),
         (TKX + X(5), TKY + X(8))], (38, 40, 48))
cv.rect(TKX + X(20), TKY - X(6), X(8), X(6), (38, 40, 48))
cv.poly([(TKX + X(22), TKY - X(6)), (TKX + X(24), TKY - X(16)),
         (TKX + X(26), TKY - X(6))], (240, 110, 30))
cv.soft_disc(TKX + X(24), TKY - X(8), X(10), (255, 140, 40), 0.35)
draw_text(cv, PX0 + X(10), PY0 + X(6), "IRAN", 3, (120, 104, 70), bold=True)
draw_text(cv, PX0 + X(10), PY0 + PANEL_H - X(14), "ARABIA", 3, (120, 104, 70), bold=True)
draw_text(cv, PX0 + PW - X(8), PY0 + X(6), "GULF OF OMAN", 3, (30, 60, 110), bold=True, align='r')
draw_text(cv, PX0 + X(10), PY0 + X(31), "PERSIAN GULF", 2, (30, 60, 110))
draw_text(cv, PX0 + X(150), PY0 + X(36), "STRAIT OF HORMUZ", 2, (20, 44, 84), bold=True)
cv.rect(PX0, PY0, PW, X(1), RULE)
cv.rect(PX0, PY0 + PANEL_H - X(1), PW, X(1), RULE)
# --- markets panel
KX0 = X(508)
KW = W - X(14) - KX0
cv.rect(KX0, y, KW, PANEL_H, (18, 22, 34))
draw_text(cv, KX0 + X(12), y + X(8), "MARKETS - BITCOIN PLUNGES 14% IN A DAY", 3,
          (240, 238, 230), bold=True)
draw_text(cv, KX0 + KW - X(12), y + X(2), "-14%", 7, (235, 70, 55), bold=True, align='r')
pts = [(0, 30), (36, 26), (70, 34), (104, 30), (138, 44), (172, 40), (206, 58),
       (240, 52), (274, 72), (308, 66), (342, 84), (376, 92), (410, 88), (440, 100)]
for i in range(3):
    cv.line(KX0 + X(12), y + X(24 + i * 11), KX0 + X(452), y + X(24 + i * 11),
            (52, 62, 82), 1)
for i in range(len(pts) - 1):
    cv.line(KX0 + X(12 + pts[i][0]), y + X(pts[i][1] // 4 + 16),
            KX0 + X(12 + pts[i + 1][0]), y + X(pts[i + 1][1] // 4 + 16),
            (235, 70, 55), 3)
mlines = wrap("The cryptocurrency fell to a two-year low and the whole crypto market "
              "slipped below $2 trillion as AI shares fell. CONFIRMED - Reuters",
              BODYU, KW - X(24))
my = y + X(58)
for ln in mlines:
    draw_text(cv, KX0 + X(12), my, ln, BODYU, (214, 218, 226))
    my += BLH
y += PANEL_H + X(4)
# hormuz caption under map
draw_text(cv, X(14), y - X(1),
          "TANKER AFIRE IN HORMUZ - Iran's Guard says a tanker hit a sea mine on an "
          "'unauthorised' route out of the strait and caught fire.  CLAIM", BODYU, RED)
y += X(12)
cv.rect(X(14), y, W - X(28), X(1), RULE)
y += X(8)

# ================================================================ regional briefs (run-in)
# (section, headline, body, label, source)
BRIEFS = [
 ("EUROPE", "GERMANY SUMMONS MOSCOW ENVOY",
  "Berlin protests as its Kyiv embassy is damaged.", "CONFIRMED", ""),
 ("EUROPE", "DENMARK-FRANCE NUCLEAR PACT",
  "Frederiksen and Macron sign a declaration on deterrence.", "CONFIRMED", ""),
 ("EUROPE", "'MACRON-BURNHAM CALL' DISMISSED AS FAKE",
  "London, Paris and Berlin call the recording a fabrication.", "CLAIM", ""),
 ("EUROPE", "UK TO BAN RANSOM PAYMENTS",
  "Hospitals, schools and councils to be barred from paying hackers.", "CONFIRMED", ""),
 ("EUROPE", "VATICAN PANEL FAULTS CHURCH ON ABUSE",
  "Its second report faults efforts to help survivors of clergy abuse.", "CONFIRMED", "Reuters"),
 ("EUROPE", "FRANCE POVERTY AT A 20-YEAR HIGH",
  "5.6 million people affected in metropolitan France.", "REPORTED", ""),
 ("MIDDLE EAST", "GAZA TENTS FLOODED BY STORMS",
  "Winter storms flood 20,000+ shelters; hospitals hold days of fuel.", "CONFIRMED", ""),
 ("MIDDLE EAST", "500 TROOPS FOR GAZA FORCE",
  "US chief: first troops could deploy within 60 days.", "REPORTED", ""),
 ("MIDDLE EAST", "ISRAEL COALITION SHIFTS",
  "Six lawmakers break from Bennett's camp toward Eisenkot.", "CONFIRMED", ""),
 ("MIDDLE EAST", "BEIRUT ROADS BLOCKED",
  "Third day of rallies as a Hezbollah case is sent to court.", "CONFIRMED", ""),
 ("MIDDLE EAST", "US SANCTIONS PAKISTANI BANK NETWORK",
  "Treasury cuts UBL's UAE branches over Iran evasion.", "CONFIRMED", ""),
 ("ASIA-PACIFIC", "INDIA EXPANDS PARLIAMENT",
  "Rajya Sabha passes bills to enlarge parliament, redraw map by 17%.", "REPORTED", ""),
 ("ASIA-PACIFIC", "KIM ENDS CHINA STATE VISIT",
  "Kim tours Tianjin's industry after talks with Xi Jinping.", "CONFIRMED", ""),
 ("ASIA-PACIFIC", "NEPAL DECLARES 3,915 DEAD",
  "August's flood missing declared dead, incl. 623 foreigners.", "CONFIRMED", ""),
 ("ASIA-PACIFIC", "SEOUL COURT UPHOLDS SENTENCE",
  "Five-year prison term stands for South Korea's former first lady.", "REPORTED", ""),
 ("ASIA-PACIFIC", "CHINA SHOWS STEALTH JET",
  "AUC unveils a light fighter, crewed and uncrewed versions.", "REPORTED", ""),
 ("ASIA-PACIFIC", "37 DEAD IN PAPUA UNREST",
  "Violence spreads across Indonesia's West Papua.", "REPORTED", ""),
 ("ASIA-PACIFIC", "MYANMAR JUNTA BOMBS HOSPITALS, SCHOOLS",
  "Reuters counts at least 144 airstrikes on hospitals and schools.", "REPORTED", "Reuters"),
 ("ASIA-PACIFIC", "MALAYSIA COURT ACQUITS MUHYIDDIN",
  "Ex-PM cleared of sedition after a royal pardon.", "CONFIRMED", "Bernama"),
 ("AFRICA", "UN GUESTHOUSE HIT IN DARFUR",
  "Drone strike on aid workers' lodging in Nyala condemned by UN.", "CONFIRMED", ""),
 ("AFRICA", "UAE QUITS SUDAN MEDIATION",
  "Abu Dhabi leaves the peace group; Khartoum welcomes the move.", "CONFIRMED", ""),
 ("AFRICA", "UN SEEKS $2.88BN FOR HORN",
  "Guterres warns of famine in Sudan, South Sudan and Somalia.", "CONFIRMED", ""),
 ("CLIMATE, SCIENCE & TECH", "HOTTEST NOVEMBER ON RECORD",
  "Copernicus: the month was 2.05°C above pre-industrial levels.", "CONFIRMED", ""),
 ("CLIMATE, SCIENCE & TECH", "STRONGEST EL NINO SINCE 1950",
  "WMO: the record event nears its peak, will run into 2027.", "FORECAST", ""),
 ("CLIMATE, SCIENCE & TECH", "MORE FOOD, MORE HUNGER",
  "FAO: farm output up 62% since 2000, yet 545 million went hungry.", "CONFIRMED", ""),
 ("CLIMATE, SCIENCE & TECH", "ENCRYPTION ALARM SOUNDED",
  "Big Tech and the NSA urge post-quantum encryption over AI threats.", "CONFIRMED", ""),
 ("THE AMERICAS", "SUPREME COURT SCEPTICAL",
  "Justices signal doubt over state bans on semiautomatic rifles.", "CONFIRMED", ""),
 ("THE AMERICAS", "DOORDASH DEAL 'ILLEGAL'",
  "Four Senate Democrats urge the DOJ to probe the $17bn takeover.", "CONFIRMED", ""),
 ("THE AMERICAS", "CANADA MISSES CLIMATE GOAL",
  "PM Carney concedes the 2030 target will be missed.", "CONFIRMED", ""),
 ("THE AMERICAS", "GONZALEZ HEADS HOME",
  "Venezuela's opposition leader to return from exile in Spain.", "REPORTED", ""),
 ("THE AMERICAS", "HAITI OPENS NEW HOSPITAL",
  "Public hospital opens after gang violence shut the main facility.", "REPORTED", ""),
]

def brief_lines(b):
    sec, head, body, label, src = b
    txt = head + ' - ' + body + '  ' + label + (' - ' + src if src else '')
    return wrap(txt, BODYU, COLW), head

def sec_head_h():
    return X(15)

# balanced column fill: pre-measure, then fill to a per-column target
def _brief_need(b, with_sec):
    lines, _ = brief_lines(b)
    n = len(lines) * BLH + X(4)
    if with_sec:
        n += sec_head_h() + X(3)
    return n

_total = 0
_prev = None
for _b in BRIEFS:
    _total += _brief_need(_b, _b[0] != _prev)
    _prev = _b[0]
TARGET = y + _total // 3 + X(10)
col_y = [y, y, y]
col = 0
cur_sec = None
COL_BOTTOM = X(950)
for b in BRIEFS:
    lines, head = brief_lines(b)
    need = len(lines) * BLH + X(4)
    sec_h = 0
    if b[0] != cur_sec:
        sec_h = sec_head_h() + X(3)
    if col < 2 and col_y[col] + sec_h + need > min(TARGET, COL_BOTTOM) and col_y[col] > y:
        col += 1
        cur_sec = None
        sec_h = sec_head_h() + X(3)
    if b[0] != cur_sec:
        cur_sec = b[0]
        cv.rect(COLX[col], col_y[col], COLW, X(13), INK)
        draw_text(cv, COLX[col] + X(5), col_y[col] + X(3), cur_sec, BODYU, PAPER, bold=True)
        col_y[col] += sec_head_h() + X(3)
    # draw run-in: first line starts with bold headline segment
    yy = col_y[col]
    first = True
    for ln in lines:
        if first:
            # bold the headline portion if it fits on this line
            hw = text_w(head, BODYU)
            if text_w(ln, BODYU) >= hw:
                draw_text(cv, COLX[col], yy + 1, head, BODYU, INK, bold=True)
                rest = ln[len(head):]
                draw_text(cv, COLX[col] + hw, yy + 1, rest, BODYU, INK)
            else:
                draw_text(cv, COLX[col], yy + 1, ln, BODYU, INK, bold=True)
            first = False
        else:
            draw_text(cv, COLX[col], yy + 1, ln, BODYU, INK)
        yy += BLH
    col_y[col] = yy + X(4)
print('columns end at SS y:', col_y, 'bottom limit:', COL_BOTTOM)

# ================================================================ footer
fy = X(956)
cv.rect(0, fy, W, X(2), INK)
draw_text(cv, X(14), fy + X(6),
          "IN NUMBERS: 24+ killed in Ukraine · 3,915 declared dead in Nepal · -14% bitcoin in one day · $2tn crypto market",
          BODYU, INK, bold=True)
draw_text(cv, X(14), fy + X(20),
          "LABELS: CONFIRMED: officials or several wires agree. CLAIM: one side's assertion, unproven. REPORTED: single-source reports. FORECAST: a projection, not an event.",
          BODYU, GREY)
draw_text(cv, X(14), fy + X(33),
          "DATE CHECK - Not 3 December news, so left out: Warren Buffett's death (announced 1 Dec), Japan's 1 Dec science and football results, the NBA's Europe plan (2 Dec).",
          BODYU, GREY)
draw_text(cv, X(14), fy + X(46),
          "November's record heat is November data first reported today. · The Daily World is drawn entirely in code.",
          BODYU, GREY)
cv.rect(0, X(1016), W, X(3), INK)

# ================================================================ grain + downscale + PNG
g = LCG(4242)
px = cv.px
for i in range(0, len(px), 3):
    n = g.next(5) - 2
    for k in range(3):
        v = px[i + k] + n
        px[i + k] = 0 if v < 0 else (255 if v > 255 else v)

out = bytearray(FW * FH * 3)
for yy in range(FH):
    for xx in range(FW):
        i0 = ((yy * 2) * W + xx * 2) * 3
        i1 = i0 + 3
        i2 = i0 + W * 3
        i3 = i2 + 3
        o = (yy * FW + xx) * 3
        for k in range(3):
            out[o + k] = (px[i0 + k] + px[i1 + k] + px[i2 + k] + px[i3 + k]) // 4

def paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c

raw = bytearray()
prev = bytearray(FW * 3)
for yy in range(FH):
    row = out[yy * FW * 3:(yy + 1) * FW * 3]
    best, bestcost = None, None
    for f in (0, 1, 2, 4):
        enc = bytearray(len(row))
        cost = 0
        for i, v in enumerate(row):
            a = row[i - 3] if i >= 3 else 0
            b = prev[i]
            c = prev[i - 3] if i >= 3 else 0
            if f == 0:
                e = v
            elif f == 1:
                e = (v - a) & 0xFF
            elif f == 2:
                e = (v - b) & 0xFF
            else:
                e = (v - paeth(a, b, c)) & 0xFF
            enc[i] = e
            cost += e if e < 128 else 256 - e
        if bestcost is None or cost < bestcost:
            best, bestcost = bytes([f]) + bytes(enc), cost
    raw += best
    prev = bytearray(row)

def chunk(tag, data):
    return (struct.pack('>I', len(data)) + tag + data +
            struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF))

png = (b'\x89PNG\r\n\x1a\n' +
       chunk(b'IHDR', struct.pack('>IIBBBBB', FW, FH, 8, 2, 0, 0, 0)) +
       chunk(b'IDAT', zlib.compress(bytes(raw), 9)) +
       chunk(b'IEND', b''))

outdir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
os.makedirs(outdir, exist_ok=True)
path = os.path.join(outdir, 'entry.png')
with open(path, 'wb') as fh:
    fh.write(png)
print('wrote', path, len(png), 'bytes')
