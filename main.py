#!/usr/bin/env python3
"""Draw one image summing up the world news of Sunday 6 December 2026.

Pure Python 3.13 standard library, offline, deterministic. Reads data.json
(stories verified against published sources; see NEWS.md) and renders a
1024x1024 PNG: title, hand-drawn equirectangular world map with one
numbered marker per story, and the stories grouped in sections.

Run:  python3 main.py            (writes output/entry.png)
      MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import json
import os
import struct
import sys
import zlib

W, H = 1024, 1024

PAPER = (247, 243, 234)
INK = (20, 33, 61)
RED = (178, 18, 46)
TEAL = (0, 102, 102)
GREEN = (34, 120, 60)
OCEAN = (208, 226, 232)
LAND = (232, 220, 192)
LAND_LINE = (120, 100, 70)
GRAT = (190, 208, 214)
FAINT = (120, 118, 110)
WHITE = (255, 255, 255)

# ---------------------------------------------------------------- 5x7 font
# Each glyph is 7 rows of 5 bits, top row first, bit 4 = leftmost pixel.
FONT = {
    "A": (0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "B": (0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E),
    "C": (0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E),
    "D": (0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E),
    "E": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F),
    "F": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10),
    "G": (0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F),
    "H": (0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "I": (0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "J": (0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C),
    "K": (0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11),
    "L": (0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F),
    "M": (0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11),
    "N": (0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11),
    "O": (0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "P": (0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10),
    "Q": (0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D),
    "R": (0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11),
    "S": (0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E),
    "T": (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    "U": (0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "V": (0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04),
    "W": (0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11),
    "X": (0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11),
    "Y": (0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04),
    "Z": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F),
    "0": (0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E),
    "1": (0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "2": (0x0E, 0x11, 0x01, 0x02, 0x04, 0x08, 0x1F),
    "3": (0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E),
    "4": (0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02),
    "5": (0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E),
    "6": (0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E),
    "7": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08),
    "8": (0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E),
    "9": (0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C),
    " ": (0, 0, 0, 0, 0, 0, 0),
    ".": (0, 0, 0, 0, 0, 0x0C, 0x0C),
    ",": (0, 0, 0, 0, 0x0C, 0x04, 0x08),
    "'": (0x04, 0x04, 0x08, 0, 0, 0, 0),
    "-": (0, 0, 0, 0x0E, 0, 0, 0),
    ":": (0, 0x0C, 0x0C, 0, 0x0C, 0x0C, 0),
    ";": (0, 0x0C, 0x0C, 0, 0x0C, 0x04, 0x08),
    "!": (0x04, 0x04, 0x04, 0x04, 0x04, 0, 0x04),
    "?": (0x0E, 0x11, 0x01, 0x02, 0x04, 0, 0x04),
    "(": (0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02),
    ")": (0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08),
    "/": (0x01, 0x01, 0x02, 0x04, 0x08, 0x10, 0x10),
    "&": (0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D),
    "%": (0x18, 0x19, 0x02, 0x04, 0x08, 0x13, 0x03),
    "+": (0, 0x04, 0x04, 0x0E, 0x04, 0x04, 0),
    "=": (0, 0, 0x1F, 0, 0x1F, 0, 0),
    '"': (0x0A, 0x0A, 0x0A, 0, 0, 0, 0),
    "*": (0, 0x04, 0x15, 0x0E, 0x15, 0x04, 0),
    "$": (0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04),
    "_": (0, 0, 0, 0, 0, 0, 0x1F),
}


def text_width(s, scale):
    return len(s) * (5 * scale + scale) - scale if s else 0


def wrap_text(s, max_w, scale):
    """Greedy word wrap; returns a list of lines."""
    words = s.split(" ")
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect(self, x0, y0, x1, y1, c):
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            for x in range(max(0, x0), min(self.w, x1 + 1)):
                self.set(x, y, c)

    def hline(self, x0, x1, y, c):
        for x in range(max(0, x0), min(self.w, x1 + 1)):
            self.set(x, y, c)

    def vline(self, x, y0, y1, c):
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            self.set(x, y, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        while True:
            self.set(x, y, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def disc(self, cx, cy, r, c):
        for y in range(cy - r, cy + r + 1):
            half = int((r * r - (y - cy) * (y - cy)) ** 0.5)
            for x in range(cx - half, cx + half + 1):
                self.set(x, y, c)

    def ring(self, cx, cy, r, c):
        for y in range(cy - r - 1, cy + r + 2):
            for x in range(cx - r - 1, cx + r + 2):
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                if r - 0.6 <= d <= r + 0.6:
                    self.set(x, y, c)

    def fill_poly(self, pts, c):
        """Even-odd scanline fill of a polygon given as [(x, y), ...]."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h - 1, max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                for x in range(int(xs[k]) + 1, int(xs[k + 1]) + 1):
                    self.set(x, y, c)

    def poly_line(self, pts, c):
        n = len(pts)
        for i in range(n):
            self.line(pts[i][0], pts[i][1], pts[(i + 1) % n][0],
                      pts[(i + 1) % n][1], c)

    def text(self, x, y, s, scale, c):
        cx = x
        for ch in s:
            glyph = FONT.get(ch, FONT["?"])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits & (1 << (4 - col)):
                        for dy in range(scale):
                            for dx in range(scale):
                                self.set(cx + col * scale + dx,
                                         y + row * scale + dy, c)
            cx += 5 * scale + scale
        return cx - x


