#!/usr/bin/env python3
"""THE DAILY WORLD - one page that sums up the world news of Thursday 3 December 2026.
Drawn entirely with the Python standard library: a hand-built 7x9 bitmap type,
a small scanline renderer, 2x supersampling and a filtered PNG encoder."""
import os, zlib, struct
from math import sqrt

SS = 2                      # supersampling factor
W, H = 1000, 1024           # final image size (kit cap: 1024 x 1024)

# ---------------------------------------------------------------- type -----
# 7 wide x 9 tall glyphs. Rows 0-6 carry cap height, 2-6 x-height, 7-8 descenders.
F = {
'A':("...#...","..#.#..","..#.#..",".#...#.","#######","#.....#","#.....#",".......","......."),
'B':("######.","#.....#","#.....#","######.","#.....#","#.....#","######.",".......","......."),
'C':(".#####.","#.....#","#......","#......","#......","#.....#",".#####.",".......","......."),
'D':("######.","#.....#","#.....#","#.....#","#.....#","#.....#","######.",".......","......."),
'E':("#######","#......","#......","######.","#......","#......","#######",".......","......."),
'F':("#######","#......","#......","######.","#......","#......","#......",".......","......."),
'G':(".#####.","#.....#","#......","#.#####","#.....#","#.....#",".#####.",".......","......."),
'H':("#.....#","#.....#","#.....#","#######","#.....#","#.....#","#.....#",".......","......."),
'I':("#######","...#...","...#...","...#...","...#...","...#...","#######",".......","......."),
'J':("#######","....#..","....#..","....#..","....#..","#...#..",".###...",".......","......."),
'K':("#.....#","#....#.","#...#..","####...","#...#..","#....#.","#.....#",".......","......."),
'L':("#......","#......","#......","#......","#......","#......","#######",".......","......."),
'M':("#.....#","##...##","#.#.#.#","#.#.#.#","#.....#","#.....#","#.....#",".......","......."),
'N':("#.....#","##....#","#.#...#","#..#..#","#...#.#","#....##","#.....#",".......","......."),
'O':(".#####.","#.....#","#.....#","#.....#","#.....#","#.....#",".#####.",".......","......."),
'P':("######.","#.....#","#.....#","######.","#......","#......","#......",".......","......."),
'Q':(".#####.","#.....#","#.....#","#.....#","#...#.#","#....#.",".####.#",".......","......."),
'R':("######.","#.....#","#.....#","######.","#...#..","#....#.","#.....#",".......","......."),
'S':(".######","#......","#......",".#####.","......#","......#","######.",".......","......."),
'T':("#######","...#...","...#...","...#...","...#...","...#...","...#...",".......","......."),
'U':("#.....#","#.....#","#.....#","#.....#","#.....#","#.....#",".#####.",".......","......."),
'V':("#.....#","#.....#","#.....#","#.....#","#.....#",".#...#.","..#.#..",".......","......."),
'W':("#.....#","#.....#","#.....#","#.#.#.#","#.#.#.#","##...##","#.....#",".......","......."),
'X':("#.....#",".#...#.","..#.#..","...#...","..#.#..",".#...#.","#.....#",".......","......."),
'Y':("#.....#","#.....#",".#...#.","..#.#..","...#...","...#...","...#...",".......","......."),
'Z':("#######","......#",".....#.","....#..","...#...","..#....","#######",".......","......."),
'a':(".......",".......",".#####.","......#",".######","#.....#",".######",".......","......."),
'b':("#......","#......","#......","######.","#.....#","#.....#","######.",".......","......."),
'c':(".......",".......",".#####.","#......","#......","#......",".#####.",".......","......."),
'd':("......#","......#","......#",".######","#.....#","#.....#",".######",".......","......."),
'e':(".......",".......",".#####.","#.....#","#######","#......",".#####.",".......","......."),
'f':("..####.","..#....","..#....",".######","..#....","..#....","..#....",".......","......."),
'g':(".......",".......",".######","#.....#","#.....#",".######","......#","#.....#",".#####."),
'h':("#......","#......","#......","######.","#.....#","#.....#","#.....#",".......","......."),
'i':("...#...",".......","..##...","...#...","...#...","...#...",".#####.",".......","......."),
'j':("....#..",".......","...##..","....#..","....#..","....#..","....#..","#...#..",".###..."),
'k':("#......","#......","#....#.","#...#..","####...","#...#..","#....#.",".......","......."),
'l':(".##....","..#....","..#....","..#....","..#....","..#....",".###...",".......","......."),
'm':(".......",".......","##.##..","#.#.#.#","#.#.#.#","#.....#","#.....#",".......","......."),
'n':(".......",".......","######.","#.....#","#.....#","#.....#","#.....#",".......","......."),
'o':(".......",".......",".#####.","#.....#","#.....#","#.....#",".#####.",".......","......."),
'p':(".......",".......","######.","#.....#","#.....#","######.","#......","#......","#......"),
'q':(".......",".......",".######","#.....#","#.....#",".######","......#","......#","....##."),
'r':(".......",".......","#.###..","##.....","#......","#......","#......",".......","......."),
's':(".......",".......",".######","#......",".#####.","......#","######.",".......","......."),
't':("..#....","..#....",".#####.","..#....","..#....","..#....","...##..",".......","......."),
'u':(".......",".......","#.....#","#.....#","#.....#","#....##",".####.#",".......","......."),
'v':(".......",".......","#.....#","#.....#","#.....#",".#...#.","..#.#..",".......","......."),
'w':(".......",".......","#.....#","#.....#","#.#.#.#","#.#.#.#",".#...#.",".......","......."),
'x':(".......",".......","#.....#",".#...#.","..#.#..",".#...#.","#.....#",".......","......."),
'y':(".......",".......","#.....#","#.....#","#.....#",".######","......#","#.....#",".#####."),
'z':(".......",".......","#######",".....#.","....#..","...#...","..#....","#######","......."),
'0':(".#####.","#....##","#...#.#","#..#..#","#.#...#","##....#",".#####.",".......","......."),
'1':("...#...","..##...","...#...","...#...","...#...","...#...","#######",".......","......."),
'2':(".#####.","#.....#","......#","....##.","...#...","..#....","#######",".......","......."),
'3':("#######",".....#.","....#..","..####.","......#","#.....#",".#####.",".......","......."),
'4':("....#..","...##..","..#.#..","#....#.","#######",".....#.",".....#.",".......","......."),
'5':("#######","#......","######.","......#","......#","#.....#",".#####.",".......","......."),
'6':(".#####.","#......","#......","######.","#.....#","#.....#",".#####.",".......","......."),
'7':("#######","......#",".....#.","....#..","....#..","...#...","...#...",".......","......."),
'8':(".#####.","#.....#","#.....#",".#####.","#.....#","#.....#",".#####.",".......","......."),
'9':(".#####.","#.....#","#.....#",".######","......#","......#",".#####.",".......","......."),
'.':(".......",".......",".......",".......",".......",".......",".##....",".......","......."),
',':(".......",".......",".......",".......",".......",".......",".##....",".##....",".#....."),
':':(".......",".......",".##....",".##....",".......",".......",".##....",".##....","......."),
';':(".......",".......",".##....",".##....",".......",".......",".##....",".##....",".#....."),
"'":(".##....",".##....","..#....",".......",".......",".......",".......",".......","......."),
'"':(".##.##.",".##.##.","..#.#..",".......",".......",".......",".......",".......","......."),
'!':("...#...","...#...","...#...","...#...","...#...",".......","...#...",".......","......."),
'?':(".#####.","#.....#","......#",".....#.","....#..",".......","....#..",".......","......."),
'-':(".......",".......",".......",".#####.",".#####.",".......",".......",".......","......."),
'(':("....#..","...#...","..#....","..#....","..#....","..#....","...#...","....#..","......."),
')':("..#....","...#...","....#..","....#..","....#..","....#..","...#...","..#....","......."),
'/':("......#","......#",".....#.","....#..","...#...","..#....",".#.....","#......","#......"),
'%':("##....#","##...#.","......#",".....#.","....#..","...#...","..#....",".#...##","#....##"),
'&':(".####..","#....#.","#....#.","..#.#..","...#...",".#..##.","#....#.",".#...#.","..###.#"),
'$':("..#....",".#####.","#.#.#.#","#.#....",".#####.","....#.#",".#####.","..#....","......."),
'+':(".......",".......","...#...","...#...",".#####.","...#...","...#...",".......","......."),
'=':(".......",".......",".......",".#####.",".......",".#####.",".......",".......","......."),
'*':(".......",".#.#.#.","..###..","#######","..###..",".#.#.#.",".......",".......","......."),
'#':(".#...#.",".#...#.","#######",".#...#.",".#...#.","#######",".#...#.",".#...#.","......."),
'\u2022':(".......",".......",".......","..###..","..###..","..###..",".......",".......","......."),
'\u00b7':(".......",".......",".......",".......","..##...","..##...",".......",".......","......."),
'\u00b0':(".##....","#..#...",".##....",".......",".......",".......",".......",".......","......."),
}
BLANK = (".......",) * 9
MAPC = {'\u2019': "'", '\u2018': "'", '\u201c': '"', '\u201d': '"',
        '\u2013': '-', '\u2014': '-', '\u2212': '-', '\u00e1': 'a',
        '\u00e9': 'e', '\u00ed': 'i', '\u00f3': 'o', '\u00fa': 'u',
        '\u2026': '.', '\u00a5': 'Y', '\u2192': '-', '\u00a3': '$'}

