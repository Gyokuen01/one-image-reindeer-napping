#!/usr/bin/env python3
"""Wordless Christmas Eve gag, drawn from scratch with the standard library.

Santa's reindeer is flat on its back in the snow, one foreleg still through
its harness collar, the other strap loose with its bells spilled, head
pillowed on the gift sack, while Santa taps his boot beside the waiting
sleigh. Rendered at 2x and box-downsampled to a 1024x1024 PNG.
"""
import math
import os
import struct
import zlib

W = 1024
SS = 2
S = W * SS
buf = bytearray(S * S * 3)
TX, TY, TS = 0.0, 0.0, 1.0


def set_transform(tx, ty, ts):
    global TX, TY, TS
    TX, TY, TS = tx, ty, ts


def put_span(y, x0, x1, rgb):
    if y < 0 or y >= S:
        return
    x0 = max(0, int(x0))
    x1 = min(S - 1, int(x1))
    if x1 < x0:
        return
    start = (y * S + x0) * 3
    buf[start:start + (x1 - x0 + 1) * 3] = bytes(rgb) * (x1 - x0 + 1)


def poly(points, rgb):
    """Scanline polygon fill; points are in final-image coordinates."""
    pts = [((TX + x * TS) * SS, (TY + y * TS) * SS) for x, y in points]
    ys = [p[1] for p in pts]
    y_lo = max(0, int(math.floor(min(ys))))
    y_hi = min(S - 1, int(math.ceil(max(ys))))
    n = len(pts)
    for y in range(y_lo, y_hi + 1):
        yc = y + 0.5
        nodes = []
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= yc < y2) or (y2 <= yc < y1):
                nodes.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            put_span(y, math.ceil(nodes[i] - 0.5), math.floor(nodes[i + 1] - 0.5), rgb)


def ellipse(cx, cy, rx, ry, rgb, rot=0.0):
    """Filled ellipse, optionally rotated by rot degrees."""
    cx, cy, rx, ry = TX + cx * TS, TY + cy * TS, rx * TS, ry * TS
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    ext = math.sqrt((rx * ca) ** 2 + (ry * sa) ** 2)
    ext_y = math.sqrt((rx * sa) ** 2 + (ry * ca) ** 2)
    y_lo = max(0, int((cy - ext_y) * SS))
    y_hi = min(S - 1, int((cy + ext_y) * SS))
    for y in range(y_lo, y_hi + 1):
        dy = (y + 0.5) / SS - cy
        # Solve the rotated-ellipse quadratic for the x span on this row.
        A = (ca / rx) ** 2 + (sa / ry) ** 2
        B = 2 * dy * ca * sa * (1 / rx ** 2 - 1 / ry ** 2)
        C = (dy * sa / rx) ** 2 + (dy * ca / ry) ** 2 - 1
        disc = B * B - 4 * A * C
        if disc < 0:
            continue
        root = math.sqrt(disc)
        x0 = cx + (-B - root) / (2 * A)
        x1 = cx + (-B + root) / (2 * A)
        put_span(y, math.ceil(x0 * SS - 0.5), math.floor(x1 * SS - 0.5), rgb)


def circle(cx, cy, r, rgb):
    ellipse(cx, cy, r, r, rgb)


def capsule(x1, y1, x2, y2, width, rgb):
    """Thick round-capped line segment."""
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length * width / 2, dx / length * width / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], rgb)
    circle(x1, y1, width / 2, rgb)
    circle(x2, y2, width / 2, rgb)


def path(points, width, rgb):
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        capsule(x1, y1, x2, y2, width, rgb)


def curve(p0, p1, p2, width, rgb, steps=24):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        pts.append((x, y))
    path(pts, width, rgb)


def ring(cx, cy, r, width, rgb):
    steps = 40
    pts = [(cx + r * math.cos(2 * math.pi * i / steps),
            cy + r * math.sin(2 * math.pi * i / steps)) for i in range(steps + 1)]
    path(pts, width, rgb)


def rect(x, y, w, h, rgb):
    poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], rgb)


