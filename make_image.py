#!/usr/bin/env python3
"""Draw a cute kitten peeking out of a cardboard box, entirely in code.

Standard library only. Renders at 2x supersampling (2048x2048) with
filled-shape primitives, gradients and soft shading, then box-downsamples
to a 1024x1024 PNG written with a hand-rolled PNG encoder (zlib/struct).
Deterministic: all pseudo-random fur strokes use a fixed seed.
"""
import math
import random
import struct
import zlib

S = 2                      # supersampling factor
W = H = 1024 * S
rng = random.Random(20261206)

# RGB float canvas
px = bytearray(W * H * 3)


def clamp(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


def blend(x, y, r, g, b, a=1.0):
    if x < 0 or y < 0 or x >= W or y >= H or a <= 0:
        return
    i = (y * W + x) * 3
    if a >= 1.0:
        px[i] = clamp(r); px[i + 1] = clamp(g); px[i + 2] = clamp(b)
    else:
        px[i] = clamp(px[i] * (1 - a) + r * a)
        px[i + 1] = clamp(px[i + 1] * (1 - a) + g * a)
        px[i + 2] = clamp(px[i + 2] * (1 - a) + b * a)


def lerp(c1, c2, t):
    return (c1[0] + (c2[0] - c1[0]) * t,
            c1[1] + (c2[1] - c1[1]) * t,
            c1[2] + (c2[2] - c1[2]) * t)


def ellipse(cx, cy, rx, ry, color, alpha=1.0, shade=None):
    """Filled ellipse. shade: optional fn(nx, ny) -> multiplier, nx/ny in -1..1."""
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    x0, x1 = int(cx - rx - 1), int(cx + rx + 2)
    y0, y1 = int(cy - ry - 1), int(cy + ry + 2)
    for y in range(max(0, y0), min(H, y1)):
        ny = (y - cy) / ry
        for x in range(max(0, x0), min(W, x1)):
            nx = (x - cx) / rx
            d = nx * nx + ny * ny
            if d <= 1.0:
                m = shade(nx, ny) if shade else 1.0
                blend(x, y, color[0] * m, color[1] * m, color[2] * m, alpha)


def circle(cx, cy, r, color, alpha=1.0, shade=None):
    ellipse(cx, cy, r, r, color, alpha, shade)


def soft_ellipse(cx, cy, rx, ry, color, alpha=0.5, power=1.6):
    """Ellipse with radial falloff, for blush, glows and shadows."""
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    x0, x1 = int(cx - rx - 1), int(cx + rx + 2)
    y0, y1 = int(cy - ry - 1), int(cy + ry + 2)
    for y in range(max(0, y0), min(H, y1)):
        ny = (y - cy) / ry
        for x in range(max(0, x0), min(W, x1)):
            nx = (x - cx) / rx
            d = nx * nx + ny * ny
            if d < 1.0:
                a = alpha * (1.0 - d) ** power
                blend(x, y, color[0], color[1], color[2], a)


def polygon(points, color, alpha=1.0, shade=None):
    """Filled polygon (even-odd scanline). shade: fn(x1024, y1024) -> multiplier."""
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    y0, y1 = max(0, int(min(ys))), min(H - 1, int(max(ys)) + 1)
    n = len(pts)
    for y in range(y0, y1 + 1):
        nodes = []
        for i in range(n):
            x1, y1p = pts[i]
            x2, y2p = pts[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                nodes.append(x1 + (y - y1p) / (y2p - y1p) * (x2 - x1))
        nodes.sort()
        for k in range(0, len(nodes) - 1, 2):
            xa, xb = int(nodes[k]), int(nodes[k + 1]) + 1
            for x in range(max(0, xa), min(W, xb)):
                m = shade(x / S, y / S) if shade else 1.0
                blend(x, y, color[0] * m, color[1] * m, color[2] * m, alpha)


def rounded_rect(x0, y0, x1, y1, r, color, shade=None):
    """Rounded rectangle; shade fn(x1024,y1024)->multiplier."""
    X0, Y0, X1, Y1, R = x0 * S, y0 * S, x1 * S, y1 * S, r * S
    for y in range(max(0, int(Y0)), min(H, int(Y1) + 1)):
        for x in range(max(0, int(X0)), min(W, int(X1) + 1)):
            dx = max(X0 + R - x, 0, x - (X1 - R))
            dy = max(Y0 + R - y, 0, y - (Y1 - R))
            if dx * dx + dy * dy <= R * R:
                m = shade(x / S, y / S) if shade else 1.0
                blend(x, y, color[0] * m, color[1] * m, color[2] * m)


def thick_line(x0, y0, x1, y1, width, color, alpha=1.0):
    """Capsule stroke between two points (1024-space)."""
    x0, y0, x1, y1, w = x0 * S, y0 * S, x1 * S, y1 * S, width * S / 2
    xa, xb = int(min(x0, x1) - w - 1), int(max(x0, x1) + w + 2)
    ya, yb = int(min(y0, y1) - w - 1), int(max(y0, y1) + w + 2)
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy or 1.0
    for y in range(max(0, ya), min(H, yb)):
        for x in range(max(0, xa), min(W, xb)):
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / L2))
            ex, ey = x0 + t * dx - x, y0 + t * dy - y
            if ex * ex + ey * ey <= w * w:
                blend(x, y, color[0], color[1], color[2], alpha)


