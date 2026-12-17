#!/usr/bin/env python3
"""Sofa Fluff Denial -- a golden retriever meditating, halo and all,
in the middle of a sofa cushion that has plainly exploded.

Pure Python standard library. Renders at 2048x2048 with a small fresh
rasterizer, box-downscales to 1024x1024, writes /output/entry.png
(creating the parent directory). Deterministic: repeated runs are
byte-identical. An optional output path may be passed for local tests.
"""

import math
import os
import struct
import sys
import zlib

W = 1024          # output size
S = 2             # supersample factor
N = W * S         # render size
buf = bytearray(N * N * 3)

# ---------------------------------------------------------------- palette
TEAL_TOP = (16, 82, 94)
TEAL_BOT = (8, 48, 58)
RAY = (22, 102, 114)
OUTLINE = (46, 30, 22)
SOFA = (138, 53, 72)
SOFA_LIGHT = (163, 70, 90)
SOFA_DARK = (104, 38, 54)
HOLE = (62, 24, 36)
GOLD = (238, 169, 63)
GOLD_DARK = (201, 126, 38)
GOLD_LIGHT = (250, 199, 102)
CREAM = (247, 227, 184)
NOSE = (58, 38, 32)
PAD = (196, 110, 96)
FLUFF = (255, 255, 255)
FLUFF_SHADOW = (188, 208, 216)
WING = (246, 250, 252)
WING_SHADE = (214, 232, 238)
HALO = (255, 216, 77)
HALO_GLOW = (255, 243, 176)
BEAD = (96, 58, 34)
BANNER = (255, 246, 223)
INK = (51, 35, 28)


# ---------------------------------------------------------------- raster
def _span(y, x0, x1, color):
    if y < 0 or y >= N:
        return
    x0 = max(0, x0)
    x1 = min(N - 1, x1)
    if x1 < x0:
        return
    i = (y * N + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def fill_poly(pts, color):
    """Scanline polygon fill; pts in 1024-space."""
    p = [(x * S, y * S) for x, y in pts]
    ys = [q[1] for q in p]
    y0, y1 = max(0, int(math.floor(min(ys)))), min(N - 1, int(math.ceil(max(ys))))
    m = len(p)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(m):
            ax, ay = p[i]
            bx, by = p[(i + 1) % m]
            if (ay <= yc < by) or (by <= yc < ay):
                xs.append(ax + (yc - ay) * (bx - ax) / (by - ay))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, int(math.ceil(xs[i] - 0.5)), int(math.floor(xs[i + 1] - 0.5)), color)


def fill_circle(cx, cy, r, color):
    cx, cy, r = cx * S, cy * S, r * S
    y0, y1 = max(0, int(cy - r)), min(N - 1, int(cy + r))
    for y in range(y0, y1 + 1):
        dy = y + 0.5 - cy
        d = r * r - dy * dy
        if d < 0:
            continue
        dx = math.sqrt(d)
        _span(y, int(math.ceil(cx - dx - 0.5)), int(math.floor(cx + dx - 0.5)), color)


def ellipse_pts(cx, cy, rx, ry, rot=0.0, n=56):
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
    return pts


def ellipse(cx, cy, rx, ry, color, rot=0.0, outline=None, ow=5.0):
    if outline is not None:
        fill_poly(ellipse_pts(cx, cy, rx + ow, ry + ow, rot), outline)
    fill_poly(ellipse_pts(cx, cy, rx, ry, rot), color)


def stroke(pts, width, color, closed=False):
    """Thick polyline via stamped circles; pts in 1024-space."""
    seq = list(pts) + ([pts[0]] if closed else [])
    r = width / 2.0
    for i in range(len(seq) - 1):
        ax, ay = seq[i]
        bx, by = seq[i + 1]
        dist = math.hypot(bx - ax, by - ay)
        steps = max(1, int(dist / max(1.5, r * 0.55)))
        for k in range(steps + 1):
            t = k / steps
            fill_circle(ax + (bx - ax) * t, ay + (by - ay) * t, r, color)


def arc_pts(cx, cy, rx, ry, a0, a1, rot=0.0, n=40):
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for i in range(n + 1):
        t = math.radians(a0 + (a1 - a0) * i / n)
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
    return pts