# -------------------------------------------------------------- continents
# Coarse hand-drawn outlines, (lon, lat) pairs.
NORTH_AMERICA = [(-168, 66), (-158, 58), (-152, 60), (-140, 60), (-135, 57),
                 (-130, 54), (-125, 49), (-124, 42), (-120, 34), (-114, 29),
                 (-110, 24), (-105, 20), (-97, 16), (-94, 17), (-90, 14),
                 (-86, 12), (-83, 9), (-80, 8), (-79, 9), (-83, 10),
                 (-87, 13), (-90, 14), (-92, 15), (-97, 16), (-97, 19),
                 (-96, 19), (-93, 19), (-90, 21), (-87, 21), (-86, 16),
                 (-83, 25), (-81, 25), (-80, 27), (-81, 31), (-76, 35),
                 (-75, 38), (-74, 40), (-70, 42), (-68, 44), (-66, 45),
                 (-60, 47), (-55, 52), (-60, 55), (-65, 60), (-68, 58),
                 (-78, 62), (-85, 66), (-92, 66), (-95, 69), (-110, 68),
                 (-125, 70), (-140, 70), (-155, 71), (-165, 68)]
GREENLAND = [(-58, 64), (-52, 60), (-43, 60), (-40, 64), (-32, 68),
             (-22, 70), (-20, 74), (-25, 76), (-35, 77), (-50, 76),
             (-58, 74), (-62, 70)]
SOUTH_AMERICA = [(-79, 9), (-77, 7), (-75, 10), (-72, 12), (-64, 10),
                 (-60, 8), (-54, 6), (-51, 4), (-50, 0), (-44, -3),
                 (-38, -5), (-35, -8), (-39, -13), (-40, -20), (-48, -25),
                 (-52, -32), (-57, -38), (-62, -41), (-65, -45), (-67, -50),
                 (-68, -54), (-71, -54), (-73, -50), (-73, -44), (-73, -37),
                 (-71, -30), (-70, -23), (-70, -18), (-75, -15), (-77, -12),
                 (-81, -6), (-81, -3), (-80, 1), (-79, 7)]
AFRICA = [(-6, 35), (-10, 31), (-15, 27), (-17, 21), (-17, 15), (-15, 11),
          (-12, 8), (-8, 5), (-4, 5), (0, 6), (6, 4), (9, 4), (12, -1),
          (13, -6), (12, -12), (13, -17), (14, -22), (16, -28), (19, -34),
          (26, -34), (32, -29), (35, -24), (40, -16), (40, -11), (42, -4),
          (46, -1), (51, 2), (51, 10), (48, 11), (44, 11), (40, 15),
          (38, 18), (37, 22), (34, 27), (32, 31), (30, 31), (22, 33),
          (15, 32), (11, 34), (10, 37), (5, 37), (0, 36)]