def star(cx, cy, r, rgb):
    capsule(cx - r, cy, cx + r, cy, r * 0.55, rgb)
    capsule(cx, cy - r, cx, cy + r, r * 0.55, rgb)
    circle(cx, cy, r * 0.42, rgb)


# Palette
INK = (38, 34, 66)
SKY_TOP = (18, 24, 64)
SKY_BOT = (54, 84, 138)
MOON = (250, 240, 205)
MOON_D = (232, 216, 170)
ROOF = (34, 44, 84)
ROOF_D = (26, 34, 68)
WINDOW = (255, 196, 92)
SNOW = (240, 246, 255)
SNOW_SH = (196, 214, 242)
SNOW_D = (168, 192, 230)
PINE = (24, 78, 66)
PINE_D = (16, 58, 52)
RED = (196, 40, 48)
RED_D = (146, 28, 40)
RED_L = (224, 72, 72)
GOLD = (244, 184, 64)
GOLD_D = (196, 138, 36)
CREAM = (252, 244, 226)
BROWN = (146, 96, 62)
BROWN_D = (108, 66, 42)
BROWN_L = (178, 126, 84)
TAN = (222, 182, 138)
ANTLER = (196, 154, 104)
PINK = (244, 150, 160)
SKIN = (248, 196, 160)
GREEN = (46, 140, 84)
TEAL = (40, 140, 150)
PURPLE = (122, 84, 168)
BLACK = (34, 30, 44)


def sky():
    for y in range(S):
        t = y / S
        rgb = tuple(int(SKY_TOP[i] + (SKY_BOT[i] - SKY_TOP[i]) * t) for i in range(3))
        put_span(y, 0, S - 1, rgb)
    seed = 1234567
    for _ in range(150):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % 1024
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = seed % 560
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        r = 1.4 + (seed % 20) / 10
        circle(x, y, r, (226, 236, 255))
    for x, y, r in [(330, 120, 7), (520, 80, 6), (760, 150, 8), (920, 90, 6), (640, 260, 5)]:
        star(x, y, r, (255, 246, 214))
    # Moon with a soft halo, top left.
    circle(148, 148, 118, (70, 92, 150))
    circle(148, 148, 100, (96, 118, 172))
    circle(148, 148, 84, MOON)
    circle(118, 122, 15, MOON_D)
    circle(176, 176, 11, MOON_D)
    circle(162, 108, 8, MOON_D)
    circle(112, 182, 7, MOON_D)


def rooftops():
    houses = [
        (-40, 560, 300, 190, ROOF), (210, 600, 260, 150, ROOF_D),
        (760, 580, 320, 170, ROOF), (540, 620, 240, 130, ROOF_D),
    ]
    for x, y, w, h, col in houses:
        rect(x, y, w, h, col)
        poly([(x - 18, y + 6), (x + w / 2, y - 92), (x + w + 18, y + 6)], ROOF_D)
        path([(x - 18, y + 6), (x + w / 2, y - 92), (x + w + 18, y + 6)], 13, SNOW)
        rect(x + w * 0.68, y - 96, 34, 74, ROOF_D)
        rect(x + w * 0.68 - 4, y - 104, 42, 14, SNOW)
        for wx, wy in [(0.18, 0.34), (0.52, 0.34), (0.34, 0.66), (0.72, 0.66)]:
            rect(x + w * wx, y + h * wy, 30, 40, WINDOW)
            rect(x + w * wx + 13, y + h * wy, 4, 40, ROOF_D)
            rect(x + w * wx, y + h * wy + 18, 30, 4, ROOF_D)
    # String of warm bulbs sagging between two chimneys.
    pts = []
    for i in range(31):
        t = i / 30
        pts.append((300 + 430 * t, 520 + 46 * math.sin(math.pi * t)))
    path(pts, 3, INK)
    bulb_cols = [RED_L, GOLD, TEAL, PINK, GREEN]
    for i in range(1, 15):
        t = i / 15
        x = 300 + 430 * t
        y = 520 + 46 * math.sin(math.pi * t)
        circle(x, y + 9, 7, bulb_cols[i % 5])
        circle(x - 2, y + 6, 2.4, CREAM)


