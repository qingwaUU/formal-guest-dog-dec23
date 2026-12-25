#!/usr/bin/env python3
"""Nose Witness.

One gag, huge: a giant guilty dog face fills the frame with the
snowman's carrot nose clamped in its teeth, side-eyeing the
noseless snowman behind it.  Pure Python standard library only;
flat shapes encoded as a PNG by hand (no Pillow).
Writes output/entry.png (and /output/entry.png when available).
"""
import math, os, struct, zlib

W = H = 1024
px = bytearray(W * H * 3)

def set_px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i], px[i+1], px[i+2] = c

def fill(c):
    for i in range(0, len(px), 3):
        px[i], px[i+1], px[i+2] = c

def ellipse(cx, cy, rx, ry, c):
    for y in range(int(cy-ry), int(cy+ry)+1):
        t = 1 - ((y-cy)/ry) ** 2
        if t < 0: continue
        dx = int(rx * math.sqrt(t))
        for x in range(int(cx-dx), int(cx+dx)+1):
            set_px(x, y, c)

def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)

def rect(x0, y0, x1, y1, c):
    for y in range(y0, y1):
        for x in range(x0, x1):
            set_px(x, y, c)

def poly(pts, c):
    ys = [p[1] for p in pts]
    for y in range(min(ys), max(ys)+1):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]; x2, y2 = pts[(i+1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y-y1) * (x2-x1) / (y2-y1))
        nodes.sort()
        for i in range(0, len(nodes)-1, 2):
            for x in range(int(nodes[i]), int(nodes[i+1])+1):
                set_px(x, y, c)

def line(x1, y1, x2, y2, w, c):
    steps = max(abs(x2-x1), abs(y2-y1), 1)
    for s in range(steps+1):
        t = s / steps
        circle(int(x1+(x2-x1)*t), int(y1+(y2-y1)*t), max(w//2, 1), c)

def arc(cx, cy, r, a0, a1, w, c):
    for s in range(241):
        a = a0 + (a1-a0) * s / 240
        circle(int(cx+r*math.cos(a)), int(cy+r*math.sin(a)), max(w//2, 1), c)

# palette
NAVY=(18,52,74); SNOW=(245,248,252); WHITE=(255,255,255)
TAN=(214,154,92); TAN_D=(176,116,62); CREAM=(250,230,200)
BROWN=(96,58,32); BLACK=(28,24,24); ORANGE=(244,124,32)
ORANGE_D=(205,92,20); GREEN=(46,140,72); RED=(205,40,44)
GOLD=(248,196,64); PINK=(238,150,150)

def draw():
    fill(NAVY)
    # sparse snow dots
    for i in range(90):
        x = (i*173) % W; y = (i*271) % 760
        circle(x, y, 4 + (i % 3)*2, (200,224,240))
    ellipse(512, 1080, 760, 300, SNOW)          # snow ground

    # ---- snowman (background right), NO nose ----
    circle(820, 760, 175, SNOW)                # body
    circle(820, 760, 175, SNOW)
    ellipse(820, 760, 175, 175, (232,240,248))
    circle(820, 500, 128, SNOW)                # head
    # Santa hat, tilted
    poly([(712,438),(905,392),(862,300),(760,330)], RED)
    ellipse(812, 420, 118, 34, WHITE)
    circle(882, 302, 42, WHITE)
    # coal eyes + dotted mouth, blank where nose was
    circle(778, 492, 13, BLACK); circle(862, 492, 13, BLACK)
    for dx, dy in [(-42,52),(-16,64),(14,64),(40,50)]:
        circle(820+dx, 500+dy, 8, BLACK)
    # red scarf
    ellipse(820, 622, 122, 36, RED)
    rect(880, 630, 946, 790, RED)
    rect(880, 748, 946, 772, GOLD)
    # stick arm pointing accusingly at the dog
    line(700, 720, 560, 620, 16, BROWN)
    line(560, 620, 512, 588, 12, BROWN)
    line(560, 620, 520, 646, 12, BROWN)
    # coal buttons
    circle(820, 720, 15, BLACK); circle(820, 792, 15, BLACK)

    # ---- DOG: giant head, left/centre ----
    # flat guilty ears
    ellipse(150, 560, 105, 250, BROWN)
    ellipse(600, 560, 105, 250, BROWN)
    ellipse(165, 580, 58, 190, TAN_D)
    ellipse(585, 580, 58, 190, TAN_D)
    # head
    ellipse(375, 520, 285, 300, TAN)
    ellipse(375, 300, 200, 120, TAN)
    # forehead patch (small, high)
    ellipse(375, 290, 85, 60, CREAM)
    # muzzle
    ellipse(375, 660, 195, 145, CREAM)
    # nose
    ellipse(375, 590, 72, 52, BLACK)
    ellipse(348, 572, 22, 14, (90,90,95))
    # mouth line (tight, guilty)
    arc(375, 640, 95, math.radians(25), math.radians(155), 12, BROWN)

    # red collar + gold bell (under the carrot)
    arc(375, 545, 292, math.radians(38), math.radians(142), 44, RED)
    circle(375, 848, 42, GOLD)
    circle(375, 862, 10, BROWN)
    line(347, 832, 403, 832, 8, BROWN)

    # ---- THE EVIDENCE: giant carrot clamped in teeth, diagonal ----
    # carrot body: thick end at mouth, tip down-left, drawn OVER collar
    poly([(368,652),(442,748),(58,972)], ORANGE)
    poly([(442,748),(58,972),(250,800)], ORANGE_D)
    # carrot ridges
    line(330, 730, 285, 790, 10, ORANGE_D)
    line(262, 792, 225, 842, 10, ORANGE_D)
    line(198, 850, 168, 892, 9, ORANGE_D)
    # green fronds poking from the mouth end
    for dx, dy in [(70,-70),(105,-38),(92,6)]:
        line(425, 688, 425+dx, 688+dy, 20, GREEN)
    # teeth biting over the carrot
    rect(330, 682, 366, 736, WHITE)
    rect(372, 690, 408, 744, WHITE)
    line(330, 736, 408, 744, 6, (200,200,200))

    # ---- guilty side-eye: pupils jammed toward the snowman ----
    ellipse(255, 450, 74, 88, WHITE)
    ellipse(495, 450, 74, 88, WHITE)
    circle(302, 462, 34, BLACK)     # pupil hard right
    circle(542, 462, 34, BLACK)
    circle(314, 448, 11, WHITE)
    circle(554, 448, 11, WHITE)
    # raised worried brows, slanted
    line(185, 352, 300, 322, 22, BROWN)
    line(440, 322, 555, 352, 22, BROWN)
    # cheek blush
    ellipse(180, 620, 52, 32, PINK)
    ellipse(575, 620, 52, 32, PINK)

    # (collar drawn earlier, under the carrot)

def save(path):
    raw = b"".join(b"\x00" + bytes(px[y*W*3:(y+1)*W*3]) for y in range(H))
    def chunk(t, d):
        return (struct.pack(">I", len(d)) + t + d
                + struct.pack(">I", zlib.crc32(t+d) & 0xffffffff))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    assert W <= 1024 and H <= 1024 and len(png) <= 1024*1024
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    print(path, f"{W}x{H}", len(png), "bytes")

if __name__ == "__main__":
    draw()
    here = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    saved = False
    if os.path.isdir(out_dir):
        try:
            save(os.path.join(out_dir, "entry.png"))
            saved = True
        except OSError:
            pass
    try:
        save(os.path.join(here, "output", "entry.png"))
        saved = True
    except OSError:
        pass
    if not saved:
        save(os.path.join(os.getcwd(), "entry.png"))