def clean(s):
    return ''.join(MAPC.get(ch, ch) for ch in s)

# ------------------------------------------------------------- canvas ------
class CV:
    def __init__(self, w, h):
        self.w, self.h = w * SS, h * SS
        self.b = bytearray(self.w * self.h * 3)

    def fill(self, x, y, w, h, c):
        x0, y0 = max(0, int(x * SS)), max(0, int(y * SS))
        x1, y1 = min(self.w, int((x + w) * SS)), min(self.h, int((y + h) * SS))
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        n = len(row)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.b[i:i + n] = row

    def blend(self, x, y, w, h, c, a):
        x0, y0 = max(0, int(x * SS)), max(0, int(y * SS))
        x1, y1 = min(self.w, int((x + w) * SS)), min(self.h, int((y + h) * SS))
        if x1 <= x0 or y1 <= y0 or a <= 0:
            return
        ia = 1.0 - a
        r, g, bl = c
        b = self.b
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                b[i] = int(b[i] * ia + r * a)
                b[i + 1] = int(b[i + 1] * ia + g * a)
                b[i + 2] = int(b[i + 2] * ia + bl * a)
                i += 3

    def vgrad(self, x, y, w, h, c0, c1):
        y0, y1 = int(y * SS), int((y + h) * SS)
        steps = max(1, y1 - y0)
        for i, yy in enumerate(range(y0, y1)):
            t = i / steps
            c = (int(c0[0] + (c1[0] - c0[0]) * t),
                 int(c0[1] + (c1[1] - c0[1]) * t),
                 int(c0[2] + (c1[2] - c0[2]) * t))
            self.fill(x, yy / SS, w, 1.0 / SS + 0.01, c)

    def ell(self, cx, cy, rx, ry, c, a=1.0):
        y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS)
        for yy in range(max(0, y0), min(self.h, y1)):
            dy = (yy / SS - cy) / ry
            if abs(dy) >= 1:
                continue
            dx = rx * sqrt(1 - dy * dy)
            if a >= 1.0:
                self.fill(cx - dx, yy / SS, 2 * dx, 1.0 / SS + 0.01, c)
            else:
                self.blend(cx - dx, yy / SS, 2 * dx, 1.0 / SS + 0.01, c, a)

    def circ(self, cx, cy, r, c):
        self.ell(cx, cy, r, r, c)

    def poly(self, pts, c, a=1.0):
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys) * SS), int(max(ys) * SS)
        n = len(pts)
        for yy in range(max(0, y0), min(self.h, y1)):
            yf = yy / SS
            xs = []
            for i in range(n):
                xa, ya = pts[i]
                xb, yb = pts[(i + 1) % n]
                if (ya <= yf < yb) or (yb <= yf < ya):
                    xs.append(xa + (xb - xa) * (yf - ya) / (yb - ya))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                if a >= 1.0:
                    self.fill(xs[i], yf, xs[i + 1] - xs[i], 1.0 / SS + 0.01, c)
                else:
                    self.blend(xs[i], yf, xs[i + 1] - xs[i], 1.0 / SS + 0.01, c, a)

    def line(self, x0, y0, x1, y1, w, c, a=1.0):
        steps = int(max(abs(x1 - x0), abs(y1 - y0)) * SS) + 1
        for i in range(steps + 1):
            t = i / steps
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            if a >= 1.0:
                self.fill(x - w / 2, y - w / 2, w, w, c)
            else:
                self.blend(x - w / 2, y - w / 2, w, w, c, a)

    # ---- text ----
    def tw(self, s, size, bold=False, sp=1.2):
        s = clean(s)
        adv = 7 * size / 9.0 + sp
        return max(0.0, len(s) * adv - sp) if s else 0.0

    def text(self, x, y, s, size, c, bold=False, sp=1.2):
        s = clean(s)
        cell = size / 9.0
        adv = 7 * cell + sp
        cx = x
        for ch in s:
            g = F.get(ch, BLANK)
            for r in range(9):
                row = g[r]
                for col in range(7):
                    if row[col] == '#':
                        self.fill(cx + col * cell, y + r * cell, cell + 0.06, cell + 0.06, c)
                        if bold:
                            self.fill(cx + col * cell + cell * 0.45, y + r * cell,
                                      cell + 0.06, cell + 0.06, c)
            cx += adv
        return cx - sp - x

    def wrap(self, s, size, maxw, bold=False, sp=1.2):
        words = clean(s).split()
        lines, cur = [], ''
        for wd in words:
            t = (cur + ' ' + wd).strip()
            if self.tw(t, size, bold, sp) <= maxw or not cur:
                cur = t
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        return lines

    def para(self, x, y, s, size, c, maxw, bold=False, sp=1.2, leading=1.32):
        lines = self.wrap(s, size, maxw, bold, sp)
        for ln in lines:
            self.text(x, y, ln, size, c, bold, sp)
            y += size * leading
        return y

    def mixed(self, x, y, segs, size, maxw, leading=1.32):
        """segs: list of (text, color, bold). Word-wraps across segments."""
        words = []
        for txt, c, bold in segs:
            for wd in clean(txt).split():
                words.append((wd, c, bold))
        adv_sp = self.tw(' ', size, False)
        lines, cur, curw = [], [], 0.0
        for wd, c, bold in words:
            w = self.tw(wd, size, bold)
            add = w if not cur else w + adv_sp
            if cur and curw + add > maxw:
                lines.append(cur)
                cur, curw = [(wd, c, bold)], w
            else:
                cur.append((wd, c, bold))
                curw += add
        if cur:
            lines.append(cur)
        for line_words in lines:
            cx = x
            for wd, c, bold in line_words:
                self.text(cx, y, wd, size, c, bold)
                cx += self.tw(wd, size, bold) + adv_sp
            y += size * leading
        return y

