#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted kitchen robot hoists its first sourdough.

Drawn entirely in code with the Python standard library: a small raster
canvas, scanline shapes, gradients and soft alpha shading, encoded as PNG
with zlib/struct. Deterministic: no clock, no unseeded randomness.
Writes $MAKEFUN_OUTPUT_DIR/entry.png (fallback ./out/entry.png).
"""
import math
import os
import struct
import zlib

W = H = 1024
px = bytearray(W * H * 3)


def clamp(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


def blend(x, y, c, a=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 1.0:
            px[i], px[i + 1], px[i + 2] = c[0], c[1], c[2]
        elif a > 0:
            b = 1.0 - a
            px[i] = clamp(px[i] * b + c[0] * a)
            px[i + 1] = clamp(px[i + 1] * b + c[1] * a)
            px[i + 2] = clamp(px[i + 2] * b + c[2] * a)


def lerp(c1, c2, t):
    return tuple(clamp(c1[k] + (c2[k] - c1[k]) * t) for k in range(3))


def vgrad(top, bottom):
    for y in range(H):
        c = lerp(top, bottom, y / (H - 1))
        row = bytes(c) * W
        px[y * W * 3:(y + 1) * W * 3] = row


def rect(x0, y0, x1, y1, c, a=1.0):
    for y in range(max(0, int(y0)), min(H, int(y1))):
        for x in range(max(0, int(x0)), min(W, int(x1))):
            blend(x, y, c, a)


def ellipse(cx, cy, rx, ry, c, a=1.0, c2=None, rot=0.0):
    """Filled ellipse, optionally rotated, vertical gradient c -> c2."""
    r = max(rx, ry) + 2
    cs, sn = math.cos(rot), math.sin(rot)
    for y in range(max(0, int(cy - r)), min(H, int(cy + r) + 1)):
        t = (y - (cy - ry)) / (2 * ry) if ry else 0
        col = lerp(c, c2, min(1, max(0, t))) if c2 else c
        for x in range(max(0, int(cx - r)), min(W, int(cx + r) + 1)):
            dx, dy = x - cx, y - cy
            u = (dx * cs + dy * sn) / rx
            v = (-dx * sn + dy * cs) / ry
            d = u * u + v * v
            if d <= 1.0:
                edge = min(1.0, (1.0 - math.sqrt(d)) * min(rx, ry) * 0.5)
                blend(x, y, col, a * max(0.0, edge))


def ring(cx, cy, rx, ry, width, c, a=1.0, a0=0.0, a1=2 * math.pi):
    steps = max(24, int(max(rx, ry) * 1.6))
    pts = []
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
    polyline(pts, width, c, a)


def capsule(x0, y0, x1, y1, width, c, a=1.0):
    r = width / 2
    vx, vy = x1 - x0, y1 - y0
    L2 = vx * vx + vy * vy or 1
    for y in range(max(0, int(min(y0, y1) - r - 1)), min(H, int(max(y0, y1) + r) + 2)):
        for x in range(max(0, int(min(x0, x1) - r - 1)), min(W, int(max(x0, x1) + r) + 2)):
            t = max(0.0, min(1.0, ((x - x0) * vx + (y - y0) * vy) / L2))
            dx, dy = x - (x0 + t * vx), y - (y0 + t * vy)
            d = math.hypot(dx, dy)
            if d <= r:
                blend(x, y, c, a * min(1.0, (r - d) * 0.9 + 0.35))


def polyline(pts, width, c, a=1.0):
    for i in range(len(pts) - 1):
        capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], width, c, a)


def bezier(p0, p1, p2, p3, width, c, a=1.0):
    pts = []
    for i in range(41):
        t = i / 40
        mt = 1 - t
        pts.append((mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0],
                    mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1]))
    polyline(pts, width, c, a)


def polygon(pts, c, a=1.0, c2=None):
    """Scanline polygon fill, optional vertical gradient c -> c2."""
    ys = [p[1] for p in pts]
    y0, y1 = max(0, int(min(ys))), min(H - 1, int(max(ys)))
    n = len(pts)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x_a, y_a = pts[i]
            x_b, y_b = pts[(i + 1) % n]
            if (y_a <= y < y_b) or (y_b <= y < y_a):
                xs.append(x_a + (y - y_a) * (x_b - x_a) / (y_b - y_a))
        xs.sort()
        t = (y - min(ys)) / max(1, (max(ys) - min(ys)))
        col = lerp(c, c2, t) if c2 else c
        for i in range(0, len(xs) - 1, 2):
            for x in range(max(0, int(xs[i])), min(W, int(xs[i + 1]) + 1)):
                blend(x, y, col, a)


def rrect(cx, cy, w, h, rad, c, a=1.0, c2=None, rot=0.0):
    r = math.hypot(w, h) / 2 + 2
    cs, sn = math.cos(rot), math.sin(rot)
    hw, hh = w / 2 - rad, h / 2 - rad
    for y in range(max(0, int(cy - r)), min(H, int(cy + r) + 1)):
        t = (y - (cy - h / 2)) / h
        col = lerp(c, c2, min(1, max(0, t))) if c2 else c
        for x in range(max(0, int(cx - r)), min(W, int(cx + r) + 1)):
            dx, dy = x - cx, y - cy
            u = abs(dx * cs + dy * sn) - hw
            v = abs(-dx * sn + dy * cs) - hh
            d = math.hypot(max(u, 0), max(v, 0)) + min(max(u, v), 0) - rad
            if d <= 0:
                blend(x, y, col, a * min(1.0, -d * 0.7 + 0.4))


# --- tiny 5x7 bitmap font (only the glyphs the banner needs) ---------------
FONT = {
    'L': ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'F': ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    'C': ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'I': ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'V': ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    'D': ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    '!': ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    'U': ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    ' ': ["00000"] * 7,
}


def text(s, cx, cy, scale, c):
    w = len(s) * 6 * scale - scale
    x0 = cx - w / 2
    y0 = cy - 3.5 * scale
    for i, ch in enumerate(s):
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    rect(x0 + (i * 6 + gx) * scale, y0 + gy * scale,
                         x0 + (i * 6 + gx + 1) * scale, y0 + (gy + 1) * scale, c)


class LCG:
    def __init__(self, seed):
        self.s = seed

    def next(self):
        self.s = (1103515245 * self.s + 12345) & 0x7FFFFFFF
        return self.s / 0x7FFFFFFF


# palette
INK = (74, 42, 32)
CREAM = (255, 246, 226)
WHITE = (255, 253, 248)
TEAL = (64, 160, 158)
TEAL_D = (38, 112, 116)
MINT = (168, 224, 210)
CORAL = (232, 98, 76)
AMBER = (255, 183, 71)
CRUST = (214, 138, 62)
CRUST_D = (150, 84, 34)
CRUMB = (250, 226, 178)
WOOD = (168, 108, 62)
WOOD_D = (120, 72, 40)


def kitchen():
    vgrad((252, 222, 168), (240, 178, 120))
    # arched window glow behind the hero
    ellipse(512, 430, 400, 400, (255, 240, 205), 0.85, (252, 214, 158))
    ellipse(512, 430, 352, 352, (255, 248, 224), 0.9, (253, 226, 176))
    ring(512, 430, 376, 376, 10, (196, 128, 84), 0.32)
    capsule(512, 78, 512, 782, 8, (206, 142, 92), 0.22)
    capsule(160, 430, 864, 430, 8, (206, 142, 92), 0.22)
    # sun disc + hills in the window, kept very pale
    ellipse(700, 240, 62, 62, (255, 214, 120), 0.8)
    ellipse(330, 700, 260, 90, (244, 196, 140), 0.5)
    ellipse(700, 720, 280, 100, (238, 182, 126), 0.5)
    # wall tiles hint at the sides
    for row in range(6):
        for col in range(3):
            for sx in (28, 880):
                rrect(sx + col * 42, 300 + row * 62, 36, 54, 8,
                      (250, 206, 158), 0.5)
    # shelf with jars, upper right; hanging pans, upper left
    rect(806, 196, 1000, 212, WOOD_D)
    for jx, jc, jh in ((838, CORAL, 62), (892, TEAL, 82), (950, AMBER, 54)):
        rrect(jx, 196 - jh / 2, 42, jh, 10, jc, 0.95)
        rect(jx - 24, 188 - jh, jx + 24, 198 - jh, WOOD_D)
        ellipse(jx - 10, 196 - jh / 2, 7, jh / 3, WHITE, 0.35)
    capsule(84, 120, 84, 196, 7, INK, 0.7)
    ellipse(84, 252, 52, 58, (120, 130, 140), 1, (84, 94, 106))
    ellipse(84, 252, 38, 44, (168, 178, 188), 1)
    capsule(176, 120, 176, 176, 7, INK, 0.7)
    ellipse(176, 216, 40, 44, (196, 110, 70), 1, (150, 78, 46))
    ellipse(176, 216, 28, 32, (226, 150, 100), 1)
    # counter / floor
    rect(0, 812, W, H, (176, 112, 66))
    for y in range(812, H):
        c = lerp((196, 132, 80), (140, 86, 48), (y - 812) / 212)
        px[y * W * 3:(y + 1) * W * 3] = bytes(c) * W
    rect(0, 806, W, 820, (214, 156, 98))
    for x in range(90, W, 170):
        capsule(x, 824, x - 26, 1020, 5, WOOD_D, 0.45)
    capsule(0, 812, W, 812, 6, WOOD_D, 0.6)


def banner():
    capsule(120, 8, 214, 60, 5, INK, 0.65)
    capsule(904, 8, 810, 60, 5, INK, 0.65)
    # ribbon tails
    polygon([(158, 52), (214, 44), (214, 116), (158, 126), (186, 88)], CORAL)
    polygon([(866, 52), (810, 44), (810, 116), (866, 126), (838, 88)], CORAL)
    rrect(512, 82, 640, 84, 20, (255, 248, 230), 1, (250, 230, 196))
    polyline([(202, 48), (822, 48)], 5, CORAL, 0.9)
    polyline([(202, 116), (822, 116)], 5, CORAL, 0.9)
    text("LOAF ACHIEVED!", 512, 82, 7, (196, 62, 44))


def loaf_and_board():
    # steam curls drifting up from the crust, clear of the banner
    for sx, ph in ((262, 6), (762, -4)):
        bezier((sx, 238), (sx - 30, 204 + ph), (sx + 30, 186 + ph), (sx - 6, 152 + ph),
               11, WHITE, 0.4)
    # board, tilted: left high, right low (the loaf is sliding that way)
    polygon([(150, 478), (874, 386), (892, 428), (168, 522)], WOOD, 1, WOOD_D)
    polygon([(150, 478), (874, 386), (880, 402), (156, 494)], (204, 150, 94))
    capsule(182, 500, 862, 410, 5, WOOD_D, 0.5)
    ellipse(848, 414, 14, 9, WOOD_D, 0.85, rot=-0.12)  # handle hole
    # lopsided boule: proud dome on the left, sagging droop on the right
    pts = []
    cx, cy = 500, 318
    for i in range(121):
        t = i / 120 * 2 * math.pi
        x = cx + 302 * math.cos(t)
        y = cy + 158 * math.sin(t)
        lift = -72 * max(0.0, -math.cos(t)) ** 1.4 * (1 if math.sin(t) < 0 else 0.25)
        droop = 96 * max(0.0, math.cos(t)) ** 2.4 * (0.35 + 0.65 * max(0.0, math.sin(t)))
        sag = 26 * max(0.0, math.sin(t)) * max(0.0, math.cos(t))
        wob = 8 * math.sin(3 * t + 1.2)
        pts.append((x + wob * math.cos(t), y + lift + droop + sag + wob * math.sin(t)))
    polygon(pts, (234, 168, 88), 1, (164, 96, 40))
    # drooping lobe spilling over the board's low right edge
    ellipse(768, 402, 92, 74, (222, 150, 74), 1, (150, 84, 34), rot=0.35)
    ellipse(806, 448, 52, 44, (206, 132, 62), 1, (140, 76, 30), rot=0.3)
    # crust shading: golden top light, deep toasted underside
    ellipse(404, 224, 216, 84, (248, 196, 112), 0.7, rot=-0.12)
    ellipse(612, 404, 200, 58, (146, 80, 32), 0.4, rot=0.12)
    ellipse(262, 322, 74, 100, (164, 96, 42), 0.32, rot=0.18)
    ellipse(330, 196, 110, 42, (255, 220, 150), 0.55, rot=-0.2)
    # baked speckles on the crust (deterministic)
    rng = LCG(777)
    for _ in range(260):
        x = 210 + rng.next() * 600
        y = 170 + rng.next() * 290
        if ((x - 500) / 300) ** 2 + ((y - 318) / 160) ** 2 < 0.92:
            r = 2 + rng.next() * 4
            ellipse(x, y, r, r * 0.7,
                    (170, 100, 44) if rng.next() < 0.6 else (252, 210, 140), 0.5)
    # flour dusting patches, kept subtle so the crust still reads baked
    for fx, fy, frx, fry, rot in ((372, 208, 104, 32, -0.18), (548, 240, 84, 28, 0.08),
                                  (286, 292, 58, 24, 0.3), (676, 316, 66, 24, 0.35)):
        ellipse(fx, fy, frx, fry, (255, 244, 222), 0.38, rot=rot)
    # scoring slashes: smooth curved cuts, pale crumb with a toasted lip
    for sx, sy, ln, ang in ((322, 262, 128, -0.52), (472, 226, 144, -0.44),
                            (616, 268, 124, -0.3)):
        dx, dy = math.cos(ang) * ln / 2, math.sin(ang) * ln / 2
        # gentle arc: control points bowed upward, ends droop a little
        p0, p3 = (sx - dx, sy - dy + 10), (sx + dx, sy + dy + 10)
        p1 = (sx - dx * 0.33, sy - dy * 0.33 - 12)
        p2 = (sx + dx * 0.33, sy + dy * 0.33 - 12)
        bezier((p0[0], p0[1] + 8), (p1[0], p1[1] + 8), (p2[0], p2[1] + 8),
               (p3[0], p3[1] + 8), 22, (146, 80, 32), 0.85)
        bezier(p0, p1, p2, p3, 19, CRUMB)
        bezier((p0[0] + dx * 0.3, p0[1] + dy * 0.3 - 4),
               (p1[0], p1[1] - 4), (p2[0], p2[1] - 4),
               (p3[0] - dx * 0.3, p3[1] - dy * 0.3 - 4), 9, (255, 242, 214), 0.9)
    # outline last so the silhouette stays crisp
    polyline(pts + [pts[0]], 10, (122, 64, 28), 0.9)
    ring(768, 402, 92, 74, 8, (122, 64, 28), 0.55, -0.4, 2.2)
    # wobble lines + crumb trail off the low edge: it is about to slide
    for wx, wy in ((884, 356), (902, 420)):
        ring(wx, wy, 20, 30, 6, INK, 0.4, -0.9, 0.9)
    for crx, cry, cr in ((878, 496, 13), (906, 544, 10), (892, 596, 8), (922, 636, 6)):
        ellipse(crx, cry, cr, cr * 0.8, CRUST)
        ellipse(crx - cr * 0.3, cry - cr * 0.3, cr * 0.45, cr * 0.35, CRUMB)


def robot():
    # soft shadow
    ellipse(512, 946, 250, 42, (90, 48, 26), 0.4)
    ellipse(512, 942, 180, 30, (90, 48, 26), 0.35)
    # legs + big shoes, braced apart under the weight
    capsule(452, 828, 428, 916, 44, TEAL_D)
    capsule(574, 828, 604, 916, 44, TEAL_D)
    ellipse(414, 928, 64, 28, CORAL, 1, (196, 70, 52))
    ellipse(620, 928, 64, 28, CORAL, 1, (196, 70, 52))
    ellipse(392, 916, 30, 12, WHITE, 0.45)
    ellipse(598, 916, 30, 12, WHITE, 0.45)
    # arms raised, straining up to the board (behind head/body edges)
    capsule(392, 700, 308, 562, 48, TEAL)
    capsule(308, 562, 274, 500, 44, TEAL)
    capsule(634, 700, 714, 544, 48, TEAL)
    capsule(714, 544, 736, 432, 44, TEAL)
    capsule(392, 700, 308, 562, 16, MINT, 0.7)
    capsule(634, 700, 714, 544, 16, MINT, 0.7)
    # body: round enamel belly
    ellipse(512, 742, 158, 138, (92, 188, 182), 1, TEAL_D)
    ellipse(452, 680, 84, 62, WHITE, 0.28, rot=-0.4)
    # apron
    polygon([(430, 646), (594, 646), (626, 842), (398, 842)], (255, 250, 238), 1,
            (238, 222, 196))
    polyline([(430, 646), (398, 842), (626, 842), (594, 646)], 7, (206, 182, 150), 0.9)
    capsule(430, 646, 594, 646, 16, CORAL)               # apron strap band
    # coral bow pinned to the apron chest, under the chin
    polygon([(512, 684), (458, 662), (462, 706)], CORAL)
    polygon([(512, 684), (566, 662), (562, 706)], CORAL)
    ellipse(512, 684, 16, 15, (196, 70, 52))
    ellipse(506, 678, 6, 5, (255, 170, 150))
    rrect(512, 792, 116, 72, 14, (250, 238, 216))        # pocket
    polyline([(454, 764), (570, 764), (570, 828), (454, 828), (454, 764)], 6,
             (206, 182, 150), 0.9)
    # little heart stitched on the pocket
    ellipse(496, 790, 17, 15, CORAL)
    ellipse(528, 790, 17, 15, CORAL)
    polygon([(480, 796), (544, 796), (512, 830)], CORAL)
    # flour smears wiped across the apron
    ellipse(448, 730, 40, 22, (232, 216, 190), 0.85, rot=0.35)
    ellipse(470, 712, 30, 15, WHITE, 0.7, rot=0.3)
    ellipse(586, 724, 42, 20, WHITE, 0.55, rot=-0.4)
    ellipse(512, 856, 120, 18, WHITE, 0.5)
    # neck ring + head
    rrect(512, 622, 110, 34, 14, (120, 130, 140), 1, (84, 94, 106))
    ellipse(512, 512, 172, 148, (255, 240, 216), 1, (238, 206, 170))
    ellipse(430, 446, 92, 56, WHITE, 0.55, rot=-0.35)
    ring(512, 512, 172, 148, 8, (196, 150, 104), 0.8)
    # ear dials
    ellipse(338, 528, 30, 40, CORAL, 1, (196, 70, 52))
    ellipse(686, 528, 30, 40, CORAL, 1, (196, 70, 52))
    ellipse(338, 528, 14, 20, AMBER)
    ellipse(686, 528, 14, 20, AMBER)
    # face screen
    ellipse(512, 524, 132, 108, (52, 58, 74), 1, (34, 38, 54))
    ellipse(452, 466, 66, 30, WHITE, 0.16, rot=-0.3)
    # left eye: wide, glowing, looking up at the loaf
    ellipse(458, 512, 34, 42, AMBER)
    ellipse(458, 512, 34, 42, (255, 214, 120), 0.0)
    ellipse(458, 500, 17, 22, (255, 226, 150))
    ellipse(466, 488, 9, 11, WHITE)
    ellipse(458, 528, 20, 12, (232, 140, 40), 0.8)
    # right eye: squinting shut with pride (happy arc)
    ring(572, 518, 32, 26, 13, AMBER, 1, math.pi * 1.08, math.pi * 1.92)
    # brows: raised, earnest
    bezier((420, 452), (448, 432), (480, 432), (500, 448), 11, (255, 240, 216), 0.95)
    bezier((532, 448), (556, 430), (592, 432), (612, 452), 11, (255, 240, 216), 0.95)
    # cheeks
    ellipse(412, 566, 30, 18, (248, 140, 118), 0.85)
    ellipse(614, 566, 30, 18, (248, 140, 118), 0.85)
    # proud open smile with a little tongue
    mouth = [(512 + 42 * math.cos(math.pi * i / 24),
              570 + 34 * math.sin(math.pi * i / 24)) for i in range(25)]
    polygon(mouth, (122, 54, 50))
    ellipse(512, 596, 22, 10, (242, 128, 124))
    rrect(512, 576, 44, 12, 5, WHITE)
    polyline([(470, 570), (554, 570)], 5, (255, 240, 216), 0.9)
    # flour dusted all over the face/head: white cap smear + specks
    ellipse(612, 402, 66, 30, WHITE, 0.55, rot=0.25)
    ellipse(520, 382, 62, 26, WHITE, 0.5)
    ellipse(372, 500, 26, 52, WHITE, 0.55, rot=0.2)
    ellipse(656, 492, 24, 48, WHITE, 0.5, rot=-0.2)
    ellipse(512, 640, 90, 20, WHITE, 0.6)
    # chef hat, knocked askew to the left, dusted and drooping
    ellipse(384, 382, 72, 52, (214, 200, 178), 1, rot=-0.35)
    ellipse(332, 408, 48, 38, (214, 200, 178), 1, rot=-0.3)
    ellipse(446, 366, 52, 42, (214, 200, 178), 1, rot=-0.2)
    ellipse(380, 374, 70, 50, WHITE, 1, (236, 226, 210), rot=-0.35)
    ellipse(330, 400, 46, 36, WHITE, 1, (236, 226, 210), rot=-0.3)
    ellipse(444, 358, 50, 40, WHITE, 1, (236, 226, 210), rot=-0.2)
    rrect(392, 426, 146, 38, 15, (250, 244, 232), 1, (222, 208, 186), rot=-0.28)
    ellipse(364, 362, 38, 20, (255, 255, 255), 0.95, rot=-0.3)
    ellipse(420, 392, 30, 16, (255, 255, 255), 0.7, rot=-0.2)
    # hands gripping the board (over the board edge)
    for hx, hy in ((272, 494), (738, 426)):
        ellipse(hx, hy, 34, 30, (255, 240, 216), 1, (238, 206, 170))
        for f in range(-1, 2):
            capsule(hx + f * 18, hy - 6, hx + f * 20, hy - 34, 15, (255, 240, 216))
            ellipse(hx + f * 20, hy - 36, 9, 9, (255, 240, 216))
        ellipse(hx - 10, hy - 14, 16, 10, WHITE, 0.8)


def props_and_flour():
    # tipped flour sack, bottom left, spilling
    polygon([(96, 952), (118, 824), (216, 800), (248, 952)], (222, 196, 156), 1,
             (196, 166, 124))
    polygon([(118, 824), (216, 800), (226, 842), (128, 864)], (240, 220, 182))
    ellipse(172, 822, 44, 16, WHITE, 0.95, rot=-0.2)
    ellipse(160, 814, 26, 12, WHITE, 0.9, rot=-0.15)
    text("FLOUR", 172, 904, 3, (150, 104, 64))
    ellipse(262, 950, 74, 20, WHITE, 0.75)
    ellipse(326, 958, 48, 14, WHITE, 0.65)
    ellipse(156, 962, 88, 17, WHITE, 0.6)
    # rolling pin + eggs, bottom right
    capsule(792, 924, 928, 884, 40, (216, 168, 112))
    capsule(792, 924, 928, 884, 14, (238, 198, 146), 0.8)
    capsule(758, 934, 796, 922, 18, WOOD_D)
    capsule(924, 886, 962, 874, 18, WOOD_D)
    for ex, ey in ((838, 962), (884, 970), (862, 940)):
        ellipse(ex, ey, 24, 30, (255, 244, 226), 1, (232, 208, 176))
        ring(ex, ey, 24, 30, 4, (196, 164, 124), 0.55)
    ellipse(896, 866, 56, 11, (90, 48, 26), 0.3)
    polygon([(846, 828), (946, 828), (922, 862), (870, 862)], CORAL, 1, (196, 70, 52))
    ellipse(896, 828, 50, 13, (255, 220, 200))
    ellipse(896, 827, 38, 9, WHITE, 0.95)
    # flour cloud puffs around the robot
    for cx, cy, r, a in ((292, 648, 42, 0.32), (732, 628, 46, 0.32), (248, 548, 30, 0.3),
                         (782, 528, 32, 0.3), (352, 768, 36, 0.26), (680, 772, 38, 0.26)):
        ellipse(cx, cy, r, r * 0.72, WHITE, a)
        ellipse(cx - r * 0.4, cy + r * 0.2, r * 0.6, r * 0.45, WHITE, a)
        ellipse(cx + r * 0.45, cy + r * 0.15, r * 0.55, r * 0.42, WHITE, a)
    # deterministic flour specks in the air + on the counter
    rng = LCG(20261214)
    for _ in range(420):
        x = rng.next() * W
        y = 120 + rng.next() * 760
        r = 1.5 + rng.next() * 3.5
        d = math.hypot(x - 512, y - 560)
        if d < 470:
            ellipse(x, y, r, r, WHITE, 0.35 + rng.next() * 0.5)
    for _ in range(160):
        x = rng.next() * W
        y = 824 + rng.next() * 190
        ellipse(x, y, 2 + rng.next() * 5, 1.5 + rng.next() * 2.5, WHITE, 0.5)
    # sparkle stars of pride around the loaf
    for sx, sy, sr in ((176, 300, 22), (864, 268, 26), (820, 150, 17), (214, 168, 16),
                       (512, 150, 0)):
        if sr:
            polygon([(sx, sy - sr), (sx + sr * 0.28, sy - sr * 0.28), (sx + sr, sy),
                     (sx + sr * 0.28, sy + sr * 0.28), (sx, sy + sr),
                     (sx - sr * 0.28, sy + sr * 0.28), (sx - sr, sy),
                     (sx - sr * 0.28, sy - sr * 0.28)], (255, 206, 92), 0.95)


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(1)  # Sub filter
        row = px[y * stride:(y + 1) * stride]
        filt = bytearray(stride)
        for i in range(stride):
            left = row[i - 3] if i >= 3 else 0
            filt[i] = (row[i] - left) & 0xFF
        raw += filt

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    kitchen()
    loaf_and_board()
    robot()
    props_and_flour()
    banner()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.path.join(".", "out")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