EURASIA = [(-10, 36), (-9, 43), (-2, 48), (0, 50), (5, 53), (8, 57),
           (10, 59), (6, 62), (12, 66), (18, 70), (25, 71), (32, 70),
           (40, 68), (50, 69), (60, 69), (70, 72), (80, 73), (90, 75),
           (100, 77), (110, 74), (120, 73), (130, 72), (140, 72),
           (150, 70), (158, 69), (162, 66), (170, 66), (178, 65),
           (178, 62), (170, 60), (162, 60), (156, 52), (150, 59),
           (142, 58), (140, 54), (135, 50), (130, 42), (127, 40),
           (122, 38), (120, 35), (120, 28), (112, 22), (108, 20),
           (105, 18), (103, 16), (100, 14), (98, 10), (98, 6), (100, 1),
           (104, 1), (100, 6), (97, 8), (95, 15), (92, 16), (91, 22),
           (88, 22), (86, 20), (80, 16), (80, 13), (77, 8), (76, 10),
           (74, 14), (72, 20), (68, 23), (66, 25), (62, 25), (58, 25),
           (56, 26), (52, 26), (50, 29), (48, 30), (50, 26), (54, 24),
           (57, 22), (59, 20), (58, 17), (55, 17), (52, 15), (48, 14),
           (44, 12), (42, 15), (40, 18), (38, 22), (36, 27), (35, 29),
           (34, 31), (34, 36), (36, 36), (34, 33), (30, 36), (27, 37),
           (24, 36), (22, 37), (20, 39), (19, 42), (15, 44), (12, 44),
           (10, 44), (8, 44), (8, 42), (10, 40), (12, 42), (14, 42),
           (16, 40), (16, 38), (14, 38), (12, 38), (10, 37), (8, 37),
           (5, 36), (0, 36), (-2, 37), (-6, 36), (-9, 37)]
AUSTRALIA = [(113, -22), (114, -30), (115, -33), (118, -35), (124, -33),
             (129, -32), (132, -32), (135, -35), (137, -35), (140, -38),
             (145, -38), (150, -37), (153, -32), (153, -27), (150, -22),
             (146, -19), (142, -15), (142, -11), (137, -12), (135, -15),
             (132, -12), (130, -13), (126, -14), (122, -17), (118, -20)]
TASMANIA = [(145, -41), (148, -41), (148, -43), (146, -44), (145, -42)]
UK = [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (0, 53), (1, 51),
      (-2, 50)]
JAPAN = [(130, 31), (132, 33), (135, 34), (137, 35), (139, 36), (140, 38),
         (141, 40), (142, 42), (143, 44), (141, 45), (140, 43), (139, 39),
         (137, 37), (135, 35), (133, 34), (130, 32)]
SUMATRA = [(95, 5), (98, 3), (101, 0), (104, -3), (106, -6), (104, -6),
           (100, -1), (97, 2)]
BORNEO = [(109, 1), (111, 2), (114, 4), (117, 6), (119, 2), (117, -2),
          (114, -3), (110, -3)]
NEW_GUINEA = [(131, -1), (135, -2), (138, -4), (141, -6), (144, -6),
              (147, -7), (146, -8), (141, -8), (136, -6), (132, -3)]
NEW_ZEALAND = [(167, -45), (170, -42), (173, -40), (175, -38), (177, -38),
               (175, -41), (172, -43), (168, -46)]
MADAGASCAR = [(44, -16), (47, -15), (50, -16), (49, -20), (47, -24),
              (44, -25), (43, -21)]
ICELAND = [(-22, 64), (-18, 63), (-15, 64), (-14, 66), (-18, 66), (-22, 65)]
CUBA = [(-84, 22), (-80, 23), (-76, 21), (-74, 20), (-77, 21), (-81, 22)]
PHILIPPINES = [(120, 18), (122, 17), (122, 13), (120, 12), (120, 15)]
SRI_LANKA = [(80, 9), (81, 8), (80, 6), (79, 7)]
TAIWAN = [(120, 22), (121, 23), (121, 25), (120, 24)]