# ------------------------------------------------------------ palette ------
PAPER = (247, 243, 233)
INK = (26, 26, 30)
GREY = (74, 72, 68)
FAINT = (150, 144, 132)
RED = (166, 30, 26)
DARK = (30, 32, 40)
LCOL = {'CONFIRMED': (22, 96, 54), 'CLAIM': (178, 34, 34),
        'REPORTED': (44, 74, 128), 'PENDING': (146, 102, 20),
        'FORECAST': (106, 60, 140)}

# ------------------------------------------------------------- scenes ------
def hero(cv, x, y, w, h):
    """Dawn in Kyiv's Obolon district: the Oasis mall after the strike."""
    base = y + h * 0.74
    cv.vgrad(x, y, w, base - y, (30, 42, 66), (240, 166, 98))
    cv.ell(x + w * 0.70, base - 6, w * 0.34, h * 0.34, (255, 176, 92), 0.28)
    cv.ell(x + w * 0.70, base - 4, w * 0.17, h * 0.18, (255, 208, 130), 0.32)
    sil = (24, 32, 46)
    # distant skyline blocks
    for bx, bw, bh in [(0.02, 0.05, 0.17), (0.09, 0.04, 0.11), (0.30, 0.05, 0.13),
                       (0.815, 0.05, 0.16), (0.885, 0.04, 0.11), (0.935, 0.05, 0.19)]:
        cv.fill(x + w * bx, base - h * bh, w * bw, h * bh, sil)
    # golden domes (St Sophia / St Michael's) on the horizon
    for dx, ds in [(0.155, 1.30), (0.232, 0.95)]:
        cv.fill(x + w * dx - 13 * ds, base - 34 * ds, 26 * ds, 34 * ds, sil)
        cv.ell(x + w * dx, base - 36 * ds, 12 * ds, 13 * ds, (216, 166, 68))
        cv.poly([(x + w * dx - 3 * ds, base - 47 * ds), (x + w * dx + 3 * ds, base - 47 * ds),
                 (x + w * dx, base - 60 * ds)], (216, 166, 68))
        cv.fill(x + w * dx - 0.7, base - 66 * ds, 1.4, 7 * ds, (216, 166, 68))
    seed = 12345
    def rnd():
        nonlocal seed
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        return seed / 0x7FFFFFFF
    # the mall: long modern block, centre-right
    mx, my, mw, mh = x + w * 0.345, base - h * 0.40, w * 0.435, h * 0.40
    # smoke plume rising from the roof, drifting right
    for sx, sy, sr, a in [(0.545, 0.335, 0.045, 0.55), (0.565, 0.27, 0.06, 0.52),
                          (0.60, 0.205, 0.075, 0.48), (0.65, 0.145, 0.09, 0.42),
                          (0.715, 0.095, 0.105, 0.36), (0.79, 0.06, 0.115, 0.30)]:
        cv.ell(x + w * sx, y + h * sy, w * sr, w * sr * 0.72, (84, 86, 94), a)
        cv.ell(x + w * sx - w * sr * 0.3, y + h * sy - w * sr * 0.25, w * sr * 0.55,
               w * sr * 0.4, (126, 128, 136), a * 0.65)
    cv.fill(mx, my, mw, mh, (112, 122, 138))
    cv.fill(mx, my, mw, 5, (152, 162, 176))
    cv.fill(mx - 4, my - 5, mw + 8, 5, (52, 58, 70))
    cv.text(mx + 10, my + 7, "OASIS", 11, (226, 230, 236), bold=True, sp=2.2)
    # window grid
    for r in range(4):
        for cix in range(16):
            wx, wy = mx + 8 + cix * (mw - 16) / 16, my + 24 + r * (mh - 46) / 4
            ww, wh = (mw - 16) / 16 - 4, (mh - 46) / 4 - 5
            if 6 <= cix <= 9 and r >= 1:
                continue  # the shattered section
            cv.fill(wx, wy, ww, wh, (240, 200, 118) if rnd() < 0.38 else (40, 46, 58))
    # ground-floor storefronts with awnings
    for cix in range(8):
        wx = mx + 8 + cix * (mw - 16) / 8
        if 3 <= cix <= 4:
            continue
        cv.fill(wx, my + mh - 16, (mw - 16) / 8 - 5, 12, (30, 34, 42))
        cv.poly([(wx - 1, my + mh - 17), (wx + (mw - 16) / 8 - 4, my + mh - 17),
                 (wx + (mw - 16) / 8 - 8, my + mh - 11), (wx + 3, my + mh - 11)],
                (150, 52, 44) if cix % 2 else (52, 84, 110))
    # shattered glass front + the fire inside it
    cv.poly([(mx + mw * 0.36, my + mh * 0.30), (mx + mw * 0.58, my + mh * 0.30),
             (mx + mw * 0.55, my + mh), (mx + mw * 0.40, my + mh)], (20, 20, 24))
    cv.ell(mx + mw * 0.47, my + mh * 0.80, mw * 0.16, mh * 0.30, (255, 110, 22), 0.45)
    for fx, fr, fa in [(0.43, 0.085, 0.9), (0.49, 0.115, 0.95), (0.54, 0.08, 0.85)]:
        cv.ell(mx + mw * fx, my + mh * 0.84, mw * fr, mh * 0.30, (255, 122, 26), fa)
        cv.ell(mx + mw * fx, my + mh * 0.88, mw * fr * 0.55, mh * 0.18, (255, 200, 88), fa)
    for i in range(9):  # crack lines
        x0 = mx + mw * (0.38 + 0.02 * i)
        cv.line(x0, my + mh * 0.32, x0 + (i - 4) * 6, my + mh * 0.97, 0.8, (200, 208, 218), 0.8)
    # collapsed right corner
    cv.poly([(mx + mw * 0.86, my + 2), (mx + mw, my + mh * 0.30), (mx + mw, my + mh),
             (mx + mw * 0.90, my + mh)], (28, 30, 36))
    # ground / street
    cv.fill(x, base, w, h - (base - y), (44, 46, 52))
    cv.fill(x, base, w, 2, (126, 124, 114))
    for rx, rs in [(0.06, 26), (0.24, 18), (0.90, 20)]:
        cv.poly([(x + w * rx - rs, base + h * 0.235), (x + w * rx + rs, base + h * 0.235),
                 (x + w * rx + rs * 0.3, base + h * 0.125)], (28, 28, 32))
    # rescue truck silhouette with lights
    tx, ty = x + w * 0.615, base + h * 0.135
    cv.fill(tx, ty, 74, 20, (14, 16, 20))
    cv.fill(tx + 56, ty - 9, 20, 11, (14, 16, 20))
    cv.circ(tx + 14, ty + 21, 5, (6, 6, 8))
    cv.circ(tx + 60, ty + 21, 5, (6, 6, 8))
    cv.circ(tx + 12, ty - 3, 2.6, (255, 64, 48))
    cv.circ(tx + 22, ty - 3, 2.6, (96, 150, 255))
    cv.poly([(tx + 76, ty + 2), (tx + 128, ty + 10), (tx + 76, ty + 13)], (255, 226, 150), 0.30)
    # bare winter trees
    for txx, tht in [(0.045, 0.30), (0.955, 0.26)]:
        bx = x + w * txx
        cv.line(bx, base + 4, bx, base - h * tht, 2.2, (18, 20, 24))
        for a1, a2 in [(0.5, 0.20), (-0.5, 0.22), (0.3, 0.13), (-0.3, 0.12)]:
            cv.line(bx, base - h * tht * 0.6, bx + w * a1 * 0.06, base - h * (tht + a2 * 0.3), 1.2, (18, 20, 24))
    # drifting ash
    for i in range(130):
        ax, ay = rnd(), rnd()
        cv.fill(x + ax * w, y + ay * h * 0.6, 1.3, 1.3, (228, 228, 232))
    # caption bar
    cv.blend(x, y + h - 21, w, 21, (8, 8, 10), 0.62)
    cv.text(x + 8, y + h - 16.5, "KYIV - Dawn over Obolon: smoke rises from the Oasis mall after Thursday's strike.",
            9.5, (238, 238, 240))

