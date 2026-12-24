"""The Tablecloth Alibi.

One joke, told big: the dog has the corner of the Christmas
tablecloth clamped in its teeth and is pulling the whole dinner
toward the floor -- turkey platter sliding, bowls tipping, peas
airborne -- while wearing its widest, most innocent face and
explaining, in a speech bubble, that it was just straightening it.

Pure Python standard library only.  The picture is drawn
procedurally with flat shapes (scanline span fills) and encoded as
a PNG by hand, so it runs in a bare ``python3`` with no Pillow.

Composition notes
-----------------
The diagonal tablecloth is the story: it runs from the dog's teeth
up to the sliding turkey, so cause and effect read in one glance.
The head is huge, eyes wide and rolled upward, brows raised; the
only caption is the alibi, which is the punchline.  Everything
else -- tipped bowls, spilling peas, a falling candle -- is the
same single disaster, not separate props.

Output goes to ``/output/entry.png`` when that directory is
writable (the scoring environment) and always to
``output/entry.png`` beside the script.  Size limits
(<= 1024x1024, <= 1 MiB) are asserted before anything is written.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- canvas

_buf = bytearray(W * H * 3)


def _span(y, x0, x1, colour):
    """Fill one horizontal span; the workhorse for every shape."""
    if y < 0 or y >= H:
        return
    x0 = max(0, int(math.ceil(x0)))
    x1 = min(W - 1, int(math.floor(x1)))
    if x1 < x0:
        return
    start = (y * W + x0) * 3
    _buf[start:start + (x1 - x0 + 1) * 3] = bytes(colour) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, colour):
    for y in range(max(0, int(y0)), min(H, int(y1) + 1)):
        _span(y, x0, x1, colour)


def ellipse(cx, cy, rx, ry, colour):
    if rx <= 0 or ry <= 0:
        return
    for y in range(int(math.floor(cy - ry)), int(math.ceil(cy + ry)) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1.0 - t * t)
        _span(y, cx - dx, cx + dx, colour)


def circle(cx, cy, r, colour):
    ellipse(cx, cy, r, r, colour)


def rot_ellipse(cx, cy, rx, ry, angle_deg, colour):
    """Filled ellipse rotated by angle_deg (clockwise on screen)."""
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)
    reach = math.hypot(rx, ry)
    inv_rx2 = 1.0 / (rx * rx)
    inv_ry2 = 1.0 / (ry * ry)
    qa = ca * ca * inv_rx2 + sa * sa * inv_ry2
    for y in range(int(math.floor(cy - reach)), int(math.ceil(cy + reach)) + 1):
        dy = y - cy
        qb = 2.0 * dy * sa * ca * (inv_rx2 - inv_ry2)
        qc = dy * dy * (sa * sa * inv_rx2 + ca * ca * inv_ry2) - 1.0
        disc = qb * qb - 4.0 * qa * qc
        if disc < 0:
            continue
        root = math.sqrt(disc)
        _span(y, cx + (-qb - root) / (2.0 * qa), cx + (-qb + root) / (2.0 * qa), colour)


def polygon(points, colour):
    ys = [p[1] for p in points]
    n = len(points)
    for y in range(int(math.floor(min(ys))), int(math.ceil(max(ys))) + 1):
        scan = y + 0.5
        xs = []
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= scan < y2) or (y2 <= scan < y1):
                xs.append(x1 + (scan - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, xs[i], xs[i + 1], colour)


def thick_line(x1, y1, x2, y2, width, colour):
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length * width / 2.0, dx / length * width / 2.0
    polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
             (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], colour)
    circle(x1, y1, width / 2.0, colour)
    circle(x2, y2, width / 2.0, colour)


def polyline(points, width, colour):
    for i in range(len(points) - 1):
        thick_line(points[i][0], points[i][1],
                   points[i + 1][0], points[i + 1][1], width, colour)


def arc(cx, cy, rx, ry, start_deg, end_deg, width, colour):
    steps = max(8, int(abs(end_deg - start_deg) / 6))
    points = []
    for i in range(steps + 1):
        a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
        points.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    polyline(points, width, colour)


# ---------------------------------------------------------------- palette

WALL_TOP = (26, 70, 52)
WALL_BOT = (38, 96, 68)
FLOOR = (122, 82, 50)
FLOOR_DK = (102, 66, 40)
TREE = (17, 52, 38)
TREE_LT = (28, 78, 55)
GOLD = (232, 178, 74)
RED = (190, 44, 44)
CLOTH = (248, 240, 222)
CLOTH_SH = (224, 208, 180)
CHECK = (198, 52, 52)
WOOD = (92, 58, 34)
WOOD_DK = (70, 42, 26)
DOG = (216, 158, 94)
DOG_LT = (230, 176, 112)
DOG_DK = (166, 106, 56)
EAR = (120, 70, 38)
MUZZLE = (246, 222, 184)
NOSE = (52, 34, 30)
PLATE = (255, 253, 248)
PLATE_SH = (202, 204, 200)
TURKEY = (168, 102, 52)
TURKEY_LT = (198, 132, 72)
TURKEY_DK = (132, 76, 38)
BONE = (242, 233, 212)
PEA = (86, 158, 62)
CARROT = (232, 118, 36)
CRAN = (176, 30, 48)
MASH = (252, 246, 228)
WHITE = (255, 255, 255)
INK = (40, 28, 24)


# ---------------------------------------------------------------- text

GLYPHS = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    " ": ("00000",) * 7,
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(s, cx, y, scale, colour):
    x = cx - text_width(s, scale) // 2
    for ch in s:
        glyph = GLYPHS[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "1":
                    rect(x + col * scale, y + row * scale,
                         x + (col + 1) * scale - 1, y + (row + 1) * scale - 1,
                         colour)
        x += 6 * scale


# ---------------------------------------------------------------- scene

def background():
    for y in range(0, 748):
        t = y / 748.0
        colour = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                       for i in range(3))
        _span(y, 0, W - 1, colour)
    rect(0, 748, W - 1, H - 1, FLOOR)
    for y in (812, 884, 956):
        rect(0, y, W - 1, y + 5, FLOOR_DK)
    rect(0, 742, W - 1, 750, (52, 110, 78))

    # A Christmas tree squeezed into the top-right corner.
    cx = 952
    for tier, (ty, half) in enumerate(((96, 58), (196, 86), (308, 112))):
        polygon([(cx, ty), (cx - half, ty + 168), (cx + half, ty + 168)],
                TREE if tier % 2 == 0 else TREE_LT)
    for i, (ox, oy) in enumerate(((-24, 210), (30, 252), (-46, 330),
                                  (42, 376), (-14, 428))):
        circle(cx + ox, oy, 11, RED if i % 2 else GOLD)
        circle(cx + ox - 3, oy - 3, 3, WHITE)
    # Star.
    polygon([(cx, 52), (cx + 10, 78), (cx + 36, 80), (cx + 16, 96),
             (cx + 22, 122), (cx, 106), (cx - 22, 122), (cx - 16, 96),
             (cx - 36, 80), (cx - 10, 78)], GOLD)

    # Warm fairy lights strung behind the table.
    for i in range(9):
        x = 560 + i * 52
        y = 150 + int(math.sin(i / 8.0 * math.pi) * 46)
        circle(x, y, 8, (255, 214, 130))
        circle(x - 2, y - 2, 3, WHITE)


def table_and_cloth():
    # Table legs and apron, mostly hidden behind the pulled cloth.
    rect(612, 540, 652, 902, WOOD_DK)
    rect(928, 520, 968, 902, WOOD_DK)
    polygon([(560, 520), (1000, 492), (1000, 556), (560, 592)], WOOD)
    ellipse(800, 912, 300, 26, (90, 58, 36))

    # The tablecloth: one sheet narrowing from the tabletop down to
    # the corner clamped in the dog's teeth at about (478, 596).
    polygon([(478, 596), (648, 468), (1002, 436), (1002, 548),
             (724, 578), (500, 648)], CLOTH_SH)
    polygon([(478, 588), (648, 458), (1002, 428), (1002, 534),
             (724, 564), (498, 636)], CLOTH)
    # Red checks stretched along the pull, kept sparse so the sheet
    # reads as cloth under tension, not a ladder.
    soft_check = (212, 96, 96)
    for t in (0.34, 0.62, 0.88):
        x_top = 648 + (1002 - 648) * t
        y_top = 458 + (428 - 458) * t
        x_bot = 724 + (1002 - 724) * t
        y_bot = 564 + (534 - 564) * t
        thick_line(x_top, y_top, x_bot, y_bot, 8, soft_check)
    thick_line(540, 566, 990, 456, 8, soft_check)
    thick_line(560, 618, 990, 516, 8, soft_check)
    # The far side of the cloth still hangs over the table edge,
    # which is what makes the pulled sheet read as a tablecloth.
    polygon([(724, 564), (1002, 534), (1002, 648), (918, 626),
             (838, 652), (758, 628)], CLOTH)
    polyline([(758, 614), (838, 638), (918, 612), (1002, 634)],
             9, soft_check)
    for x in (806, 886, 958):
        thick_line(x, 548, x - 6, 626, 6, CLOTH_SH)
    # Tension creases radiating from the teeth.
    for x2, y2 in ((700, 470), (760, 520), (690, 556)):
        thick_line(492, 596, x2, y2, 6, CLOTH_SH)


def sliding_dinner():
    # Stack of plates already sliding off the near edge.
    for i, (cx, cy) in enumerate(((622, 470), (606, 452), (590, 434))):
        ellipse(cx, cy, 74, 22, PLATE_SH)
        ellipse(cx, cy - 5, 74, 22, PLATE)
        ellipse(cx, cy - 6, 50, 14, (238, 240, 236))

    # The turkey platter, tilted and on the move.
    rot_ellipse(822, 432, 172, 50, -15, PLATE_SH)
    rot_ellipse(822, 424, 172, 50, -15, PLATE)
    rot_ellipse(822, 422, 138, 38, -15, (238, 240, 236))
    # Roast turkey riding it down.
    rot_ellipse(828, 378, 128, 80, -15, TURKEY_DK)
    rot_ellipse(828, 370, 128, 80, -15, TURKEY)
    rot_ellipse(800, 342, 76, 42, -15, TURKEY_LT)
    ellipse(772, 330, 34, 16, (224, 160, 102))
    # Wing crease and drumstick bones poking up.
    arc(856, 392, 56, 36, 20, 170, 8, TURKEY_DK)
    for x1, y1, x2, y2 in ((918, 356, 972, 300), (884, 330, 922, 268)):
        thick_line(x1, y1, x2, y2, 22, BONE)
        circle(x2 - 8, y2 - 6, 17, BONE)
        circle(x2 + 12, y2 + 2, 15, BONE)
    # Garnish sliding off the platter's low edge.
    for x, y in ((700, 430), (672, 458), (650, 492), (706, 468),
                 (736, 446), (626, 528)):
        circle(x, y, 13, PEA)
        circle(x - 4, y - 4, 4, (150, 205, 110))
    for x, y, ang in ((686, 500, -30), (742, 478, 16)):
        rot_ellipse(x, y, 34, 13, ang, CARROT)

    # Mashed-potato bowl tipping over, mash avalanching out.
    polygon([(636, 548), (740, 524), (724, 584), (652, 596)], PLATE_SH)
    polygon([(636, 540), (740, 516), (724, 576), (652, 588)], PLATE)
    ellipse(688, 532, 56, 20, MASH)
    ellipse(652, 560, 40, 26, MASH)

    # Cranberry sauce bowl sliding toward the far edge.
    ellipse(946, 500, 58, 24, PLATE_SH)
    ellipse(946, 492, 58, 24, PLATE)
    ellipse(946, 490, 44, 16, CRAN)

    # (No motion streaks: the tilt of the platter and the peas
    # already spilling off its low edge carry the movement.)


def floor_wreckage():
    # What has already landed: broken plate, peas, a roll, sauce.
    ellipse(640, 902, 120, 26, CRAN)
    ellipse(612, 894, 60, 14, (206, 64, 84))
    polygon([(748, 872), (828, 856), (812, 900), (756, 902)], PLATE)
    polygon([(756, 922), (824, 912), (800, 946), (762, 944)], PLATE_SH)
    ellipse(880, 884, 52, 30, (222, 168, 96))
    ellipse(866, 874, 30, 16, (240, 196, 128))
    for x, y in ((560, 866), (596, 922), (700, 952), (836, 956),
                 (922, 928), (540, 946)):
        circle(x, y, 13, PEA)
        circle(x - 4, y - 4, 4, (150, 205, 110))
    for x, y in ((668, 856), (884, 956), (578, 896)):
        circle(x, y, 14, CRAN)
        circle(x - 5, y - 5, 4, (232, 130, 146))


def dog():
    # Tail wagging hard behind the body: it is having a lovely time.
    arc(108, 800, 92, 120, 120, 250, 30, DOG_DK)
    arc(96, 786, 92, 120, 140, 235, 10, (255, 240, 205))
    arc(122, 818, 92, 120, 150, 240, 10, (255, 240, 205))

    # Sitting body, haunches spread, chest out.
    ellipse(300, 806, 214, 224, DOG_DK)
    ellipse(300, 820, 186, 204, DOG)
    ellipse(300, 852, 118, 150, MUZZLE)
    ellipse(148, 930, 96, 62, DOG)
    ellipse(452, 930, 96, 62, DOG)
    # Front legs planted, paws flat on the floor.
    rot_ellipse(228, 902, 44, 108, 6, DOG)
    rot_ellipse(376, 902, 44, 108, -6, DOG)
    ellipse(218, 992, 58, 28, DOG_LT)
    ellipse(388, 992, 58, 28, DOG_LT)
    for x in (196, 222, 366, 392):
        thick_line(x, 978, x, 1000, 6, DOG_DK)

    # Ears pinned back in alarm.
    rot_ellipse(112, 430, 62, 176, 18, EAR)
    rot_ellipse(508, 430, 62, 176, -18, EAR)
    rot_ellipse(126, 452, 36, 130, 18, (146, 90, 48))
    rot_ellipse(494, 452, 36, 130, -18, (146, 90, 48))

    # The huge innocent head.
    ellipse(310, 428, 228, 210, DOG)
    ellipse(310, 362, 192, 150, DOG_LT)
    ellipse(140, 516, 42, 25, (228, 152, 104))
    ellipse(480, 516, 42, 25, (228, 152, 104))

    # Muzzle pushed toward the cloth corner it is holding.
    ellipse(356, 548, 132, 86, MUZZLE)
    ellipse(408, 508, 48, 32, NOSE)
    ellipse(392, 497, 16, 9, (120, 96, 88))
    thick_line(408, 538, 430, 576, 7, (146, 104, 70))

    # Wide eyes rolled up toward the viewer: who, me?
    for cx in (222, 398):
        ellipse(cx, 392, 56, 66, WHITE)
        circle(cx - 6, 368, 25, INK)
        circle(cx - 15, 357, 9, WHITE)
        arc(cx, 384, 56, 66, 180, 360, 7, DOG_DK)
    # Brows raised as high as they go.
    arc(222, 318, 60, 34, 195, 340, 12, EAR)
    arc(398, 318, 60, 34, 200, 345, 12, EAR)
    arc(310, 282, 72, 26, 200, 340, 6, DOG_DK)


def grip_and_paw():
    # The cloth corner redrawn over the muzzle, clamped in the teeth:
    # a clear white sheet with a red border, bitten hard.
    polygon([(496, 580), (604, 526), (616, 612), (522, 652)], CLOTH_SH)
    polygon([(496, 572), (604, 518), (616, 604), (522, 644)], CLOTH)
    thick_line(512, 556, 606, 528, 9, CHECK)
    thick_line(528, 628, 612, 594, 9, CHECK)
    # Upper teeth biting down over the cloth, lower lip under it.
    for x in (478, 508, 538):
        polygon([(x, 566), (x + 26, 562), (x + 13, 600)], WHITE)
    arc(508, 598, 54, 30, 15, 150, 9, INK)

    # One paw raised in a shrug: not me, officer.
    rot_ellipse(540, 806, 40, 96, -32, DOG)
    ellipse(584, 724, 56, 62, DOG_LT)
    for dx, dy in ((-30, -34), (0, -44), (30, -34)):
        circle(584 + dx, 724 + dy, 17, DOG_LT)
    ellipse(584, 740, 19, 15, (196, 120, 108))
    for dx, dy in ((-30, -4), (0, -12), (30, -4)):
        ellipse(584 + dx, 724 + dy, 8, 11, (196, 120, 108))


def speech_bubble():
    # The alibi, in the dog's own words.
    ellipse(292, 104, 272, 86, INK)
    ellipse(292, 98, 272, 86, WHITE)
    polygon([(330, 168), (398, 158), (356, 238)], INK)
    polygon([(334, 162), (392, 153), (356, 226)], WHITE)
    draw_text("I WAS JUST", 292, 44, 4, INK)
    draw_text("STRAIGHTENING IT.", 292, 96, 4, INK)


def draw():
    background()
    table_and_cloth()
    sliding_dinner()
    floor_wreckage()
    dog()
    grip_and_paw()
    speech_bubble()


# ---------------------------------------------------------------- output

def encode_png():
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += _buf[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw()
    png = encode_png()
    assert W <= 1024 and H <= 1024, "image must be at most 1024x1024"
    assert len(png) <= 1024 * 1024, "image must be at most 1 MiB"

    written = []
    try:
        os.makedirs("/output", exist_ok=True)
        with open("/output/entry.png", "wb") as fh:
            fh.write(png)
        written.append("/output/entry.png")
    except OSError:
        pass
    os.makedirs("output", exist_ok=True)
    with open(os.path.join("output", "entry.png"), "wb") as fh:
        fh.write(png)
    written.append("output/entry.png")
    print("wrote %s (%dx%d, %d bytes)" % (", ".join(written), W, H, len(png)))


if __name__ == "__main__":
    main()