LANDMASSES = [NORTH_AMERICA, GREENLAND, SOUTH_AMERICA, AFRICA, EURASIA,
              AUSTRALIA, TASMANIA, UK, JAPAN, SUMATRA, BORNEO, NEW_GUINEA,
              NEW_ZEALAND, MADAGASCAR, ICELAND, CUBA, PHILIPPINES,
              SRI_LANKA, TAIWAN]

SECTION_COLORS = {"WAR & SECURITY": RED, "POLITICS & DIPLOMACY": INK,
                  "ECONOMY, TECH & SCIENCE": TEAL,
                  "SPORT, CULTURE & SOCIETY": GREEN}

# Map frame: x 100..924, y 116..364; lon -180..180, lat 84..-60.
MX0, MY0, MW, MH = 100, 116, 824, 248
LAT_TOP, LAT_BOT = 84.0, -60.0


def project(lon, lat):
    x = MX0 + (lon + 180.0) / 360.0 * MW
    y = MY0 + (LAT_TOP - lat) / (LAT_TOP - LAT_BOT) * MH
    return int(round(x)), int(round(y))


def spread_markers(pts, min_d=32, iters=400):
    """Push overlapping marker positions apart; returns new positions.

    Discs are 24 px across, so the minimum centre distance is 32 px to
    leave a visible gap. Points are clamped inside the map frame on
    every pass, otherwise the clamp at the end would pile markers up
    against the frame edge again.
    """
    pos = [list(map(float, p)) for p in pts]
    x_lo, x_hi = MX0 + 14, MX0 + MW - 14
    y_lo, y_hi = MY0 + 14, MY0 + MH - 14
    for _ in range(iters):
        moved = False
        for i in range(len(pos)):
            for j in range(i + 1, len(pos)):
                dx = pos[j][0] - pos[i][0]
                dy = pos[j][1] - pos[i][1]
                d2 = dx * dx + dy * dy
                if d2 < min_d * min_d and d2 > 0:
                    d = d2 ** 0.5
                    push = (min_d - d) / 2.0 + 0.5
                    ux, uy = dx / d, dy / d
                    pos[i][0] -= ux * push
                    pos[i][1] -= uy * push
                    pos[j][0] += ux * push
                    pos[j][1] += uy * push
                    moved = True
                elif d2 == 0:
                    pos[j][0] += min_d
                    moved = True
        for p in pos:
            p[0] = max(x_lo, min(x_hi, p[0]))
            p[1] = max(y_lo, min(y_hi, p[1]))
        if not moved:
            break
    return [(int(round(x)), int(round(y))) for x, y in pos]


# -------------------------------------------------------------------- PNG
def chunk(typ, data):
    out = struct.pack(">I", len(data)) + typ + data
    out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return out


def encode_png(cv):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw.extend(cv.px[y * cv.w * 3:(y + 1) * cv.w * 3])
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    return png