def hormuz_map(cv, x, y, w, h):
    """Schematic Strait of Hormuz panel."""
    cv.fill(x, y, w, h, (168, 196, 214))
    land = (216, 196, 156)
    # Iran (top)
    cv.poly([(x, y), (x + w, y), (x + w, y + h * 0.30), (x + w * 0.72, y + h * 0.40),
             (x + w * 0.60, y + h * 0.33), (x + w * 0.42, y + h * 0.44),
             (x + w * 0.30, y + h * 0.30), (x + w * 0.16, y + h * 0.36), (x, y + h * 0.42)], land)
    # Arabia (bottom left) and Oman (bottom right)
    cv.poly([(x, y + h * 0.66), (x + w * 0.34, y + h * 0.60), (x + w * 0.46, y + h * 0.72),
             (x + w * 0.44, y + h), (x, y + h)], land)
    cv.poly([(x + w * 0.60, y + h), (x + w * 0.64, y + h * 0.66), (x + w * 0.78, y + h * 0.60),
             (x + w, y + h * 0.78), (x + w, y + h)], land)
    # shipping route (dashed, red)
    route = [(0.06, 0.50), (0.28, 0.47), (0.47, 0.52), (0.60, 0.50), (0.80, 0.44), (0.95, 0.40)]
    for i in range(len(route) - 1):
        x0, y0 = x + w * route[i][0], y + h * route[i][1]
        x1, y1 = x + w * route[i + 1][0], y + h * route[i + 1][1]
        steps = 26
        for s in range(0, steps, 2):
            t0, t1 = s / steps, (s + 1) / steps
            cv.line(x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0,
                    x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1, 1.6, RED)
    # tanker at the narrows, aflame
    tx, ty = x + w * 0.52, y + h * 0.52
    cv.poly([(tx - 13, ty), (tx + 13, ty), (tx + 9, ty + 5), (tx - 9, ty + 5)], (40, 42, 48))
    cv.fill(tx - 3, ty - 4, 8, 4, (40, 42, 48))
    cv.poly([(tx, ty - 13), (tx + 4.5, ty - 4), (tx, ty - 6), (tx - 4.5, ty - 4)], (255, 122, 26))
    cv.poly([(tx, ty - 9), (tx + 2.6, ty - 4), (tx, ty - 5.5), (tx - 2.6, ty - 4)], (255, 198, 90))
    cv.text(x + 8, y + 6, "IRAN", 10, (90, 74, 40), bold=True)
    cv.text(x + 8, y + h - 14, "ARABIA", 9, (90, 74, 40), bold=True)
    cv.text(x + w - 52, y + h - 14, "OMAN", 9, (90, 74, 40), bold=True)
    cv.text(x + w - 96, y + 8, "GULF OF OMAN", 8, (52, 84, 108), bold=True)
    cv.text(x + 8, y + h * 0.47, "PERSIAN GULF", 8, (52, 84, 108), bold=True)
    cv.text(x + w * 0.36, y + h * 0.60, "STRAIT OF HORMUZ", 8.5, RED, bold=True)