def pine(x, base, h, col):
    rect(x - 9, base - 34, 18, 40, BROWN_D)
    for i, (w_frac, y_frac) in enumerate([(0.52, 0.0), (0.42, 0.3), (0.3, 0.58)]):
        w = h * w_frac
        yb = base - h * y_frac
        poly([(x - w, yb), (x + w, yb), (x, yb - h * 0.52)], col if i % 2 == 0 else PINE_D)
        path([(x - w * 0.72, yb - h * 0.13), (x, yb - h * 0.5), (x + w * 0.72, yb - h * 0.13)], 8, SNOW)
    star(x, base - h * 1.12, 11, GOLD)
    for dx, dy, col2 in [(-0.2, 0.24, RED_L), (0.16, 0.4, GOLD), (-0.1, 0.62, TEAL), (0.08, 0.78, PINK)]:
        circle(x + h * dx, base - h * dy, 7, col2)


def ground():
    poly([(-20, 730), (240, 690), (560, 716), (820, 692), (1044, 724),
          (1044, 1044), (-20, 1044)], SNOW)
    poly([(-20, 900), (300, 862), (640, 896), (1044, 868), (1044, 1044), (-20, 1044)], SNOW_SH)
    ellipse(512, 1010, 620, 120, SNOW)
    for x, y, rx in [(140, 880, 90), (880, 920, 120), (620, 830, 70), (330, 950, 110)]:
        ellipse(x, y, rx, rx * 0.16, SNOW_D)
    seed = 987654
    for _ in range(90):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % 1024
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = 720 + seed % 290
        circle(x, y, 2.2, (255, 255, 255))


def gift(x, y, w, h, col, ribbon):
    rect(x, y, w, h, col)
    rect(x + w / 2 - 7, y, 14, h, ribbon)
    rect(x, y + h / 2 - 6, w, 12, ribbon)
    ellipse(x + w / 2 - 16, y - 8, 17, 10, ribbon, rot=-24)
    ellipse(x + w / 2 + 16, y - 8, 17, 10, ribbon, rot=24)
    circle(x + w / 2, y - 6, 8, ribbon)


def sleigh():
    # Waiting sleigh, back right: runners first, then the loaded body.
    curve((618, 742), (800, 772), (972, 726), 15, GOLD_D)
    curve((972, 726), (1002, 706), (986, 672), 15, GOLD_D)
    curve((618, 742), (586, 730), (592, 700), 13, GOLD_D)
    capsule(676, 736, 692, 668, 13, GOLD_D)
    capsule(884, 734, 872, 664, 13, GOLD_D)
    # Gift pile and sack behind the body rim.
    ellipse(884, 520, 86, 96, GREEN)
    ellipse(884, 520, 86, 96, GREEN)
    path([(828, 470), (884, 442), (940, 470)], 16, GREEN)
    ellipse(884, 446, 34, 22, (36, 112, 68))
    gift(742, 512, 104, 88, TEAL, GOLD)
    gift(806, 452, 92, 76, PURPLE, PINK)
    gift(690, 560, 84, 70, GOLD, RED)
    # Body: a big curved red hull with a rolled front.
    poly([(640, 600), (700, 664), (800, 692), (920, 676), (976, 612),
          (962, 556), (880, 596), (740, 596), (664, 556)], RED)
    poly([(640, 600), (700, 664), (800, 692), (920, 676), (976, 612),
          (966, 640), (900, 700), (760, 716), (676, 676), (632, 622)], RED_D)
    curve((664, 556), (800, 612), (962, 556), 20, GOLD)
    circle(962, 556, 27, RED_L)
    ring(962, 556, 27, 9, GOLD)
    circle(664, 566, 20, RED_L)
    for x in (716, 790, 864, 928):
        star(x, 640, 13, GOLD)