# ------------------------------------------------------------------ render
def render(data):
    cv = Canvas(W, H, PAPER)
    stories = []
    for sec in data["sections"]:
        for st in sec["stories"]:
            stories.append((sec["name"], st))

    # Title block.
    cv.text(24, 26, data["title"], 5, INK)
    cv.text(24, 76, data["subtitle"], 3, RED)
    right = "%d STORIES" % len(stories)
    cv.text(W - 24 - text_width(right, 3), 76, right, 3, INK)
    cv.hline(24, W - 24, 106, INK)
    cv.hline(24, W - 24, 109, INK)

    # Map frame.
    cv.rect(MX0, MY0, MX0 + MW, MY0 + MH, OCEAN)
    for lon in range(-150, 181, 30):
        x, _ = project(lon, 0)
        cv.vline(x, MY0, MY0 + MH, GRAT)
    for lat in range(-60, 85, 30):
        _, y = project(0, lat)
        cv.hline(MX0, MX0 + MW, y, GRAT)
    for poly in LANDMASSES:
        pts = [project(lon, lat) for lon, lat in poly]
        cv.fill_poly(pts, LAND)
        cv.poly_line(pts, LAND_LINE)
    cv.rect(MX0, MY0, MX0 + MW, MY0, INK)
    cv.rect(MX0, MY0 + MH, MX0 + MW, MY0 + MH, INK)
    cv.rect(MX0, MY0, MX0, MY0 + MH, INK)
    cv.rect(MX0 + MW, MY0, MX0 + MW, MY0 + MH, INK)

    # Markers.
    true_pos = [project(st["lon"], st["lat"]) for _, st in stories]
    shown = spread_markers(true_pos)
    for i in range(len(shown)):
        for j in range(i + 1, len(shown)):
            dx = shown[j][0] - shown[i][0]
            dy = shown[j][1] - shown[i][1]
            if dx * dx + dy * dy < 28 * 28:
                raise SystemExit(
                    "markers %d and %d still overlap after spreading"
                    % (stories[i][1]["n"], stories[j][1]["n"]))
    for idx, ((_, st), (tx, ty), (sx, sy)) in enumerate(
            zip(stories, true_pos, shown)):
        if abs(sx - tx) > 4 or abs(sy - ty) > 4:
            cv.line(sx, sy, tx, ty, RED)
            cv.disc(tx, ty, 2, RED)
        num = str(st["n"])
        r = 12 if len(num) > 1 else 10
        cv.disc(sx, sy, r, RED)
        cv.ring(sx, sy, r, WHITE)
        tw = text_width(num, 2)
        cv.text(sx - tw // 2, sy - 7, num, 2, WHITE)

    caption = "WHERE IT HAPPENED - EACH NUMBER MARKS A STORY"
    cv.text((W - text_width(caption, 2)) // 2, 372, caption, 2, INK)

    # Story sections, two columns.
    col_w = 478
    col_x = [24, 522]
    col_y = [398, 398]
    half = (len(stories) + 1) // 2
    columns = [stories[:half], stories[half:]]
    # Keep sections whole: recompute split so no section is cut across
    # columns unless it has to be. With 8/5/4/5 the clean split is after
    # section 2 (13 stories) vs sections 3+4 (9 stories).
    columns = [[s for s in stories if s[0] in
                ("WAR & SECURITY", "POLITICS & DIPLOMACY")],
               [s for s in stories if s[0] in
                ("ECONOMY, TECH & SCIENCE", "SPORT, CULTURE & SOCIETY")]]
    for ci, col in enumerate(columns):
        x = col_x[ci]
        y = col_y[ci]
        current = None
        for sec_name, st in col:
            if sec_name != current:
                current = sec_name
                color = SECTION_COLORS[sec_name]
                cv.rect(x, y, x + col_w, y + 23, color)
                cv.text(x + 8, y + 5, sec_name, 2, WHITE)
                y += 31
            line = "%d. %s - %s" % (st["n"], st["headline"], st["place"])
            lines = wrap_text(line, col_w, 2)
            for ln in lines:
                cv.text(x, y, ln, 2, INK)
                y += 15
            y += 5
        col_y[ci] = y
    if max(col_y) > 940:
        raise SystemExit("layout overflow: columns end at %s" % (col_y,))

    # Footer.
    cv.hline(24, W - 24, 946, INK)
    f1 = "STORIES FIRST REPORTED 5-6 DEC 2026 - EACH ONE 6 DEC IN SOME TIME ZONE."
    f2 = "FULL SOURCES IN NEWS.MD - DRAWN BY CODE, NO PHOTOGRAPHS."
    cv.text(24, 956, f1, 2, INK)
    cv.text(24, 976, f2, 2, FAINT)
    return cv


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "data.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    cv = render(data)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.path.join(here, "output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(encode_png(cv))
    print("wrote %s (%d bytes)" % (path, os.path.getsize(path)))


if __name__ == "__main__":
    main()