# ------------------------------------------------------------ content ------
LEAD_DECK = ("Missiles and drones hit the capital before dawn, setting the Oasis "
             "shopping centre ablaze in Obolon. Germany's embassy was damaged, "
             "Berlin summoned Moscow's envoy, and Zelenskyy pleaded for air defences.")
STRIP = ("24 KILLED ACROSS UKRAINE  \u2022  4 DEAD AT THE MALL  \u2022  "
         "53 INJURED IN KYIV  \u2022  EMBASSY DAMAGED")

# (dateline, headline, body, label, source)
TOP = [
 ("RIYADH", "Syria's navy chief killed in Saudi Arabia",
  "The navy commander and three other officers died in Saudi Arabia; debris from an intercepted Houthi missile wounded four in Riyadh.",
  "CONFIRMED", "AP"),
 ("WASHINGTON", "Nvidia chief admits chips are being smuggled",
  "Jensen Huang told senators he believes Nvidia's AI chips reach China illicitly. Lawmakers said his top lawyer contradicted him.",
  "CONFIRMED", "Reuters"),
 ("MARKETS", "Bitcoin plunges 14% in a single day",
  "The cryptocurrency fell to a two-year low, and the whole crypto market slipped below $2 trillion as AI shares slid.",
  "CONFIRMED", "Reuters"),
 ("WASHINGTON", "Senate votes unanimously to release Epstein files",
  "The Epstein Files Transparency Act II passed without one objection, a day after the House backed it 419-4. It goes to Trump.",
  "CONFIRMED", "Reuters"),
]