def harness_straps():
    # One trace still taut from sleigh to the collar the foreleg is through.
    curve((660, 612), (540, 600), (430, 648), 13, RED_D)
    curve((660, 612), (540, 600), (430, 648), 6, RED_L)
    # The other strap has given up: it droops off the belly into the snow.
    curve((470, 742), (520, 846), (612, 884), 13, RED_D)
    curve((470, 742), (520, 846), (612, 884), 6, RED_L)
    # Spilled bells where the loose strap lands.
    for x, y, r in [(620, 888, 17), (574, 902, 14), (664, 906, 13), (528, 884, 11)]:
        circle(x, y, r, GOLD)
        capsule(x - r * 0.6, y + r * 0.25, x + r * 0.6, y + r * 0.25, 4, GOLD_D)
        circle(x, y - r * 0.45, r * 0.3, GOLD_D)
    # The unbuckled buckle, hanging open at the end of the loose strap.
    ring(622, 868, 20, 8, GOLD)
    capsule(622, 868, 640, 850, 6, GOLD_D)


def reindeer():
    # Soft shadow the sprawl melts into.
    ellipse(386, 856, 268, 44, SNOW_D)
    # Tail poking out behind, cream underside up.
    ellipse(596, 742, 42, 26, BROWN, rot=-32)
    ellipse(604, 734, 30, 17, CREAM, rot=-32)
    # Far-side legs first (darker), kicked up and bent at the knee.
    capsule(500, 690, 548, 548, 44, BROWN_D)
    capsule(548, 548, 506, 462, 36, BROWN_D)
    ellipse(498, 448, 30, 20, BLACK, rot=-18)
    capsule(300, 686, 252, 556, 42, BROWN_D)
    capsule(252, 556, 306, 478, 34, BROWN_D)
    ellipse(316, 464, 28, 19, BLACK, rot=22)
    # Body flat on its back, belly to the moon.
    ellipse(400, 742, 238, 116, BROWN, rot=-6)
    ellipse(388, 724, 188, 86, BROWN_L, rot=-6)
    ellipse(376, 714, 128, 54, TAN, rot=-6)
    ellipse(362, 708, 74, 30, CREAM, rot=-6)
    curve((286, 762), (400, 806), (516, 756), 10, BROWN_D)
    # Near legs: hind leg straight up with a lazy flop, foreleg through collar.
    capsule(528, 716, 596, 574, 48, BROWN)
    capsule(596, 574, 560, 474, 38, BROWN)
    ellipse(552, 458, 32, 21, BLACK, rot=-24)
    capsule(268, 716, 196, 600, 46, BROWN)
    capsule(196, 600, 238, 506, 36, BROWN)
    ellipse(248, 492, 30, 20, BLACK, rot=26)
    # Snow kicked onto the belly and one hoof.
    circle(452, 668, 17, SNOW)
    circle(478, 680, 12, SNOW)
    circle(552, 440, 13, SNOW)
    # Collar still on the near foreleg: red band, gold bells, one bell mid-fall.
    ring(214, 576, 40, 17, RED)
    ring(214, 576, 40, 7, RED_L)
    for ang in (35, 80, 125, 170):
        x = 214 + 46 * math.cos(math.radians(ang))
        y = 576 + 46 * math.sin(math.radians(ang))
        circle(x, y, 13, GOLD)
        capsule(x - 7, y + 3, x + 7, y + 3, 4, GOLD_D)
    circle(288, 640, 12, GOLD)
    capsule(281, 643, 295, 643, 4, GOLD_D)
    curve((262, 612), (276, 622), (284, 632), 4, SNOW_D)
    # Half-on chest strap: buckled on one side, flapping open on the other.
    curve((300, 660), (392, 622), (486, 656), 17, RED)
    curve((300, 660), (392, 622), (486, 656), 7, RED_L)
    ring(492, 660, 17, 7, GOLD)
    capsule(486, 656, 540, 700, 15, RED)
    for x, y in [(352, 640), (412, 632)]:
        circle(x, y, 12, GOLD)
        capsule(x - 6, y + 3, x + 6, y + 3, 4, GOLD_D)
    # Gift sack used as a pillow under the head.
    ellipse(168, 806, 104, 62, GREEN)
    ellipse(168, 792, 88, 48, (58, 158, 96))
    gift(96, 748, 62, 52, RED, GOLD)
    gift(196, 760, 54, 46, PURPLE, GOLD)
    # Neck flopped sideways onto the sack.
    capsule(268, 742, 196, 776, 74, BROWN)
    ellipse(216, 772, 52, 34, TAN, rot=18)
    # Antlers sprawled in the snow, tines up.
    path([(150, 700), (104, 620), (78, 540)], 17, ANTLER)
    path([(118, 648), (66, 612)], 13, ANTLER)
    path([(92, 584), (44, 566)], 12, ANTLER)
    path([(78, 540), (52, 486)], 12, ANTLER)
    path([(78, 540), (112, 492)], 12, ANTLER)
    path([(196, 692), (196, 600), (224, 528)], 17, ANTLER)
    path([(198, 628), (146, 592)], 13, ANTLER)
    path([(210, 568), (160, 540)], 12, ANTLER)
    path([(224, 528), (206, 470)], 12, ANTLER)
    path([(224, 528), (266, 482)], 12, ANTLER)
    circle(78, 536, 12, SNOW)
    circle(224, 524, 12, SNOW)
    # Ear flopped over one eye's side of the head.
    ellipse(238, 724, 40, 20, BROWN_D, rot=38)
    ellipse(238, 724, 26, 11, PINK, rot=38)
    # Head, muzzle pointing at the viewer-left, utterly out cold.
    ellipse(168, 756, 92, 72, BROWN, rot=14)
    ellipse(118, 786, 58, 44, TAN, rot=14)
    ellipse(84, 800, 34, 27, CREAM, rot=14)
    circle(62, 792, 21, RED_L)          # the famous nose, dimmed to a night-light
    circle(55, 784, 7, (255, 190, 190))
    circle(62, 792, 30, (255, 120, 120)) if False else None
    # Closed eye: a happy downward arc with lashes.
    curve((150, 736), (176, 752), (204, 734), 8, INK)
    capsule(162, 746, 156, 758, 5, INK)
    capsule(188, 746, 192, 758, 5, INK)
    # Raised, blissful brow.
    curve((146, 712), (176, 700), (206, 710), 7, BROWN_D)
    # Open snoring mouth, tongue lolling onto the sack.
    ellipse(112, 824, 26, 17, (120, 52, 60), rot=16)
    ellipse(104, 842, 17, 24, PINK, rot=24)
    ellipse(100, 850, 9, 14, (250, 178, 188), rot=24)
    circle(196, 786, 17, PINK)          # blush
    # Breath puffs drifting up from the nose (no letters, just weather).
    for x, y, r in [(36, 748, 10), (48, 712, 14), (72, 672, 18), (108, 634, 22)]:
        circle(x, y, r, (214, 230, 252))
        circle(x - r * 0.3, y - r * 0.3, r * 0.45, SNOW)
    # Half-eaten carrot, dropped mid-snack.
    poly([(286, 884), (352, 862), (296, 906)], (240, 128, 48))
    capsule(292, 890, 268, 868, 8, GREEN)
    capsule(296, 894, 276, 906, 8, GREEN)
    circle(344, 866, 10, SNOW_SH)


