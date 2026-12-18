#!/usr/bin/env python3
"""Caption-free gag: the alarm clock tips the whole bed up by rope,
trying to pour the cat out. The orange cat sleeps on in a heap.

Pure standard library, deterministic, no text anywhere in the picture.
Writes a 1024x1024 PNG to /output/entry.png.
"""
import math
import os
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)

INK = (52, 36, 44)
WALL_A = (38, 74, 96)
WALL_B = (74, 128, 148)
FLOOR = (146, 96, 62)
FLOOR_D = (122, 78, 50)
RUG = (176, 72, 84)
RUG_D = (146, 54, 68)
WOOD = (122, 74, 46)
WOOD_D = (96, 56, 36)
SHEET = (252, 240, 214)
SHEET_D = (232, 212, 176)
BLANKET = (64, 150, 158)
BLANKET_D = (44, 116, 128)
PILLOW = (255, 250, 238)
ORANGE = (247, 145, 48)
ORANGE_D = (219, 108, 30)
CREAM_CAT = (255, 214, 160)
PINK = (248, 150, 150)
RED = (226, 62, 58)
RED_D = (188, 42, 46)
FACE = (255, 248, 226)
GOLD = (252, 196, 66)
GOLD_D = (222, 156, 40)
ROPE = (214, 178, 120)
WHITE = (255, 255, 255)
SWEAT = (140, 216, 240)
BUBBLE = (196, 232, 248)


def put(x, y, col, a):
    if 0 <= x < W and 0 <= y < H and a > 0.0:
        i = (y * W + x) * 3
        if a >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = col
        else:
            buf[i] = int(buf[i] + (col[0] - buf[i]) * a)
            buf[i + 1] = int(buf[i + 1] + (col[1] - buf[i + 1]) * a)
            buf[i + 2] = int(buf[i + 2] + (col[2] - buf[i + 2]) * a)


def paint(bbox, dist, col):
    """Fill where dist(x, y) <= 0, with one pixel of antialiasing."""
    x0 = max(0, int(math.floor(bbox[0])) - 2)
    y0 = max(0, int(math.floor(bbox[1])) - 2)
    x1 = min(W - 1, int(math.ceil(bbox[2])) + 2)
    y1 = min(H - 1, int(math.ceil(bbox[3])) + 2)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            d = dist(x + 0.5, y + 0.5)
            if d < 1.0:
                put(x, y, col, 1.0 if d <= -1.0 else 0.5 - 0.5 * d)


def ellipse(cx, cy, rx, ry, ang, col, outline=0.0):
    ca, sa = math.cos(ang), math.sin(ang)
    ext = max(rx, ry) + outline + 4
    if outline:
        ellipse(cx, cy, rx + outline, ry + outline, ang, INK)

    def dist(x, y):
        dx, dy = x - cx, y - cy
        u = (dx * ca + dy * sa) / rx
        v = (-dx * sa + dy * ca) / ry
        return (math.sqrt(u * u + v * v) - 1.0) * min(rx, ry)

    paint((cx - ext, cy - ext, cx + ext, cy + ext), dist, col)


def capsule(x0, y0, x1, y1, r, col, outline=0.0):
    if outline:
        capsule(x0, y0, x1, y1, r + outline, INK)
    vx, vy = x1 - x0, y1 - y0
    vv = vx * vx + vy * vy or 1.0

    def dist(x, y):
        t = ((x - x0) * vx + (y - y0) * vy) / vv
        t = 0.0 if t < 0.0 else 1.0 if t > 1.0 else t
        return math.hypot(x - (x0 + t * vx), y - (y0 + t * vy)) - r

    paint((min(x0, x1) - r - 4, min(y0, y1) - r - 4,
           max(x0, x1) + r + 4, max(y0, y1) + r + 4), dist, col)


def polyline(pts, r, col, outline=0.0):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        capsule(x0, y0, x1, y1, r, col, outline)


def arc(cx, cy, r, a0, a1, width, col, outline=0.0, squash=1.0):
    steps = max(8, int(abs(a1 - a0) * r / 6))
    pts = [(cx + r * math.cos(a0 + (a1 - a0) * i / steps),
            cy + r * squash * math.sin(a0 + (a1 - a0) * i / steps))
           for i in range(steps + 1)]
    polyline(pts, width, col, outline)


