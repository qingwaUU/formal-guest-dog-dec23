"""The Formal Guest.

A dog sits upright like a formal dinner guest at a wrecked Christmas
table: napkin bib tucked in, a glossy gravy bowtie and a perfectly
centred gravy moustache, a spotless empty plate, and the evidence
scattered all around it.

Pure Python standard library only.  The picture is drawn procedurally
with flat shapes (scanline span fills, so it stays fast) and encoded
as a PNG by hand.

Composition notes
-----------------
Expression first: the head takes up most of the frame, the eyes are
oversized with the pupils slid sideways, and the two glossy gravy
shapes -- moustache and bowtie -- are kept symmetrical and dead
centre so the punchline reads at thumbnail size.  Everything else is
evidence arranged around that still, polite centre: the spotless
empty plate in the foreground, the picked-clean carcass to one side,
the toppled gravy boat to the other, scattered vegetables, a trail
of pawprints in spilled sauce, and a drumstick stashed behind one
ear for later.  There is deliberately no cat and no caption: the
joke is that the manners are perfect and the table is not.

Rendering notes
---------------
Only ``math``, ``os``, ``struct`` and ``zlib`` are imported -- no
Pillow, so the script runs in a bare ``python3``.  Every primitive
(ellipse, rotated ellipse, polygon, thick line, arc) fills horizontal
spans with slice assignment, which keeps a full 1024x1024 render
well under a second without supersampling.  The PNG encoder writes a
single zlib-compressed IDAT with filter-0 scanlines.

Output goes to ``/output/entry.png`` when that directory is writable
(the scoring environment) and always to ``output/entry.png`` beside
the script, so running it in the repo just works.  Size limits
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

WALL_TOP = (24, 66, 50)
WALL_BOT = (35, 92, 66)
TREE = (17, 52, 38)
TREE_LT = (28, 78, 55)
GARLAND = (34, 105, 63)
GOLD = (232, 178, 74)
RED = (190, 44, 44)
CREAM = (250, 243, 226)
CLOTH = (246, 238, 220)
CLOTH_SH = (226, 212, 186)
RUNNER = (168, 38, 42)
DOG = (214, 156, 92)
DOG_DK = (166, 106, 56)
EAR = (122, 72, 38)
MUZZLE = (244, 219, 180)
NOSE = (52, 34, 30)
GRAVY = (107, 52, 18)
GRAVY_LT = (152, 84, 34)
BONE = (240, 231, 210)
PLATE = (255, 253, 248)
PLATE_SH = (206, 208, 204)
PEA = (86, 158, 62)
CARROT = (232, 118, 36)
CRAN = (176, 30, 48)
WHITE = (255, 255, 255)
INK = (40, 28, 24)


# ---------------------------------------------------------------- scene

def background():
    # Wall: gentle vertical gradient in bands.
    for y in range(0, 700):
        t = y / 700.0
        colour = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                       for i in range(3))
        _span(y, 0, W - 1, colour)
    rect(0, 700, W - 1, H - 1, WALL_BOT)

    # Christmas tree silhouettes at both edges.
    for cx, flip in ((86, 1), (938, -1)):
        for tier, (ty, half) in enumerate(((150, 62), (270, 92), (410, 122))):
            polygon([(cx, ty), (cx - half, ty + 190), (cx + half, ty + 190)],
                    TREE if tier % 2 == 0 else TREE_LT)
        rect(cx - 14, 590, cx + 14, 660, (92, 58, 34))
        for i, (ox, oy) in enumerate(((-30, 250), (34, 300), (-52, 390),
                                      (48, 440), (-20, 500), (66, 540),
                                      (-78, 560))):
            circle(cx + ox * flip, oy, 11, RED if i % 2 else GOLD)
            circle(cx + ox * flip - 3, oy - 3, 3, WHITE)

    # Garland swags across the top, with baubles and warm lights.
    for swag in range(3):
        x_start = -40 + swag * 360
        for i in range(25):
            t = i / 24.0
            x = x_start + t * 400
            y = 26 + math.sin(t * math.pi) * 74
            circle(x, y, 27, GARLAND)
            circle(x - 8, y - 8, 15, TREE_LT)
        for i in range(7):
            t = (i + 0.5) / 7.0
            x = x_start + t * 400
            y = 40 + math.sin(t * math.pi) * 74
            circle(x, y, 12, RED if i % 2 else GOLD)
            circle(x - 4, y - 4, 4, WHITE)
    for x, y in ((210, 170), (820, 160), (150, 640), (880, 640)):
        circle(x, y, 7, (255, 214, 130))


def drumstick_behind_ear():
    # The evidence stashed behind the viewer's-right ear: bone first,
    # then the meat, then the ear will cover the join.
    thick_line(758, 246, 838, 138, 26, BONE)
    circle(846, 128, 20, BONE)
    circle(822, 116, 18, BONE)
    rot_ellipse(782, 214, 52, 78, -34, (150, 82, 40))
    rot_ellipse(766, 196, 26, 44, -34, (186, 112, 58))
    ellipse(748, 172, 10, 18, (224, 160, 102))


def dog():
    # Ears, slightly back: long dark flaps angled away from the head.
    rot_ellipse(282, 372, 66, 178, 16, EAR)
    rot_ellipse(742, 372, 66, 178, -16, EAR)
    rot_ellipse(296, 392, 38, 132, 16, (146, 90, 48))
    rot_ellipse(728, 392, 38, 132, -16, (146, 90, 48))

    # Torso behind the table.
    ellipse(512, 700, 252, 210, DOG_DK)
    ellipse(512, 716, 168, 168, DOG)

    # Huge head: expression first.
    ellipse(512, 366, 244, 218, DOG)
    ellipse(512, 300, 206, 158, (226, 172, 108))
    # Cheek blush of embarrassment.
    ellipse(330, 452, 44, 26, (226, 150, 104))
    ellipse(694, 452, 44, 26, (226, 150, 104))

    # Muzzle.
    ellipse(512, 474, 136, 88, MUZZLE)
    ellipse(512, 440, 46, 30, NOSE)
    ellipse(496, 430, 15, 9, (120, 96, 88))

    # The gravy moustache: glossy, symmetrical, perfectly centred.
    rot_ellipse(456, 496, 64, 21, -16, GRAVY)
    rot_ellipse(568, 496, 64, 21, 16, GRAVY)
    rot_ellipse(452, 488, 36, 8, -16, GRAVY_LT)
    rot_ellipse(572, 488, 36, 8, 16, GRAVY_LT)
    ellipse(438, 484, 12, 5, (226, 178, 128))
    ellipse(586, 484, 12, 5, (226, 178, 128))

    # Stiff, polite little smile peeking out under the moustache.
    arc(512, 512, 58, 34, 25, 155, 9, INK)
    thick_line(512, 470, 512, 512, 7, (146, 104, 70))

    # Wide innocent eyes, pupils slid sideways (not at the viewer).
    for cx in (416, 608):
        ellipse(cx, 332, 58, 68, WHITE)
        ellipse(cx, 332, 58, 68, WHITE)
        circle(cx - 26, 340, 24, INK)
        circle(cx - 34, 330, 8, WHITE)
        arc(cx, 322, 58, 68, 180, 360, 7, DOG_DK)
    # Raised, worried brows.
    arc(416, 268, 62, 34, 195, 340, 11, EAR)
    arc(608, 268, 62, 34, 200, 345, 11, EAR)
    # Forehead worry creases.
    arc(512, 226, 70, 26, 200, 340, 6, DOG_DK)


def bib_and_bowtie():
    # White napkin bib tucked in at the neck, draped over the chest.
    polygon([(398, 548), (626, 548), (668, 748), (356, 748)], (216, 202, 178))
    polygon([(406, 544), (618, 544), (656, 738), (368, 738)], CREAM)
    # Red checked trim along the bottom edge.
    for i in range(7):
        x = 386 + i * 38
        polygon([(x, 700), (x + 20, 700), (x + 22, 730), (x + 2, 730)], RED)
    # Soft fold lines.
    thick_line(452, 566, 436, 700, 6, (228, 216, 192))
    thick_line(572, 566, 588, 700, 6, (228, 216, 192))
    thick_line(512, 640, 512, 700, 6, (228, 216, 192))

    # The gravy bowtie: two glossy wings and a knot, dead centre.
    polygon([(512, 606), (424, 564), (424, 648)], GRAVY)
    polygon([(512, 606), (600, 564), (600, 648)], GRAVY)
    polygon([(506, 600), (440, 578), (440, 606)], GRAVY_LT)
    polygon([(518, 600), (584, 578), (584, 606)], GRAVY_LT)
    circle(512, 606, 27, GRAVY)
    ellipse(502, 594, 10, 7, (226, 178, 128))
    ellipse(448, 586, 16, 6, (226, 178, 128))
    ellipse(576, 586, 16, 6, (226, 178, 128))
    # One drip escaping down the bib.
    thick_line(512, 630, 512, 662, 10, GRAVY)
    circle(512, 668, 9, GRAVY)


def table():
    # Tablecloth in perspective, red runner down the middle.
    polygon([(30, 668), (994, 668), (1024, 1024), (0, 1024)], CLOTH_SH)
    polygon([(44, 660), (980, 660), (1010, 1010), (14, 1010)], CLOTH)
    polygon([(402, 660), (622, 660), (712, 1010), (312, 1010)], RUNNER)
    polygon([(402, 660), (622, 660), (640, 730), (384, 730)], (188, 52, 56))
    # Cloth creases.
    thick_line(120, 700, 84, 980, 7, CLOTH_SH)
    thick_line(904, 700, 940, 980, 7, CLOTH_SH)


def spill(cx, cy, rx, ry):
    ellipse(cx, cy, rx, ry, GRAVY)
    ellipse(cx - rx * 0.3, cy - ry * 0.35, rx * 0.42, ry * 0.4, GRAVY_LT)
    ellipse(cx - rx * 0.45, cy - ry * 0.45, rx * 0.16, ry * 0.18,
            (226, 178, 128))


def carcass():
    # Picked-clean turkey carcass on a platter, viewer's left.
    ellipse(186, 826, 168, 58, PLATE_SH)
    ellipse(186, 816, 168, 58, PLATE)
    ellipse(186, 814, 128, 42, (236, 234, 226))
    spill(120, 838, 52, 16)
    # Bare ribcage: pale arcs over a picked-over body.  Bones get a
    # tan under-stroke first so they do not wash out on the cloth.
    ellipse(190, 782, 104, 52, (232, 214, 188))
    ellipse(190, 774, 88, 40, (214, 188, 154))
    for dx in (-64, -34, 0, 34, 64):
        arc(190 + dx, 792, 20, 48, 180, 360, 15, (196, 170, 132))
        arc(190 + dx, 792, 20, 48, 180, 360, 9, BONE)
    thick_line(100, 786, 282, 786, 16, (196, 170, 132))
    thick_line(100, 786, 282, 786, 10, BONE)
    # Remaining scraps of meat.
    ellipse(140, 758, 34, 18, (166, 102, 54))
    ellipse(238, 762, 28, 15, (150, 86, 44))
    # Drumstick bones poking out, knobs and all.
    for x1, y1, x2, y2 in ((112, 756, 58, 696), (268, 756, 322, 700)):
        thick_line(x1, y1, x2, y2, 24, (196, 170, 132))
        thick_line(x1, y1, x2, y2, 16, BONE)
    for cx, cy, r in ((52, 688, 19), (76, 682, 17), (330, 692, 19),
                      (306, 684, 17)):
        circle(cx, cy, r, (196, 170, 132))
        circle(cx, cy, r - 5, BONE)
    # A wishbone, pulled and discarded.
    polyline([(186, 728), (168, 690), (156, 666)], 14, (196, 170, 132))
    polyline([(186, 728), (206, 690), (220, 668)], 14, (196, 170, 132))
    polyline([(186, 728), (168, 690), (156, 666)], 8, BONE)
    polyline([(186, 728), (206, 690), (220, 668)], 8, BONE)


def gravy_boat():
    # Toppled gravy boat, viewer's right, still pouring.
    spill(826, 856, 150, 44)
    spill(716, 894, 74, 24)
    rot_ellipse(844, 784, 104, 52, 24, PLATE_SH)
    rot_ellipse(844, 776, 104, 52, 24, PLATE)
    rot_ellipse(838, 770, 76, 34, 24, GRAVY)
    rot_ellipse(820, 760, 40, 16, 24, GRAVY_LT)
    # Spout and handle: the handle is a proper loop, outlined so it
    # separates from the cloth, and the boat's foot kicks up behind.
    polygon([(748, 736), (696, 712), (742, 776)], PLATE)
    polygon([(748, 736), (696, 712), (724, 748)], PLATE_SH)
    arc(942, 754, 44, 54, -80, 115, 22, PLATE_SH)
    arc(942, 754, 44, 54, -80, 115, 13, PLATE)
    # The pour, frozen mid-glug: a wavy ribbon, not a stick.
    polyline([(716, 730), (704, 770), (714, 806), (700, 838)], 20, GRAVY)
    circle(698, 846, 20, GRAVY)
    polyline([(712, 744), (704, 776), (710, 804)], 7, GRAVY_LT)


def pawprint(cx, cy, scale, angle_deg):
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)

    def place(dx, dy):
        return cx + (dx * ca - dy * sa) * scale, cy + (dx * sa + dy * ca) * scale

    px, py = place(0, 10)
    rot_ellipse(px, py, 22 * scale, 17 * scale, angle_deg, GRAVY)
    for dx, dy in ((-24, -12), (0, -20), (24, -12)):
        tx, ty = place(dx, dy)
        rot_ellipse(tx, ty, 9 * scale, 13 * scale, angle_deg, GRAVY)


def scattered_food():
    peas = [(96, 918), (150, 952), (330, 918), (376, 956), (668, 934),
            (902, 948), (946, 902), (286, 872), (742, 962), (64, 872)]
    for x, y in peas:
        circle(x, y, 13, PEA)
        circle(x - 4, y - 4, 4, (150, 205, 110))
    carrots = [(238, 928, -24), (620, 902, 18), (866, 918, -14),
               (410, 972, 30), (120, 982, 12)]
    for x, y, ang in carrots:
        rot_ellipse(x, y, 34, 13, ang, CARROT)
        rot_ellipse(x - 8, y - 3, 18, 5, ang, (248, 160, 84))
    for x, y in ((196, 896), (452, 928), (578, 962), (788, 922),
                 (922, 976), (352, 986), (700, 868)):
        circle(x, y, 14, CRAN)
        circle(x - 5, y - 5, 4, (232, 130, 146))
    # A lone sprout, uneaten on principle.
    circle(300, 952, 20, (104, 166, 78))
    arc(300, 952, 14, 14, 0, 360, 5, (74, 128, 54))
    arc(300, 952, 7, 7, 0, 360, 4, (74, 128, 54))


def plate_and_paws():
    # Pawprints in spilled sauce, trailing across the bare cloth in
    # the foreground and up towards the dog's folded paws.  Kept clear
    # of the plate and the big spill so the trail actually reads.
    pawprint(168, 966, 1.0, 34)
    pawprint(258, 926, 0.95, 26)
    pawprint(318, 866, 0.9, 38)
    pawprint(362, 794, 0.85, 28)

    # The perfectly clean, empty plate.  Not a crumb.  Suspicious.
    ellipse(512, 866, 196, 74, (196, 190, 178))
    ellipse(512, 856, 196, 74, PLATE)
    ellipse(512, 854, 148, 52, (238, 240, 236))
    ellipse(512, 852, 140, 48, PLATE)
    arc(512, 852, 168, 62, 190, 320, 6, (255, 255, 255))
    ellipse(448, 830, 42, 10, WHITE)

    # Paws folded politely on the table edge, one over the other:
    # a darker underside for separation, toe bumps along the front
    # edge, and short toe grooves so they read as paws, not bread.
    rot_ellipse(440, 730, 72, 38, 16, (140, 88, 44))
    rot_ellipse(584, 730, 72, 38, -16, (140, 88, 44))
    rot_ellipse(446, 720, 66, 34, 16, DOG)
    rot_ellipse(578, 720, 66, 34, -16, DOG)
    for cx, cy in ((398, 738), (436, 748), (474, 746),
                   (550, 746), (588, 748), (626, 738)):
        circle(cx, cy, 17, DOG)
    for x in (417, 455, 569, 607):
        thick_line(x, 736, x, 756, 6, DOG_DK)
    # A tell-tale gravy smear on one paw, wiped across the toes.
    rot_ellipse(600, 736, 24, 9, -16, GRAVY)
    rot_ellipse(592, 732, 10, 4, -16, GRAVY_LT)


def draw():
    background()
    drumstick_behind_ear()
    dog()
    bib_and_bowtie()
    table()
    # The bib hem and bowtie sit above the table's back edge; redraw
    # the drip so the table does not swallow it.
    carcass()
    gravy_boat()
    scattered_food()
    plate_and_paws()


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
    # Preferred destination in the scoring environment.
    try:
        os.makedirs("/output", exist_ok=True)
        with open("/output/entry.png", "wb") as fh:
            fh.write(png)
        written.append("/output/entry.png")
    except OSError:
        pass
    # Always leave a local copy too, so running in the repo just works.
    os.makedirs("output", exist_ok=True)
    with open(os.path.join("output", "entry.png"), "wb") as fh:
        fh.write(png)
    written.append("output/entry.png")
    print("wrote %s (%dx%d, %d bytes)" % (", ".join(written), W, H, len(png)))


if __name__ == "__main__":
    main()