def santa():
    # Standing over the sprawl, boot tapping, lantern held out at the culprit.
    ellipse(646, 884, 104, 24, SNOW_D)
    # Legs: one planted, one toe-tapping with motion arcs.
    capsule(624, 742, 612, 842, 46, RED_D)
    capsule(676, 742, 716, 820, 46, RED_D)
    ellipse(604, 862, 42, 20, BLACK)                       # planted boot
    rect(578, 838, 52, 26, BLACK)
    ellipse(738, 838, 44, 20, BLACK, rot=-16)              # tapping boot, toe down
    rect(696, 806, 50, 26, BLACK)
    for r in (34, 52):
        pts = [(768 + r * math.cos(math.radians(a)), 826 + r * math.sin(math.radians(a)))
               for a in range(-58, 44, 8)]
        path(pts, 6, GOLD)
    # Coat: big round belly, white trim, belt with a gold buckle.
    ellipse(648, 646, 104, 128, RED)
    ellipse(648, 668, 88, 104, RED_L)
    rect(636, 548, 24, 196, CREAM)
    rect(552, 668, 192, 40, BLACK)
    rect(622, 662, 52, 52, GOLD)
    rect(634, 674, 28, 28, BLACK)
    path([(566, 756), (648, 784), (730, 756)], 20, CREAM)
    circle(648, 560, 13, GOLD)
    circle(648, 606, 13, GOLD)
    # Arm on hip (the universal sign for "really?").
    capsule(566, 596, 512, 664, 42, RED)
    capsule(512, 664, 566, 706, 38, RED)
    circle(574, 708, 22, SKIN)
    # Other arm holds the lantern out over the reindeer.
    capsule(724, 590, 788, 640, 42, RED)
    circle(796, 646, 21, SKIN)
    capsule(796, 646, 796, 676, 7, GOLD_D)
    circle(796, 716, 46, (255, 220, 140))
    rect(772, 682, 48, 64, GOLD_D)
    rect(781, 692, 30, 44, WINDOW)
    poly([(764, 684), (828, 684), (796, 654)], RED_D)
    circle(796, 714, 11, (255, 244, 200))
    # Head: beard first, then face, then the hat flopped sideways.
    ellipse(648, 492, 84, 96, CREAM)
    ellipse(648, 522, 66, 74, (255, 252, 246))
    circle(648, 448, 58, SKIN)
    ellipse(648, 506, 44, 34, CREAM)                       # moustache mass
    circle(648, 478, 16, (240, 150, 140))                  # nose
    circle(622, 448, 7, INK)                               # eyes cast down-left
    circle(668, 448, 7, INK)
    circle(620, 450, 7, INK)
    circle(666, 450, 7, INK)
    curve((602, 428), (622, 420), (640, 428), 9, CREAM)    # one brow up...
    curve((656, 434), (674, 430), (690, 436), 9, CREAM)    # ...one brow flat
    circle(598, 476, 14, PINK)
    circle(698, 476, 14, PINK)
    # Hat with the pom-pom drooping toward the reindeer.
    poly([(592, 424), (704, 424), (668, 330), (596, 356)], RED)
    curve((668, 330), (604, 322), (548, 372), 34, RED)
    rect(586, 408, 124, 34, CREAM)
    circle(540, 382, 26, CREAM)
    circle(532, 374, 10, SNOW)