def rrect(cx, cy, hw, hh, ang, rad, col, outline=0.0):
    ca, sa = math.cos(ang), math.sin(ang)
    ext = math.hypot(hw, hh) + outline + 4
    if outline:
        rrect(cx, cy, hw + outline, hh + outline, ang, rad + outline, INK)

    def dist(x, y):
        dx, dy = x - cx, y - cy
        u = abs(dx * ca + dy * sa) - (hw - rad)
        v = abs(-dx * sa + dy * ca) - (hh - rad)
        return math.hypot(max(u, 0.0), max(v, 0.0)) + min(max(u, v), 0.0) - rad

    paint((cx - ext, cy - ext, cx + ext, cy + ext), dist, col)


def triangle(p, q, r, col, outline=0.0):
    if outline:
        cx = (p[0] + q[0] + r[0]) / 3.0
        cy = (p[1] + q[1] + r[1]) / 3.0
        big = []
        for x, y in (p, q, r):
            d = math.hypot(x - cx, y - cy) or 1.0
            big.append((x + (x - cx) / d * outline, y + (y - cy) / d * outline))
        triangle(big[0], big[1], big[2], INK)

    def edge(a, b, x, y):
        return (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])

    def dist(x, y):
        d1, d2, d3 = edge(p, q, x, y), edge(q, r, x, y), edge(r, p, x, y)
        inside = (d1 >= 0 and d2 >= 0 and d3 >= 0) or \
                 (d1 <= 0 and d2 <= 0 and d3 <= 0)
        return -2.0 if inside else 2.0

    xs = [p[0], q[0], r[0]]
    ys = [p[1], q[1], r[1]]
    paint((min(xs), min(ys), max(xs), max(ys)), dist, col)