def rounded_rect(x, y, w, h, r, color, outline=None, ow=5.0):
    def pts(inflate):
        x0, y0 = x - inflate, y - inflate
        x1, y1 = x + w + inflate, y + h + inflate
        rr = r + inflate
        out = []
        for cx, cy, a0 in ((x1 - rr, y0 + rr, -90), (x1 - rr, y1 - rr, 0),
                           (x0 + rr, y1 - rr, 90), (x0 + rr, y0 + rr, 180)):
            out += arc_pts(cx, cy, rr, rr, a0, a0 + 90, n=14)
        return out
    if outline is not None:
        fill_poly(pts(ow), outline)
    fill_poly(pts(0), color)


def puff(cx, cy, r):
    """One cloud of cushion stuffing: overlapping white lobes."""
    lobes = [(0, 0, 0.62), (-0.52, 0.14, 0.46), (0.52, 0.14, 0.46),
             (-0.28, -0.34, 0.44), (0.30, -0.32, 0.42), (0, 0.34, 0.48)]
    for dx, dy, rr in lobes:
        fill_circle(cx + dx * r, cy + dy * r + 4, rr * r + 4.5, FLUFF_SHADOW)
    for dx, dy, rr in lobes:
        fill_circle(cx + dx * r, cy + dy * r, rr * r, FLUFF)


def sparkle(cx, cy, r, color=HALO):
    pts = []
    for i in range(8):
        ang = math.pi * i / 4
        rad = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    fill_poly(pts, color)