def foreground():
    ellipse(120, 1006, 260, 74, SNOW)
    ellipse(930, 1014, 240, 70, SNOW)
    # Boot prints marching in, stopping dead at the sprawl.
    for x, y, rot in [(880, 946, -18), (812, 922, 14), (748, 946, -14), (690, 918, 12)]:
        ellipse(x, y, 26, 13, SNOW_D, rot=rot)
    # A dropped mitten and a candy cane stuck in the snow like a flag.
    ellipse(452, 930, 26, 34, RED, rot=20)
    ellipse(478, 916, 14, 20, RED, rot=44)
    rect(430, 952, 44, 16, CREAM)
    path([(936, 962), (936, 894)], 15, CREAM)
    curve((936, 894), (936, 858), (968, 858), 15, CREAM)
    for y in (942, 916):
        capsule(928, y, 944, y - 12, 9, RED)
    capsule(944, 872, 960, 862, 9, RED)


def render():
    sky()
    rooftops()
    pine(64, 760, 300, PINE)
    pine(958, 748, 260, PINE)
    ground()
    set_transform(64, 6, 0.9)
    sleigh()
    set_transform(0, 0, 1.0)
    reindeer()
    harness_straps()
    set_transform(168, 176, 0.8)
    santa()
    set_transform(0, 0, 1.0)
    foreground()


def write_png(path):
    raw = bytearray()
    for y in range(W):
        raw.append(0)
        row0 = (2 * y) * S * 3
        row1 = (2 * y + 1) * S * 3
        for x in range(W):
            i = row0 + 2 * x * 3
            j = row1 + 2 * x * 3
            for c in range(3):
                raw.append((buf[i + c] + buf[i + 3 + c] + buf[j + c] + buf[j + 3 + c]) // 4)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)


if __name__ == "__main__":
    render()
    write_png("/output/entry.png")