# (headline, tail, label)
EUROPE = [
 ("GERMANY SUMMONS MOSCOW ENVOY", "Berlin protests as its Kyiv embassy is damaged.", "CONFIRMED"),
 ("DENMARK-FRANCE NUCLEAR PACT", "Frederiksen and Macron sign a declaration on deterrence.", "CONFIRMED"),
 ("'MACRON-BURNHAM CALL' DISMISSED AS FAKE", "Moscow summons envoys; London, Paris call it fake.", "CLAIM"),
 ("UK TO BAN RANSOM PAYMENTS", "Hospitals, schools and councils would be barred from paying hackers.", "CONFIRMED"),
]
MIDEAST = [
 ("GAZA TENTS FLOODED BY STORMS", "Winter storms flood 20,000+ shelters; hospitals hold days of fuel.", "CONFIRMED"),
 ("500 TROOPS FOR GAZA FORCE", "US-led chief: first troops could deploy within 60 days.", "REPORTED"),
 ("ISRAEL COALITION SHIFTS", "Six lawmakers break from Bennett's camp toward Eisenkot.", "CONFIRMED"),
 ("BEIRUT ROADS BLOCKED", "Protesters rally for a third day as a Hezbollah case is sent to court.", "CONFIRMED"),
 ("US SANCTIONS PAKISTANI BANK", "Treasury cuts UBL's UAE branches from dollar access over Iran evasion.", "CONFIRMED"),
]
ASIA = [
 ("INDIA EXPANDS PARLIAMENT", "Rajya Sabha passes bills to enlarge parliament and redraw the map, 177-65.", "CONFIRMED"),
 ("KIM ENDS CHINA STATE VISIT", "North Korea's leader tours Tianjin's industry after talks with Xi Jinping.", "CONFIRMED"),
 ("NEPAL DECLARES 3,915 DEAD", "August's flood-missing declared dead, incl. 623 foreigners.", "CONFIRMED"),
 ("SEOUL COURT UPHOLDS SENTENCE", "A five-year prison term stands for South Korea's former first lady.", "REPORTED"),
 ("CHINA SHOWS NEW STEALTH JET", "AVIC unveils a light fighter in crewed and uncrewed versions.", "REPORTED"),
 ("37 DEAD IN PAPUA UNREST", "Deaths reported as violence spreads across Indonesia's West Papua.", "REPORTED"),
]
AFRICA = [
 ("UN GUESTHOUSE HIT IN DARFUR", "A drone strike on aid workers' lodging in Nyala is condemned by the UN.", "CONFIRMED"),
 ("UAE QUITS SUDAN MEDIATION", "Abu Dhabi leaves the peace group; Khartoum's government welcomes the move.", "CONFIRMED"),
 ("UN SEEKS $2.8BN FOR HORN", "Guterres warns of famine across Sudan, South Sudan and Somalia.", "CONFIRMED"),
]
CLIMATE = [
 ("HOTTEST NOVEMBER ON RECORD", "Early Copernicus data put the month 2.05\u00b0C above pre-industrial levels.", "CONFIRMED"),
 ("STRONGEST EL NINO SINCE 1950", "The WMO says the record event nears its peak and will run into 2027.", "FORECAST"),
 ("MORE FOOD, MORE HUNGER", "FAO: farm output is up 62% since 2000, yet 645 million people went hungry.", "CONFIRMED"),
 ("ENCRYPTION ALARM SOUNDED", "Big Tech and the NSA urge post-quantum encryption over AI threats.", "CONFIRMED"),
]
AMERICAS = [
 ("SUPREME COURT SCEPTICAL", "Justices signal doubt over state bans on powerful semiautomatic rifles.", "CONFIRMED"),
 ("DOORDASH DEAL 'ILLEGAL'", "Four Senate Democrats urge the DOJ to probe the $17bn takeover.", "CONFIRMED"),
 ("CANADA MISSES CLIMATE GOAL", "PM Carney concedes the 2030 target will be missed.", "CONFIRMED"),
 ("GONZALEZ HEADS HOME", "Venezuela's opposition leader prepares to return from exile in Spain.", "REPORTED"),
]
NUMBERS = [
 ("24+", "killed in Ukraine"),
 ("3,915", "declared dead in Nepal"),
 ("-14%", "bitcoin in one day"),
 ("$2tn", "crypto market"),
 ("20,000", "tents flooded in Gaza"),
 ("500", "troops for the Gaza force"),
 ("$2.8bn", "UN famine appeal"),
 ("161", "yen to the dollar, a low"),
]
LEGEND = ("LABELS - CONFIRMED: officials or several wires agree. CLAIM: one side's "
          "assertion, unproven. REPORTED: single-source reports. PENDING: outcome "
          "awaited. FORECAST: a projection, not an event.")