def arc(cx, cy, rx, ry, a0, a1, width, color, alpha=1.0, steps=40):
    """Elliptical arc stroke, angles in degrees."""
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            thick_line(prev[0], prev[1], p[0], p[1], width, color, alpha)
        prev = p


def curve(points, width, color, alpha=1.0):
    """Catmull-Rom-ish smooth stroke through points."""
    pts = points
    for i in range(len(pts) - 1):
        p0 = pts[max(0, i - 1)]; p1 = pts[i]; p2 = pts[i + 1]
        p3 = pts[min(len(pts) - 1, i + 2)]
        prev = None
        for k in range(21):
            t = k / 20
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                       (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t * t +
                       (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t * t * t)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                       (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t * t +
                       (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t * t * t)
            if prev:
                thick_line(prev[0], prev[1], x, y, width, color, alpha)
            prev = (x, y)


def heart(cx, cy, size, color, alpha=1.0):
    circle(cx - size * 0.42, cy - size * 0.18, size * 0.46, color, alpha)
    circle(cx + size * 0.42, cy - size * 0.18, size * 0.46, color, alpha)
    polygon([(cx - size * 0.85, cy - size * 0.05), (cx + size * 0.85, cy - size * 0.05),
             (cx, cy + size * 0.95)], color, alpha)


# ---------------------------------------------------------------- palette
CREAM = (255, 243, 226)
CREAM_D = (243, 222, 190)
GINGER = (242, 156, 74)
GINGER_D = (214, 116, 44)
PINK = (249, 168, 175)
PINK_D = (235, 110, 125)
DARK = (52, 36, 28)
CARD = (201, 139, 75)
CARD_D = (166, 106, 52)
CARD_L = (222, 168, 105)
TEAL = (72, 170, 165)
TEAL_D = (46, 128, 125)

# ---------------------------------------------------------------- background
top = (255, 236, 214)
bot = (255, 198, 158)
for y in range(H):
    t = y / H
    c = lerp(top, bot, t)
    row = bytes([clamp(c[0]), clamp(c[1]), clamp(c[2])]) * W
    px[y * W * 3:(y + 1) * W * 3] = row
# warm glow behind the kitten
soft_ellipse(512, 420, 480, 440, (255, 250, 235), alpha=0.55, power=1.2)
# bokeh dots
for (bx, by, br, ba) in [(120, 130, 46, .35), (880, 110, 60, .3), (940, 330, 34, .35),
                          (90, 380, 30, .3), (200, 90, 22, .4), (800, 220, 24, .35),
                          (60, 620, 40, .22), (960, 620, 44, .22)]:
    soft_ellipse(bx, by, br, br, (255, 255, 250), alpha=ba, power=1.4)
# floor
soft_ellipse(512, 905, 430, 70, (214, 140, 92), alpha=0.55, power=1.5)
soft_ellipse(512, 895, 330, 46, (180, 108, 66), alpha=0.5, power=1.5)

# ---------------------------------------------------------------- tail (behind box, left)
curve([(300, 700), (215, 660), (185, 560), (215, 470), (265, 430)], 46, GINGER)
curve([(300, 700), (215, 660), (185, 560), (215, 470), (265, 430)], 30, (250, 175, 100))
for (tx, ty, ta) in [(212, 600, -30), (200, 530, -10), (222, 472, 25)]:
    arc(tx, ty, 24, 24, ta, ta + 120, 8, GINGER_D, alpha=0.45)

# ---------------------------------------------------------------- ears (behind head)
# Wide, short kitten ears in absolute coordinates; the head drawn later
# covers their bases so only the tips rise above the head silhouette.
# Left ear upright, right ear flopped sideways for character.
polygon([(268, 392), (292, 290), (322, 222), (340, 208), (362, 226),
         (398, 300), (448, 360)], GINGER)
polygon([(302, 368), (316, 292), (336, 246), (352, 258), (376, 316),
         (398, 352)], PINK)
polygon([(576, 362), (620, 290), (668, 240), (706, 238), (736, 272),
         (748, 330), (756, 392)], GINGER)
polygon([(612, 348), (644, 292), (676, 262), (700, 264), (718, 296),
         (724, 344)], PINK)
# soft shading along the inner edges of the ears
thick_line(300, 340, 322, 250, 6, GINGER_D, alpha=0.35)
thick_line(724, 330, 700, 268, 6, GINGER_D, alpha=0.35)

# ---------------------------------------------------------------- chest (behind box front)
ellipse(512, 640, 215, 175, CREAM, shade=lambda nx, ny: 1.0 - 0.10 * max(0, ny))
ellipse(512, 610, 150, 120, (255, 250, 240))

# ---------------------------------------------------------------- head
def head_shade(nx, ny):
    # light from upper-left, gentle falloff to lower right
    return 1.03 - 0.10 * max(0.0, (nx * 0.6 + ny * 0.8) / 1.4) - 0.04 * max(0.0, ny)

soft_ellipse(512, 458, 252, 232, (226, 152, 100), alpha=0.5, power=1.3)
ellipse(512, 432, 228, 208, CREAM, shade=head_shade)
# ginger patch flowing into the right ear: overlapping blobs with a
# scalloped lower edge so the boundary reads as fur, not a pasted shape
for (gx, gy, grx, gry) in [(640, 292, 84, 54), (600, 308, 54, 40), (684, 280, 56, 42),
                            (712, 298, 40, 34)]:
    ellipse(gx, gy, grx, gry, GINGER, shade=head_shade)
# redraw the floppy right ear whole over the patch so it reads as an ear
polygon([(600, 330), (640, 268), (682, 240), (714, 242), (738, 276),
         (746, 330), (730, 352), (668, 344), (620, 348)], GINGER)
polygon([(662, 300), (686, 262), (704, 264), (718, 290), (704, 306),
         (678, 306)], PINK)
curve([(714, 244), (738, 278), (744, 328)], 5, GINGER_D, alpha=0.35)
# kitten tuft on top of the head
for (tx, th) in [(492, 26), (512, 34), (532, 26)]:
    polygon([(tx - 11, 238), (tx + 2, 238 - th), (tx + 12, 238)], CREAM)
# cheek fluff tufts
for sgn in (-1, 1):
    for k in range(4):
        fx = 512 + sgn * (205 + k * 7)
        fy = 500 + k * 26
        polygon([(fx - 14 * sgn, fy - 12), (fx + 26 * sgn, fy + 4), (fx - 12 * sgn, fy + 20)], CREAM)
# forehead tabby marks: short, soft strokes below the top of the head
for (sx, ex) in [(472, 478), (512, 512), (552, 546)]:
    curve([(sx, 270), ((sx + ex) / 2, 284), (ex, 298)], 8, GINGER_D, alpha=0.32)
# ginger patch stripes, low on the patch clear of the redrawn ear
for (sx, sy) in [(612, 296), (640, 306)]:
    curve([(sx, sy), (sx + 4, sy + 14), (sx + 2, sy + 26)], 7, GINGER_D, alpha=0.45)
# fur texture strokes on head, kept near the rim
for _ in range(200):
    a = rng.uniform(0, 2 * math.pi)
    rr = rng.uniform(0.82, 0.99)
    x = 512 + 228 * rr * math.cos(a)
    y = 432 + 208 * rr * math.sin(a)
    if y > 545:
        continue
    ln = rng.uniform(7, 14)
    dx = math.cos(a) * ln
    dy = math.sin(a) * ln + 3
    col = CREAM_D if x < 560 else (235, 140, 70)
    thick_line(x, y, x + dx, y + dy, 2.6, col, alpha=0.22)

# muzzle light patch
ellipse(512, 532, 105, 66, (255, 250, 242), alpha=0.9)

# ---------------------------------------------------------------- eyes
def eye(cx, cy):
    ellipse(cx, cy, 50, 57, (255, 255, 255))
    ellipse(cx, cy, 46, 53, (94, 58, 32))                    # iris rim
    ellipse(cx, cy + 2, 39, 47, (46, 28, 18))                # pupil depth
    ellipse(cx, cy - 6, 22, 28, (20, 12, 8))
    circle(cx - 14, cy - 19, 14, (255, 255, 255))             # big sparkle
    circle(cx + 13, cy + 17, 6.5, (255, 246, 220))            # small sparkle
    arc(cx, cy - 4, 50, 57, 190, 350, 7.5, DARK, alpha=0.85)  # upper lash line
    arc(cx, cy, 50, 57, 30, 150, 3.5, (150, 110, 80), alpha=0.5)

eye(425, 452)
eye(599, 452)
# one short eyelash flick at each outer corner
for sgn, ex in [(-1, 425), (1, 599)]:
    thick_line(ex + sgn * 46, 424, ex + sgn * 60, 414, 5, DARK, alpha=0.8)
# brows: tiny raised arcs, curious look
arc(425, 385, 34, 16, 200, 340, 5, (180, 120, 70), alpha=0.6)
arc(599, 385, 34, 16, 200, 340, 5, (180, 120, 70), alpha=0.6)

# ---------------------------------------------------------------- nose, mouth, tongue
polygon([(494, 510), (530, 510), (512, 534)], PINK_D)
ellipse(512, 511, 18, 6.5, PINK_D)
circle(503, 516, 3.5, (255, 205, 210))
arc(496, 536, 17, 13, 15, 165, 5, DARK, alpha=0.8)
arc(528, 536, 17, 13, 15, 165, 5, DARK, alpha=0.8)
# tiny tongue peeking
ellipse(512, 558, 17, 13, (250, 150, 160))
thick_line(512, 548, 512, 566, 3, PINK_D, alpha=0.7)

# blush
soft_ellipse(348, 522, 56, 32, PINK, alpha=0.6)
soft_ellipse(676, 522, 56, 32, PINK, alpha=0.6)

# ---------------------------------------------------------------- box back flaps
polygon([(242, 612), (168, 528), (332, 502), (356, 598)], CARD_L,
         shade=lambda x, y: 0.94 + 0.10 * (y - 500) / 112)
polygon([(782, 612), (858, 524), (696, 500), (670, 598)], CARD_L,
         shade=lambda x, y: 0.94 + 0.10 * (y - 500) / 112)
thick_line(242, 612, 356, 598, 5, CARD_D, alpha=0.6)
thick_line(782, 612, 670, 598, 5, CARD_D, alpha=0.6)

# whiskers, drawn over the flaps so they stay readable
for sgn in (-1, 1):
    for (dy, ln, lift) in [(-15, 128, -16), (1, 144, 0), (17, 126, 15)]:
        x0 = 512 + sgn * 72
        curve([(x0, 520 + dy), (x0 + sgn * ln * 0.55, 520 + dy + lift * 0.5),
               (x0 + sgn * ln, 520 + dy + lift)], 3.6, (196, 162, 138), alpha=0.9)

# shadow of chin on box top edge
soft_ellipse(512, 610, 190, 30, (150, 95, 50), alpha=0.35)

# ---------------------------------------------------------------- box front
rounded_rect(232, 598, 792, 884, 18, CARD,
             shade=lambda x, y: 1.04 - 0.16 * (y - 598) / 286 - 0.05 * abs(x - 512) / 280)
# top rim highlight + inner shadow
rounded_rect(232, 598, 792, 626, 14, CARD_L)
thick_line(250, 626, 774, 626, 4, CARD_D, alpha=0.55)
# tape stripe
polygon([(472, 598), (552, 598), (546, 884), (478, 884)], (232, 198, 145), alpha=0.85)
thick_line(472, 598, 478, 884, 3, CARD_D, alpha=0.35)
thick_line(552, 598, 546, 884, 3, CARD_D, alpha=0.35)
# cardboard texture: faint horizontal lines + speckles
for yy in range(650, 870, 26):
    thick_line(252, yy, 772, yy + rng.uniform(-3, 3), 2, CARD_D, alpha=0.12)
for _ in range(160):
    x = rng.uniform(250, 775); y = rng.uniform(615, 870)
    thick_line(x, y, x + rng.uniform(4, 12), y, 2, CARD_D, alpha=0.10)
# paw-print stamp on box
for (pxx, pyy, pr) in [(330, 745, 17), (308, 722, 9), (330, 714, 9), (352, 722, 9)]:
    circle(pxx, pyy, pr, (150, 92, 46), alpha=0.55)
heart(682, 738, 26, (176, 96, 60), alpha=0.6)
# box side shading edges
thick_line(240, 615, 240, 868, 6, CARD_D, alpha=0.35)
thick_line(784, 615, 784, 868, 6, CARD_D, alpha=0.35)

# ---------------------------------------------------------------- paw draped over box edge
soft_ellipse(392, 640, 70, 22, (150, 95, 50), alpha=0.35)
ellipse(392, 628, 58, 66, CREAM, shade=lambda nx, ny: 1.02 - 0.08 * max(0, ny))
ellipse(392, 612, 58, 40, CREAM)
# toe beans
ellipse(392, 662, 20, 15, PINK)
for (tx, ty) in [(362, 640), (392, 632), (422, 640)]:
    circle(tx, ty, 9, PINK)
for tx in (368, 392, 416):
    thick_line(tx, 596, tx, 612, 3.5, CREAM_D, alpha=0.8)
# second paw peeking at right edge
ellipse(648, 618, 44, 34, CREAM, shade=lambda nx, ny: 1.0 - 0.06 * max(0, ny))
for tx in (630, 648, 666):
    thick_line(tx, 600, tx, 612, 3, CREAM_D, alpha=0.8)

# ---------------------------------------------------------------- yarn ball
soft_ellipse(838, 884, 86, 20, (180, 108, 66), alpha=0.5)
circle(838, 822, 72, TEAL, shade=lambda nx, ny: 1.06 - 0.18 * max(0.0, (nx * .5 + ny * .8)))
for (a0, a1, rr) in [(200, 340, 62), (160, 300, 48), (240, 20, 55), (120, 260, 36), (280, 60, 66)]:
    arc(838, 822, rr, rr * 0.82, a0, a1, 7, TEAL_D, alpha=0.75)
for (a0, a1, rr) in [(210, 320, 54), (250, 30, 44)]:
    arc(838, 822, rr, rr * 0.8, a0, a1, 5, (140, 215, 205), alpha=0.8)
# loose strand curling toward the box
curve([(790, 870), (720, 900), (655, 878), (620, 905), (575, 892)], 6, TEAL_D)
curve([(790, 870), (720, 900), (655, 878), (620, 905), (575, 892)], 3, TEAL)

# ---------------------------------------------------------------- sparkles & hearts
def sparkle(cx, cy, r, color):
    polygon([(cx, cy - r), (cx + r * .22, cy - r * .22), (cx + r, cy),
             (cx + r * .22, cy + r * .22), (cx, cy + r), (cx - r * .22, cy + r * .22),
             (cx - r, cy), (cx - r * .22, cy - r * .22)], color, alpha=0.9)

sparkle(196, 300, 20, (255, 214, 120))
sparkle(832, 262, 16, (255, 214, 120))
sparkle(760, 150, 12, (255, 226, 160))
heart(150, 470, 20, PINK, alpha=0.85)
heart(878, 440, 16, PINK, alpha=0.8)

# ---------------------------------------------------------------- downsample + PNG
OUT = 1024
small = bytearray(OUT * OUT * 3)
for y in range(OUT):
    for x in range(OUT):
        i = (y * OUT + x) * 3
        r = g = b = 0
        for dy in (0, 1):
            base = ((2 * y + dy) * W + 2 * x) * 3
            for dx in (0, 1):
                j = base + dx * 3
                r += px[j]; g += px[j + 1]; b += px[j + 2]
        small[i] = r // 4; small[i + 1] = g // 4; small[i + 2] = b // 4

raw = bytearray()
for y in range(OUT):
    raw.append(0)
    raw += small[y * OUT * 3:(y + 1) * OUT * 3]
comp = zlib.compress(bytes(raw), 9)


def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


png = (b"\x89PNG\r\n\x1a\n" +
       chunk(b"IHDR", struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0)) +
       chunk(b"IDAT", comp) +
       chunk(b"IEND", b""))

with open("entry.png", "wb") as f:
    f.write(png)
print("entry.png", len(png), "bytes")