# ---------------------------------------------------------------- text
# Tiny stroke font on a 4x6 grid (y down), only the glyphs we need.
GLYPHS = {
    "M": [[(0, 6), (0, 0), (2, 3), (4, 0), (4, 6)]],
    "E": [[(3.6, 0), (0, 0), (0, 6), (3.6, 6)], [(0, 3), (3, 3)]],
    "D": [[(0, 0), (0, 6)], [(0, 0), (2.2, 0.4), (3.8, 2), (3.8, 4),
                             (2.2, 5.6), (0, 6)]],
    "I": [[(0.6, 0), (3.4, 0)], [(2, 0), (2, 6)], [(0.6, 6), (3.4, 6)]],
    "T": [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    "A": [[(0, 6), (2, 0), (4, 6)], [(0.9, 4), (3.1, 4)]],
    "N": [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    "G": [[(3.8, 1.2), (2.6, 0), (1, 0.5), (0.2, 2.5), (0.6, 5),
           (2, 6), (3.8, 5.6), (3.8, 3.8), (2.4, 3.8)]],
    " ": [],
}


def draw_text(text, cx, cy, unit, color, width):
    adv = 5.1 * unit
    total = adv * len(text) - 1.1 * unit
    x = cx - total / 2.0
    y = cy - 3.0 * unit
    for ch in text:
        if ch == ".":
            fill_circle(x + 2 * unit, y + 5.7 * unit, width * 0.62, color)
        else:
            for line in GLYPHS[ch]:
                stroke([(x + gx * unit, y + gy * unit) for gx, gy in line],
                       width, color)
        x += adv


# ---------------------------------------------------------------- scene
def background():
    for y in range(N):
        t = y / (N - 1)
        c = tuple(int(TEAL_TOP[i] + (TEAL_BOT[i] - TEAL_TOP[i]) * t)
                  for i in range(3))
        _span(y, 0, N - 1, c)
    # saintly sunburst rays behind the dog
    cx, cy, r = 512, 480, 980
    for i in range(12):
        a0 = math.radians(i * 30 - 90)
        a1 = math.radians(i * 30 - 90 + 15)
        fill_poly([(cx, cy),
                   (cx + r * math.cos(a0), cy + r * math.sin(a0)),
                   (cx + r * math.cos(a1), cy + r * math.sin(a1))], RAY)
    # floor shadow
    ellipse(512, 905, 470, 62, (6, 38, 46))


def sofa():
    # backrest
    rounded_rect(105, 318, 814, 392, 72, SOFA, outline=(36, 18, 26), ow=6)
    rounded_rect(148, 358, 332, 312, 46, SOFA_LIGHT)
    rounded_rect(544, 358, 332, 312, 46, SOFA_LIGHT)
    # tufting buttons on the visible panel edges
    for bx in (205, 300, 724, 819):
        for by in (430, 540):
            fill_circle(bx, by, 9, SOFA_DARK)
    # torn holes with stuffing bursting out
    for hx, hy, flip in ((238, 452, 1), (786, 452, -1)):
        jag = [(hx + flip * dx, hy + dy) for dx, dy in
               ((-72, -18), (-38, -52), (-6, -30), (30, -58), (58, -24),
                (78, 8), (44, 22), (58, 52), (14, 38), (-18, 62),
                (-44, 30), (-78, 34))]
        fill_poly(jag, HOLE)
        puff(hx, hy - 6, 62)
        puff(hx + flip * 58, hy + 34, 44)
    # seat cushions
    rounded_rect(205, 682, 305, 128, 34, SOFA_LIGHT, outline=(36, 18, 26), ow=5)
    rounded_rect(514, 682, 305, 128, 34, SOFA_LIGHT, outline=(36, 18, 26), ow=5)
    # arms, each with a torn gash stuffing is escaping from
    for ax in (58, 796):
        rounded_rect(ax, 540, 170, 292, 62, SOFA, outline=(36, 18, 26), ow=6)
        ellipse(ax + 85, 566, 78, 34, SOFA_LIGHT)
        hx, hy = ax + 85, 668
        jag = [(hx + dx, hy + dy) for dx, dy in
               ((-58, -10), (-30, -40), (-4, -20), (26, -44), (50, -16),
                (62, 12), (32, 20), (44, 46), (8, 30), (-20, 52),
                (-40, 24), (-62, 26))]
        fill_poly(jag, HOLE)
        puff(hx, hy, 54)
    # legs
    for lx in (150, 838):
        rounded_rect(lx, 818, 36, 66, 8, (36, 18, 26))


def wings():
    """Small angel wings made of fluff, fanning behind the shoulders."""
    for side in (-1, 1):
        base_x, base_y = 512 + side * 150, 585
        feathers = [(-42, 186, 128, 54), (-20, 142, 138, 56),
                    (4, 96, 132, 54), (28, 52, 112, 50)]
        for rot, lift, rx, ry in feathers:
            cx = base_x + side * (rx * 0.78)
            cy = base_y - lift
            ellipse(cx, cy, rx, ry, WING, rot=side * rot,
                    outline=FLUFF_SHADOW, ow=5)
            # scalloped fluff along the feather's lower edge
            puff(cx + side * rx * 0.55, cy + ry * 0.55, 34)
        puff(base_x + side * 66, base_y - 96, 52)


def tail():
    # feathery plume curling out on the viewer's right
    for cx, cy, rx, ry, rot in ((700, 828, 105, 44, -18),
                                (782, 792, 108, 42, -38),
                                (838, 736, 92, 38, -58)):
        ellipse(cx, cy, rx, ry, GOLD_LIGHT, rot=rot, outline=OUTLINE, ow=5)
    for i in range(4):
        stroke([(716 + i * 34, 812 - i * 26), (792 + i * 26, 764 - i * 30)],
               5, GOLD_DARK)


def dog_body():
    # torso
    ellipse(512, 702, 208, 218, GOLD, outline=OUTLINE, ow=6)
    # haunches
    ellipse(348, 788, 108, 98, GOLD, outline=OUTLINE, ow=6)
    ellipse(676, 788, 108, 98, GOLD, outline=OUTLINE, ow=6)
    # cream chest
    ellipse(512, 716, 120, 168, CREAM)
    # prayer beads across the chest
    for i in range(13):
        t = math.radians(18 + i * 12)
        bx = 512 + 104 * math.cos(t)
        by = 588 + 118 * math.sin(t)
        fill_circle(bx, by, 11, BEAD)
        fill_circle(bx - 3, by - 3, 3.5, (150, 104, 66))
    ellipse(512, 712, 15, 20, GOLD_DARK, outline=OUTLINE, ow=3)


def front_paws():
    """Forelegs raised in mudra, pads facing the viewer."""
    for side in (-1, 1):
        shoulder = (512 + side * 128, 606)
        elbow = (512 + side * 238, 706)
        wrist = (512 + side * 206, 600)
        for w, c in ((80, OUTLINE), (64, GOLD)):
            stroke([shoulder, elbow, wrist], w, c)
        px, py = 512 + side * 206, 562
        ellipse(px, py, 44, 54, CREAM, outline=OUTLINE, ow=5)
        ellipse(px, py + 16, 20, 16, PAD)
        for dx, dy in ((-24, -22), (0, -30), (24, -22)):
            fill_circle(px + dx, py + dy, 9, PAD)


def hind_paws():
    for side in (-1, 1):
        px = 512 + side * 152
        ellipse(px, 858, 82, 36, CREAM, outline=OUTLINE, ow=5)
        for dx in (-28, 0, 28):
            stroke([(px + dx, 836), (px + dx, 862)], 5, GOLD_DARK)


def head():
    # floppy ears behind the skull
    for side in (-1, 1):
        ellipse(512 + side * 158, 442, 62, 142, GOLD_DARK,
                rot=side * 14, outline=OUTLINE, ow=6)
        ellipse(512 + side * 150, 452, 34, 104, GOLD, rot=side * 14)
    # skull
    ellipse(512, 358, 170, 152, GOLD, outline=OUTLINE, ow=6)
    # cheek fluff
    ellipse(408, 452, 62, 52, GOLD_LIGHT)
    ellipse(616, 452, 62, 52, GOLD_LIGHT)
    # muzzle
    ellipse(512, 452, 94, 64, CREAM, outline=OUTLINE, ow=4)
    ellipse(512, 424, 36, 25, NOSE)
    ellipse(500, 416, 11, 7, (140, 110, 100))
    stroke([(512, 448), (512, 466)], 6, OUTLINE)
    # smug little smile, slightly off-centre
    stroke(arc_pts(534, 458, 40, 26, 15, 150), 7, OUTLINE)
    stroke(arc_pts(486, 462, 22, 15, 40, 160), 6, OUTLINE)
    # serene closed eyes (gentle downward lids) + raised brows
    for side in (-1, 1):
        ex = 512 + side * 78
        stroke(arc_pts(ex, 352, 40, 26, 12, 168), 9, OUTLINE)
        stroke(arc_pts(ex, 318, 42, 24, 195, 345), 7, GOLD_DARK)
    # blush of pure innocence
    ellipse(402, 428, 26, 15, (244, 166, 130))
    ellipse(622, 428, 26, 15, (244, 166, 130))
    # a stray tuft of fluff stuck on top of the head -- evidence
    puff(452, 216, 40)


def halo():
    pts = arc_pts(512, 138, 152, 44, 0, 360, rot=-5, n=72)
    stroke(pts, 46, HALO_GLOW, closed=True)
    stroke(pts, 24, HALO, closed=True)
    stroke(arc_pts(512, 138, 152, 44, 200, 320, rot=-5), 8, (255, 240, 170))
    for cx, cy, r in ((318, 96, 26), (706, 84, 30), (762, 196, 20),
                      (262, 210, 18), (512, 44, 20)):
        sparkle(cx, cy, r)


def flying_fluff():
    spots = [(128, 150, 46), (892, 140, 52), (96, 330, 40), (928, 322, 44),
              (176, 640, 38), (852, 646, 40), (250, 240, 32), (778, 252, 34),
              (140, 500, 30), (888, 492, 32)]
    for cx, cy, r in spots:
        puff(cx, cy, r)
    # small drifting bits
    for i in range(26):
        x = 70 + (i * 173) % 884
        y = 70 + (i * 211) % 700
        if 300 < x < 724 and y < 780:
            continue  # keep face, halo and chest clear
        if 230 < x < 794 and 470 < y < 660:
            continue  # keep the raised paws clear
        fill_circle(x, y + 3, 10, FLUFF_SHADOW)
        fill_circle(x, y, 9, FLUFF)


def front_pile():
    for cx, r in ((120, 66), (238, 80), (372, 72), (512, 84),
                  (652, 72), (786, 80), (904, 66)):
        puff(cx, 892, r)


def banner():
    rounded_rect(92, 886, 840, 106, 28, BANNER, outline=INK, ow=6)
    draw_text("MEDITATING.", 512, 939, 12.6, INK, 12)
    for px in (150, 874):  # little paw prints flanking the caption
        ellipse(px, 950, 17, 13, PAD)
        for dx, dy in ((-20, -16), (-7, -22), (7, -22), (20, -16)):
            fill_circle(px + dx, 950 + dy, 7, PAD)


def render():
    background()
    sofa()
    wings()
    tail()
    dog_body()
    head()
    front_paws()  # raised paws overlap the ear tips, pads fully visible
    halo()
    flying_fluff()
    front_pile()
    hind_paws()
    banner()


# ---------------------------------------------------------------- output
def downscale():
    out = bytearray(W * W * 3)
    for y in range(W):
        r0 = (2 * y) * N * 3
        r1 = (2 * y + 1) * N * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
    return out


def png_bytes(rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(W):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main(argv):
    render()
    data = png_bytes(downscale())
    path = argv[1] if len(argv) > 1 else "/output/entry.png"
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