DATECHECK = ("DATE CHECK - Not 3 December news, so left out: Warren Buffett's death "
             "(announced 1 Dec), Japan's 1 Dec science and football results, the NBA's "
             "Europe plan (2 Dec). November's heat record is November data first "
             "reported today.")
COLOPHON = ("THE DAILY WORLD - set and drawn by program in a single pass. Sources: "
            "Reuters, AP, AFP, BBC, Al Jazeera, Just Security, SCMP and national wires.")

# ------------------------------------------------------------- layout ------
def section(cv, x, y, title, w):
    cv.fill(x, y + 1, 7, 7, RED)
    cv.text(x + 11, y - 1.5, title, 11.5, INK, bold=True)
    cv.fill(x, y + 10.5, w, 1.1, INK)
    return y + 16

def top_story(cv, x, y, w, st):
    dl, head, body, label, src = st
    y = cv.mixed(x, y, [(dl + " - ", RED, True), (head, INK, True)], 11, w)
    y = cv.mixed(x, y + 0.5, [(label + " \u00b7 " + src + " - ", LCOL[label], True),
                              (body, GREY, False)], 9.9, w)
    return y + 5

def one_liner(cv, x, y, w, it):
    head, tail, label = it
    y = cv.mixed(x, y, [(head + " - ", INK, True), (tail + " ", GREY, False),
                        ("[" + label + "]", LCOL[label], True)], 8.9, w, leading=1.16)
    return y + 2.2