def backdrop():
    for y in range(H):
        if y < 826:
            t = y / 826.0
            col = tuple(int(WALL_A[i] + (WALL_B[i] - WALL_A[i]) * t)
                        for i in range(3))
        else:
            col = FLOOR if (y // 46) % 2 == 0 else FLOOR_D
        row = bytes(col) * W
        buf[y * W * 3:(y + 1) * W * 3] = row
    # pale morning disc, top left, kept small so the bed owns the frame
    ellipse(150, 150, 86, 86, 0, (250, 226, 160), 7)
    ellipse(150, 150, 62, 62, 0, (255, 240, 190))
    # rug the whole disaster stands on
    ellipse(500, 905, 470, 82, 0, RUG_D)
    ellipse(500, 898, 452, 74, 0, RUG)
    ellipse(500, 898, 360, 52, 0, RUG_D)
    ellipse(500, 898, 348, 46, 0, RUG)


# Bed geometry: one tilted axis everything hangs off, so the tip reads.
BED = (430.0, 565.0)
ANG = -0.49
U = (math.cos(ANG), math.sin(ANG))        # along the mattress, uphill
N = (-math.sin(ANG), math.cos(ANG))       # through the mattress, downward


def bp(along, down):
    return (BED[0] + U[0] * along + N[0] * down,
            BED[1] + U[1] * along + N[1] * down)


def bed():
    # legs: the low end still touches the floor, the lifted end dangles
    lx, ly = bp(-325, 40)
    capsule(lx, ly, lx - 14, 884, 19, WOOD_D, 6)
    rx, ry = bp(315, 40)
    dx, dy = bp(315, 168)
    capsule(rx, ry, dx, dy, 19, WOOD_D, 6)
    ellipse(dx, dy + 8, 30, 16, 0, WOOD)
    # headboard, hauled high; footboard, down where the cat piles up
    hx, hy = bp(392, -82)
    rrect(hx, hy, 32, 158, ANG, 26, WOOD, 8)
    for down in (-190, -120, -50):
        ax, ay = bp(392, down)
        capsule(ax - 14, ay, ax + 14, ay, 9, WOOD_D)
    fx, fy = bp(-392, -30)
    rrect(fx, fy, 30, 102, ANG, 24, WOOD, 8)
    # mattress, sheet and the wooden rail under it, all on the tilt
    rrect(BED[0], BED[1], 388, 50, ANG, 34, SHEET, 8)
    sx, sy = bp(0, 26)
    rrect(sx, sy, 372, 24, ANG, 18, SHEET_D)
    wx, wy = bp(0, 62)
    rrect(wx, wy, 388, 17, ANG, 12, WOOD, 7)
    # blanket sliding downhill, spilling over the front edge
    bx, by = bp(-150, 2)
    rrect(bx, by, 205, 42, ANG, 30, BLANKET, 8)
    gx, gy = bp(-215, 92)
    rrect(gx, gy, 150, 56, ANG + 0.06, 34, BLANKET, 8)
    for along in (-310, -235, -160):
        ax, ay = bp(along, 52)
        cx2, cy2 = bp(along, 138)
        capsule(ax, ay, cx2, cy2, 10, BLANKET_D)
    # one pillow squashed at the low end, one still tumbling down
    px, py = bp(-272, -58)
    rrect(px, py, 112, 44, ANG + 0.10, 36, PILLOW, 8)
    tx, ty = bp(300, -66)
    rrect(tx, ty, 82, 36, ANG - 0.42, 30, PILLOW, 8)


def cat():
    # tail spilling over the blanket, striped, utterly relaxed
    polyline([(524, 540), (600, 600), (626, 676), (588, 736)],
             27, ORANGE, 8)
    for x, y in ((596, 620), (618, 674)):
        capsule(x - 22, y - 10, x + 20, y + 14, 10, ORANGE_D)
    ellipse(582, 742, 36, 30, 0.4, CREAM_CAT, 7)
    # the great body, slid downhill and settled like poured custard
    ellipse(392, 472, 258, 142, ANG, ORANGE, 9)
    ellipse(372, 522, 196, 96, ANG, CREAM_CAT)
    # back stripes following the slope
    for along, down in ((-90, -238), (10, -252), (110, -240), (196, -208)):
        ax, ay = bp(along, down)
        cx2, cy2 = bp(along + 26, down + 62)
        capsule(ax, ay, cx2, cy2, 13, ORANGE_D)
    # hind paws kicked up in the air, pads showing, going nowhere
    capsule(548, 420, 612, 330, 40, ORANGE, 8)
    capsule(486, 398, 522, 300, 40, ORANGE, 8)
    ellipse(622, 318, 46, 40, 0.5, ORANGE, 8)
    ellipse(528, 288, 46, 40, -0.3, ORANGE, 8)
    for x, y in ((622, 322), (528, 292)):
        ellipse(x, y + 8, 17, 13, 0, PINK)
        for ox in (-24, 0, 24):
            ellipse(x + ox, y - 16, 8, 8, 0, PINK)
    # head squashed happily into the low pillow
    triangle((104, 520), (128, 428), (196, 492), ORANGE, 9)
    triangle((252, 478), (322, 420), (318, 516), ORANGE, 9)
    triangle((126, 500), (140, 452), (178, 490), PINK)
    triangle((268, 482), (306, 448), (304, 502), PINK)
    ellipse(202, 592, 122, 112, 0.12, ORANGE, 9)
    ellipse(202, 640, 82, 58, 0.12, CREAM_CAT)
    for ox in (-44, 0, 44):
        capsule(202 + ox, 500, 202 + ox + 8, 540, 10, ORANGE_D)
    # blissful shut eyes, tiny nose, contented mouth
    arc(152, 592, 30, math.pi * 0.12, math.pi * 0.88, 8, INK, squash=0.62)
    arc(254, 592, 30, math.pi * 0.12, math.pi * 0.88, 8, INK, squash=0.62)
    triangle((192, 622), (214, 622), (203, 638), PINK, 4)
    arc(190, 640, 15, math.pi * 0.05, math.pi * 0.95, 6, INK, squash=0.7)
    arc(218, 640, 15, math.pi * 0.05, math.pi * 0.95, 6, INK, squash=0.7)
    ellipse(122, 632, 26, 15, 0.2, PINK)
    ellipse(284, 632, 26, 15, -0.2, PINK)
    # whiskers drooping with sleep
    for sx, sy, ex, ey in ((118, 624, 42, 612), (120, 644, 48, 652),
                           (288, 624, 362, 606), (286, 644, 356, 654)):
        capsule(sx, sy, ex, ey, 5, INK)
    # front paws wrapped round the pillow, holding on to sleep itself
    capsule(286, 648, 330, 716, 36, ORANGE, 8)
    ellipse(338, 728, 44, 34, 0.5, ORANGE, 8)
    capsule(150, 690, 196, 742, 34, ORANGE, 8)
    ellipse(206, 752, 42, 32, 0.3, CREAM_CAT, 8)
    # sleep bubbles drifting up from the nose, no letters ever
    for x, y, r in ((96, 566, 17), (66, 500, 24), (88, 420, 32)):
        arc(x, y, r, 0, math.pi * 2, 6, BUBBLE)
        ellipse(x - r * 0.35, y - r * 0.35, r * 0.22, r * 0.22, 0, WHITE)


def clock():
    # rope from the headboard top down to the clock's gripping hands
    hx, hy = bp(392, -238)
    polyline([(hx, hy), (712, 528), (734, 614)], 11, ROPE, 6)
    for t in (0.16, 0.36, 0.56, 0.76):
        x = hx + (712 - hx) * t
        y = hy + (528 - hy) * t
        capsule(x - 12, y + 6, x + 12, y - 6, 5, (176, 138, 84))
    capsule(hx - 22, hy + 16, hx + 22, hy - 10, 10, ROPE, 5)
    # braced legs, feet dug into the rug
    capsule(772, 786, 696, 878, 24, RED_D, 7)
    capsule(874, 786, 950, 878, 24, RED_D, 7)
    ellipse(684, 890, 52, 24, -0.1, INK)
    ellipse(962, 890, 52, 24, 0.1, INK)
    # arms hauling on the rope, hand over hand
    capsule(718, 640, 712, 532, 25, RED, 8)
    capsule(730, 712, 732, 606, 25, RED, 8)
    # bells ringing themselves silly, hammer blurred between them
    capsule(762, 560, 726, 498, 14, GOLD_D, 6)
    capsule(884, 560, 920, 498, 14, GOLD_D, 6)
    ellipse(712, 482, 62, 44, -0.62, GOLD, 8)
    ellipse(934, 482, 62, 44, 0.62, GOLD, 8)
    capsule(823, 540, 796, 482, 11, INK)
    ellipse(790, 472, 19, 19, 0, GOLD_D, 6)
    for cx, cy, a0, a1 in ((712, 482, math.pi * 0.98, math.pi * 1.58),
                           (934, 482, math.pi * 1.42, math.pi * 2.02)):
        arc(cx, cy, 86, a0, a1, 9, WHITE)
        arc(cx, cy, 118, a0 + 0.12, a1 - 0.12, 9, SWEAT)
    # body leaning back against the pull
    ellipse(823, 668, 152, 152, 0, RED, 9)
    ellipse(823, 668, 124, 124, 0, FACE, 7)
    for k in range(12):
        a = k * math.pi / 6
        ellipse(823 + 104 * math.cos(a), 668 + 104 * math.sin(a),
                7, 7, 0, INK)
    # gripping hands on the rope
    ellipse(712, 528, 26, 26, 0, GOLD, 7)
    ellipse(728, 592, 26, 26, 0, GOLD, 7)
    # straining face: squeezed eyes, slanted brows, screaming mouth
    capsule(742, 596, 792, 618, 11, INK)
    capsule(904, 596, 854, 618, 11, INK)
    arc(768, 640, 26, math.pi * 1.08, math.pi * 1.92, 9, INK, squash=0.66)
    arc(878, 640, 26, math.pi * 1.08, math.pi * 1.92, 9, INK, squash=0.66)
    ellipse(823, 724, 52, 60, 0, (122, 34, 40), 8)
    rrect(823, 686, 40, 15, 0, 8, WHITE)
    ellipse(823, 758, 34, 24, 0, PINK)
    # little hands spinning uselessly above the mouth
    capsule(823, 668, 823, 626, 8, INK)
    capsule(823, 668, 856, 684, 8, INK)
    ellipse(823, 668, 11, 11, 0, RED_D, 4)
    # sweat flying off the effort
    for x, y, s in ((640, 640, 1.0), (656, 742, 0.8), (992, 612, 0.9),
                    (976, 724, 0.7)):
        ellipse(x, y, 15 * s, 20 * s, 0.4, SWEAT, 4)
        triangle((x - 11 * s, y - 8 * s), (x + 13 * s, y - 4 * s),
                 (x + 16 * s, y - 34 * s), SWEAT)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]

    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    backdrop()
    bed()
    cat()
    clock()
    target = os.environ.get("ENTRY_OUT", "/output/entry.png")
    try:
        os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
        size = write_png(target)
    except OSError:
        target = "entry.png"
        size = write_png(target)
    print(f"wrote {target} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