def render():
    cv = CV(W, H)
    cv.fill(0, 0, W, H, PAPER)
    M = 26
    CW = W - 2 * M
    # ---- masthead ----
    cv.fill(M, 12, CW, 1.6, INK)
    t = "THE DAILY WORLD"
    cv.text((W - cv.tw(t, 58, False, 2.0)) / 2, 16, t, 58, INK, sp=2.0)
    cv.fill(M, 80, CW, 2.6, INK)
    cv.fill(M, 85.5, CW, 10.5, DARK)
    cv.text(M + 8, 86.8, "THURSDAY 3 DECEMBER 2026", 9.5, (245, 245, 245), bold=True)
    mid = "THE WORLD'S NEWS OF ONE DAY, ON ONE PAGE"
    cv.text((W - cv.tw(mid, 9.5, False)) / 2, 86.8, mid, 9.5, (245, 245, 245))
    r = "GLOBAL EDITION \u00b7 No. 338"
    cv.text(W - M - 8 - cv.tw(r, 9.5, True), 86.8, r, 9.5, (245, 245, 245), bold=True)
    # ---- lead ----
    y = 100
    cv.text(M, y, "UKRAINE WAR \u00b7 THIRD STRAIGHT DAY OF STRIKES", 11, RED, bold=True)
    y = cv.para(M, y + 13, "RUSSIAN STRIKES BATTER KYIV - SHOPPING CENTRE HIT, AT LEAST 24 DEAD",
                23.5, INK, CW, bold=True, sp=1.1, leading=1.14)
    y = cv.para(M, y + 2, LEAD_DECK, 10.5, (52, 50, 48), CW, leading=1.28)
    hy = y + 6
    hero(cv, M, hy, CW, 140)
    sy = hy + 148
    cv.fill(M, sy, CW, 23, DARK)
    cv.text((W - cv.tw(STRIP, 9.8, True)) / 2, sy + 6.5, STRIP, 9.8, (245, 245, 245), bold=True)
    # ---- top band: two story columns + map column ----
    ty = sy + 32
    colw3 = (CW - 2 * 22) / 3
    xs = [M, M + colw3 + 22, M + 2 * (colw3 + 22)]
    y = section(cv, xs[0], ty, "TOP STORIES", colw3)
    for st in TOP[:2]:
        y = top_story(cv, xs[0], y, colw3, st)
    y = section(cv, xs[1], ty, "MORE HEADLINES", colw3)
    for st in TOP[2:]:
        y = top_story(cv, xs[1], y, colw3, st)
    hormuz_map(cv, xs[2], ty + 2, colw3, 100)
    cv.mixed(xs[2], ty + 106, [("TANKER AFIRE IN HORMUZ - ", INK, True),
                               ("Iran's Guard says a tanker hit a sea mine on an 'unauthorised' route out of the strait and caught fire. ", GREY, False),
                               ("[CLAIM]", LCOL['CLAIM'], True)], 9.2, colw3, leading=1.24)
    # ---- regional columns ----
    ry = 612
    y = section(cv, xs[0], ry, "EUROPE", colw3)
    for it in EUROPE:
        y = one_liner(cv, xs[0], y, colw3, it)
    y = section(cv, xs[0], y + 5, "MIDDLE EAST", colw3)
    for it in MIDEAST:
        y = one_liner(cv, xs[0], y, colw3, it)
    y = section(cv, xs[1], ry, "ASIA-PACIFIC", colw3)
    for it in ASIA:
        y = one_liner(cv, xs[1], y, colw3, it)
    y = section(cv, xs[1], y + 5, "AFRICA", colw3)
    for it in AFRICA:
        y = one_liner(cv, xs[1], y, colw3, it)
    y = section(cv, xs[2], ry, "CLIMATE, SCIENCE & TECH", colw3)
    for it in CLIMATE:
        y = one_liner(cv, xs[2], y, colw3, it)
    y = section(cv, xs[2], y + 5, "THE AMERICAS", colw3)
    for it in AMERICAS:
        y = one_liner(cv, xs[2], y, colw3, it)
    # ---- footer ----
    fy = 964
    cv.fill(M, fy, CW, 1.1, INK)
    nline = "IN NUMBERS: " + "  \u00b7  ".join(n + " " + w for n, w in NUMBERS[:4])
    cv.text(M, fy + 5, nline, 8.2, INK, bold=True)
    cv.para(M, fy + 19, LEGEND + " " + DATECHECK, 8.0, GREY, CW, leading=1.26)
    return cv

# ------------------------------------------------------- png + output ------
def downscale(cv):
    out = bytearray(W * H * 3)
    b, w2 = cv.b, cv.w
    for yy in range(H):
        r0 = (2 * yy) * w2 * 3
        r1 = r0 + w2 * 3
        o = yy * W * 3
        for xx in range(W):
            i0, i1 = r0 + 6 * xx, r1 + 6 * xx
            j = o + 3 * xx
            out[j] = (b[i0] + b[i0 + 3] + b[i1] + b[i1 + 3] + 2) // 4
            out[j + 1] = (b[i0 + 1] + b[i0 + 4] + b[i1 + 1] + b[i1 + 4] + 2) // 4
            out[j + 2] = (b[i0 + 2] + b[i0 + 5] + b[i1 + 2] + b[i1 + 5] + 2) // 4
    return out

def grain(img, seed=987654321):
    """Deterministic fine grain for a printed-paper feel."""
    st = seed
    for i in range(0, len(img), 3):
        st = (st * 1103515245 + 12345) & 0x7FFFFFFF
        d = 0 if (st >> 8) % 2 == 0 else (st >> 16) % 5 - 2
        for k in range(3):
            v = img[i + k] + d
            img[i + k] = 0 if v < 0 else (255 if v > 255 else v)
    return img

def paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c

def encode_png(img, w, h):
    stride = w * 3
    raw = bytearray()
    prev = bytes(stride)
    for yy in range(h):
        row = bytes(img[yy * stride:(yy + 1) * stride])
        cands = []
        sub = bytes((row[i] - (row[i - 3] if i >= 3 else 0)) & 255 for i in range(stride))
        up = bytes((row[i] - prev[i]) & 255 for i in range(stride))
        pae = bytes((row[i] - paeth(row[i - 3] if i >= 3 else 0, prev[i],
                                     prev[i - 3] if i >= 3 else 0)) & 255 for i in range(stride))
        for ftype, data in ((0, row), (1, sub), (2, up), (4, pae)):
            score = sum(abs(v - 256 if v > 127 else v) for v in data[::7])
            cands.append((score, ftype, data))
        cands.sort(key=lambda t: t[0])
        raw.append(cands[0][1])
        raw.extend(cands[0][2])
        prev = row
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    return png

def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(outdir, exist_ok=True)
    img = grain(downscale(render()))
    data = encode_png(img, W, H)
    with open(os.path.join(outdir, "entry.png"), "wb") as f:
        f.write(data)

if __name__ == "__main__":
    main()
