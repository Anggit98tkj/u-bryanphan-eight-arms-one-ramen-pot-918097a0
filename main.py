#!/usr/bin/env python3
"""Eight Arms, One Ramen Pot.

Draws one square illustration with PIL: a focused octopus chef in a
headband running a busy ramen kitchen, all eight arms working at once.
Writes entry.png atomically to $MAKEFUN_OUTPUT_DIR (default /output).
No text, letters or numbers appear in the picture.
"""
import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

S = 2  # supersample factor, final image is 1024x1024
W = 1024 * S


def P(x, y):
    return (x * S, y * S)


def box(x0, y0, x1, y1):
    return [x0 * S, y0 * S, x1 * S, y1 * S]


def bez(p0, p1, p2, p3, n=60):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        x = u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0]
        y = u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    return pts


def thick_curve(d, pts, w0, w1, fill):
    """Tapered limb: overlapping circles along a curve."""
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        r = (w0 + (w1 - w0) * (i / max(n - 1, 1))) / 2
        d.ellipse(box(x - r, y - r, x + r, y + r), fill=fill)


def curve_line(d, pts, width, fill):
    d.line([P(x, y) for x, y in pts], fill=fill, width=max(1, int(width * S)),
           joint="curve")


# Palette: warm kitchen against deep teal shadow
INK = (52, 30, 34)
WALL_TOP = (38, 62, 66)
WALL_BOT = (84, 52, 44)
WOOD = (146, 90, 52)
WOOD_D = (104, 60, 36)
WOOD_L = (186, 124, 72)
SKIN = (238, 110, 96)
SKIN_D = (198, 74, 72)
SKIN_L = (252, 160, 138)
CREAM = (255, 240, 214)
BROTH = (248, 176, 84)
NOODLE = (252, 214, 130)
RED = (206, 52, 52)
TEAL = (44, 110, 112)
GREEN = (96, 176, 92)


def background(img, d, rng):
    # Vertical warm gradient wall
    for y in range(1024):
        t = y / 1024
        c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t) for i in range(3))
        d.line([P(0, y), P(1024, y)], fill=c, width=S)
    # Back wall tiles, subtle
    for gx in range(0, 1024, 86):
        d.line([P(gx, 120), P(gx, 640)], fill=(255, 220, 180, 13), width=2 * S)
    for gy in range(120, 650, 86):
        d.line([P(0, gy), P(1024, gy)], fill=(255, 220, 180, 11), width=2 * S)
    # Shelf with jars and stacked bowls, left and right of the chef
    for sx0, sx1 in ((28, 300), (724, 996)):
        d.rounded_rectangle(box(sx0, 236, sx1, 254), radius=6 * S, fill=WOOD_D)
        d.rounded_rectangle(box(sx0, 236, sx1, 244), radius=4 * S, fill=WOOD_L)
        x = sx0 + 18
        while x < sx1 - 44:
            kind = rng.randrange(3)
            if kind == 0:  # jar
                d.rounded_rectangle(box(x, 176, x + 42, 238), radius=10 * S,
                                    fill=rng.choice([(214, 164, 104), (168, 196, 178),
                                                     (222, 128, 96), (240, 214, 160)]))
                d.rounded_rectangle(box(x + 4, 162, x + 38, 182), radius=6 * S, fill=WOOD_D)
                d.ellipse(box(x + 9, 196, x + 24, 224), fill=(255, 246, 226, 120))
            elif kind == 1:  # stacked bowls
                for k in range(3):
                    yy = 238 - k * 20
                    d.pieslice(box(x, yy - 34, x + 58, yy + 16), 0, 180,
                               fill=rng.choice([TEAL, RED, (238, 232, 220)]))
                    d.ellipse(box(x, yy - 34, x + 58, yy - 20), fill=CREAM)
            else:  # bottle
                d.rounded_rectangle(box(x + 8, 182, x + 36, 238), radius=8 * S,
                                    fill=rng.choice([(96, 140, 96), (150, 84, 60)]))
                d.rectangle(box(x + 16, 160, x + 28, 186), fill=(70, 60, 52))
            x += rng.randrange(58, 76)
    # Hanging lanterns with glow
    glow = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for lx, ly, r in ((150, 104, 62), (512, 76, 74), (874, 104, 62)):
        gd.ellipse(box(lx - 190, ly - 190, lx + 190, ly + 190), fill=(255, 176, 84, 66))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(60 * S)))
    for lx, ly, r in ((150, 104, 62), (512, 76, 74), (874, 104, 62)):
        d.line([P(lx, 0), P(lx, ly - r)], fill=INK, width=4 * S)
        d.ellipse(box(lx - r, ly - r * 0.82, lx + r, ly + r * 0.82),
                  fill=(250, 166, 72), outline=(176, 92, 44), width=3 * S)
        for k in (-0.72, -0.42, 0, 0.42, 0.72):
            pts = bez((lx + k * r * 0.35, ly - r * 0.8),
                      (lx + k * r * 1.18, ly - r * 0.3),
                      (lx + k * r * 1.18, ly + r * 0.3),
                      (lx + k * r * 0.35, ly + r * 0.8))
            curve_line(d, pts, 2.5, (214, 116, 52))
        d.ellipse(box(lx - r * 0.34, ly - r * 0.46, lx - r * 0.02, ly + r * 0.1),
                  fill=(255, 224, 158))
        d.rectangle(box(lx - 16, ly + r * 0.82, lx + 16, ly + r * 0.82 + 12), fill=RED)
        for tx in range(-12, 15, 6):
            d.line([P(lx + tx, ly + r * 0.82 + 12), P(lx + tx, ly + r * 0.82 + 38)],
                   fill=RED, width=3 * S)


def steam(img, x, y, scale=1.0, alpha=170):
    """Soft blurred steam wisps composited onto the scene."""
    layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    for k, dx in enumerate((-24, 0, 24)):
        pts = []
        for i in range(41):
            t = i / 40
            pts.append((x + dx * scale + math.sin(t * 3.4 + k * 2.1) * 11 * scale
                        + t * 14 * scale,
                        y - t * 118 * scale))
        curve_line(ld, pts, 15 * scale, (255, 250, 240, int(alpha * 0.55)))
        curve_line(ld, pts, 7 * scale, (255, 255, 252, int(alpha * 0.8)))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(7 * S)))


def bowl(d, cx, cy, r, body=TEAL, broth=True, toppings=True, rng=None):
    """Ramen bowl seen slightly from above. cy is the rim centre."""
    d.ellipse(box(cx - r * 0.42, cy + r * 0.62, cx + r * 0.42, cy + r * 0.86), fill=INK)
    d.pieslice(box(cx - r, cy - r * 0.72, cx + r, cy + r * 0.78), 0, 180, fill=body)
    d.arc(box(cx - r, cy - r * 0.72, cx + r, cy + r * 0.78), 0, 180,
          fill=tuple(max(0, c - 42) for c in body), width=4 * S)
    # Decorative band and dots on the bowl body, no symbols
    d.arc(box(cx - r * 0.9, cy - r * 0.55, cx + r * 0.9, cy + r * 0.72), 18, 162,
          fill=CREAM, width=5 * S)
    for a in (38, 66, 90, 114, 142):
        px = cx + math.cos(math.radians(a)) * r * 0.78
        py = cy + math.sin(math.radians(a)) * r * 0.52
        d.ellipse(box(px - 6, py - 6, px + 6, py + 6), fill=CREAM)
    d.ellipse(box(cx - r, cy - r * 0.34, cx + r, cy + r * 0.34), fill=CREAM)
    if broth:
        d.ellipse(box(cx - r * 0.9, cy - r * 0.28, cx + r * 0.9, cy + r * 0.28), fill=BROTH)
        d.ellipse(box(cx - r * 0.62, cy - r * 0.18, cx + r * 0.2, cy + r * 0.12),
                  fill=(252, 198, 110))
        # Noodle swirls on the surface
        for k in range(5):
            yy = cy - r * 0.16 + k * r * 0.085
            pts = [(cx - r * 0.66 + i * r * 0.033,
                    yy + math.sin(i * 0.9 + k) * r * 0.03) for i in range(41)]
            curve_line(d, pts, 4.5, NOODLE)
        if toppings:
            # Egg half
            ex, ey = cx + r * 0.48, cy - r * 0.1
            d.ellipse(box(ex - r * 0.24, ey - r * 0.15, ex + r * 0.24, ey + r * 0.15),
                      fill=(255, 252, 244))
            d.ellipse(box(ex - r * 0.12, ey - r * 0.09, ex + r * 0.12, ey + r * 0.09),
                      fill=(250, 164, 44))
            # Pink swirl slice
            nx, ny = cx - r * 0.5, cy + r * 0.1
            d.ellipse(box(nx - r * 0.17, ny - r * 0.12, nx + r * 0.17, ny + r * 0.12),
                      fill=(255, 250, 246))
            d.arc(box(nx - r * 0.1, ny - r * 0.07, nx + r * 0.1, ny + r * 0.07),
                  0, 320, fill=(240, 110, 150), width=5 * S)
            # Green onion rings
            if rng:
                for _ in range(14):
                    gx = cx + rng.uniform(-0.55, 0.55) * r
                    gy = cy + rng.uniform(-0.16, 0.18) * r
                    d.ellipse(box(gx - 6, gy - 4, gx + 6, gy + 4), outline=GREEN, width=3 * S)


def arm(d, p0, p1, p2, p3, w0=54, w1=30):
    pts = bez(p0, p1, p2, p3)
    thick_curve(d, pts, w0 + 10, w1 + 8, SKIN_D)   # outline pass
    thick_curve(d, pts, w0, w1, SKIN)
    # Suckers along the underside
    for i in range(8, len(pts) - 4, 7):
        x, y = pts[i]
        r = 7.5 - 3 * i / len(pts)
        d.ellipse(box(x - r, y + 8 - r * 0.6, x + r, y + 8 + r * 0.6), fill=SKIN_L)
    return pts[-1]


def draw_scene():
    rng = random.Random(918097)
    img = Image.new("RGBA", (W, W), (40, 50, 54, 255))
    d = ImageDraw.Draw(img, "RGBA")
    background(img, d, rng)
    d = ImageDraw.Draw(img, "RGBA")

    # ---- Back arms first (behind body) ----
    # Arm 1: upper left, stirring the big stock pot with a ladle
    tip1 = arm(d, (392, 470), (270, 400), (196, 330), (176, 452))
    # Arm 2: left, lifting a noodle strainer dripping over the pot
    tip2 = arm(d, (372, 540), (228, 486), (126, 486), (96, 548))
    # Arm 6: upper right, chopsticks hoisting a tall noodle lift
    tip6 = arm(d, (640, 452), (770, 360), (842, 300), (838, 214))
    # Arm 8: far right, shaking seasoning over the serving bowl
    tip8 = arm(d, (656, 520), (812, 470), (918, 520), (922, 622))

    # ---- Octopus body ----
    # Mantle / head dome
    d.ellipse(box(330, 204, 698, 628), fill=SKIN_D)
    d.ellipse(box(340, 196, 688, 620), fill=SKIN)
    d.ellipse(box(392, 222, 512, 330), fill=(252, 170, 148, 150))
    d.ellipse(box(340, 196, 688, 620), outline=SKIN_D, width=5 * S)
    # Freckle spots
    for sx, sy, sr in ((404, 330, 13), (446, 286, 9), (618, 318, 11), (588, 262, 8),
                       (388, 420, 9), (640, 430, 10)):
        d.ellipse(box(sx - sr, sy - sr, sx + sr, sy + sr), fill=(226, 92, 84))
    # Apron front
    d.pieslice(box(392, 452, 636, 760), 0, 180, fill=(250, 244, 228))
    d.arc(box(392, 452, 636, 760), 0, 180, fill=(214, 198, 170), width=4 * S)
    d.line([P(430, 470), P(452, 402)], fill=(250, 244, 228), width=22 * S)
    d.line([P(598, 470), P(576, 402)], fill=(250, 244, 228), width=22 * S)
    d.rounded_rectangle(box(466, 646, 562, 716), radius=12 * S,
                        outline=(196, 178, 148), width=4 * S)
    # Pocket holds a folded towel and a spare spoon
    d.polygon([P(488, 652), P(516, 618), P(538, 652)], fill=TEAL)
    d.ellipse(box(528, 612, 552, 642), fill=(206, 212, 218))
    d.line([P(540, 638), P(540, 662)], fill=(170, 178, 186), width=7 * S)

    # Headband: a band across the forehead only, masked to the head shape
    # so the dome above stays skin coloured. Knot and tails on the right.
    for sway, drop in ((-6, 58), (26, 92)):
        pts = bez((652, 318), (716, 300 + sway), (744, 344 + sway),
                  (724, 318 + drop))
        thick_curve(d, pts, 30, 16, (214, 198, 170))
        thick_curve(d, pts, 24, 12, CREAM)
    band = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    bd = ImageDraw.Draw(band)
    bd.rectangle(box(340, 286, 688, 352), fill=CREAM)
    bd.rectangle(box(340, 286, 688, 302), fill=RED)
    bd.rectangle(box(340, 336, 688, 352), fill=RED)
    bd.ellipse(box(484, 290, 544, 348), fill=RED)  # plain red disc, no symbol
    bd.ellipse(box(500, 300, 528, 338), fill=(226, 84, 80))
    head_mask = Image.new("L", (W, W), 0)
    ImageDraw.Draw(head_mask).ellipse(box(340, 196, 688, 620), fill=255)
    band_mask = Image.new("L", (W, W), 0)
    ImageDraw.Draw(band_mask).rectangle(box(340, 286, 688, 352), fill=255)
    img.paste(band, (0, 0), ImageChops.darker(head_mask, band_mask))
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse(box(340, 196, 688, 620), outline=SKIN_D, width=5 * S)
    d.ellipse(box(632, 292, 684, 346), fill=CREAM, outline=(214, 198, 170), width=3 * S)
    d.ellipse(box(648, 306, 668, 332), fill=(232, 216, 190))

    # Face: focused, looking toward the noodle lift on the right
    # Determined brows
    curve_line(d, bez((412, 408), (448, 392), (478, 396), (496, 414)), 13, INK)
    curve_line(d, bez((612, 408), (578, 390), (548, 394), (530, 414)), 13, INK)
    # Eyes, big and glossy, pupils toward the action
    for ex in (456, 572):
        d.ellipse(box(ex - 40, 414, ex + 40, 492), fill=(255, 252, 248))
        d.ellipse(box(ex - 40, 414, ex + 40, 492), outline=INK, width=4 * S)
        d.ellipse(box(ex - 6, 430, ex + 34, 478), fill=INK)
        d.ellipse(box(ex + 8, 436, ex + 24, 454), fill=(255, 255, 255))
        d.ellipse(box(ex - 2, 460, ex + 10, 472), fill=(255, 255, 255))
    # Cheeks
    d.ellipse(box(392, 486, 452, 524), fill=(250, 138, 122, 190))
    d.ellipse(box(578, 486, 638, 524), fill=(250, 138, 122, 190))
    # Small open mouth of pure concentration, tongue peeking with effort
    d.ellipse(box(486, 508, 544, 560), fill=(122, 44, 48))
    d.ellipse(box(486, 508, 544, 560), outline=INK, width=4 * S)
    d.pieslice(box(496, 524, 534, 562), 0, 180, fill=(240, 130, 140))
    d.ellipse(box(496, 514, 522, 530), fill=(255, 252, 248))
    # Sweat drop flying off, humour of the rush
    for sx, sy, ss in ((330, 330, 1.0), (700, 356, 0.75)):
        d.polygon([P(sx, sy - 26 * ss), P(sx - 15 * ss, sy + 12 * ss),
                   P(sx + 15 * ss, sy + 12 * ss)], fill=(150, 214, 240))
        d.ellipse(box(sx - 15 * ss, sy - 2 * ss, sx + 15 * ss, sy + 26 * ss),
                  fill=(150, 214, 240))
        d.ellipse(box(sx - 8 * ss, sy + 2 * ss, sx - 1 * ss, sy + 14 * ss),
                  fill=(226, 246, 255))

    # ---- Front arms ----
    # Arm 3: left front, holding a bowl to catch noodles
    tip3 = arm(d, (386, 612), (292, 660), (238, 700), (252, 742))
    # Arm 4: centre, chopping spring onions on a board
    tip4 = arm(d, (462, 646), (430, 716), (436, 756), (470, 782))
    # Arm 5: right centre, tongs placing an egg with care
    tip5 = arm(d, (584, 640), (640, 700), (664, 724), (700, 736))
    # Arm 7: right front, presenting a finished bowl on a tray
    tip7 = arm(d, (636, 606), (744, 664), (812, 700), (846, 730))

    # ---- Counter ----
    d.rectangle(box(0, 792, 1024, 1024), fill=WOOD)
    d.rectangle(box(0, 772, 1024, 806), fill=WOOD_L)
    d.rectangle(box(0, 772, 1024, 782), fill=(214, 158, 96))
    for px in range(40, 1024, 164):
        d.rounded_rectangle(box(px, 838, px + 124, 986), radius=10 * S,
                            outline=WOOD_D, width=5 * S)
    for _ in range(46):  # wood grain
        gy = rng.uniform(816, 1010)
        gx = rng.uniform(0, 900)
        curve_line(d, [(gx, gy), (gx + 60, gy + rng.uniform(-4, 4)),
                       (gx + 120, gy)], 2.5, (120, 72, 40, 110))

    # ---- Big stock pot, left, arm 1 stirring ----
    d.ellipse(box(48, 560, 316, 640), fill=(88, 92, 100))
    d.rectangle(box(48, 600, 316, 772), fill=(122, 128, 138))
    d.pieslice(box(48, 700, 316, 806), 0, 180, fill=(122, 128, 138))
    d.rectangle(box(48, 600, 92, 772), fill=(156, 162, 172))
    d.ellipse(box(48, 560, 316, 640), fill=(196, 202, 210))
    d.ellipse(box(66, 570, 298, 630), fill=BROTH)
    d.ellipse(box(96, 578, 230, 616), fill=(252, 200, 112))
    for k in range(4):  # swirling surface noodles
        d.arc(box(96 + k * 18, 578 + k * 5, 268 - k * 18, 624 - k * 5),
              200, 520, fill=NOODLE, width=5 * S)
    d.arc(box(28, 624, 92, 700), 90, 270, fill=(88, 92, 100), width=12 * S)
    d.arc(box(272, 624, 336, 700), 270, 90, fill=(88, 92, 100), width=12 * S)
    # Ladle from arm 1 tip into the broth, splash droplets
    d.line([P(tip1[0], tip1[1]), P(196, 596)], fill=WOOD_D, width=13 * S)
    d.ellipse(box(158, 584, 234, 624), fill=(170, 176, 186))
    d.ellipse(box(170, 590, 222, 616), fill=BROTH)
    for dx, dy in ((-38, -22), (30, -34), (58, -8), (-62, 2)):
        d.ellipse(box(196 + dx - 7, 590 + dy - 7, 196 + dx + 7, 590 + dy + 7),
                  fill=(252, 200, 112))
    steam(img, 182, 556, 1.15, 150)

    # Arm 2 strainer with noodles, dripping
    sx, sy = tip2
    d.line([P(sx, sy), P(sx + 54, sy + 34)], fill=WOOD_D, width=11 * S)
    d.pieslice(box(sx + 16, sy + 6, sx + 150, sy + 96), 0, 180, fill=(104, 110, 122))
    d.arc(box(sx + 16, sy + 6, sx + 150, sy + 96), 0, 180, fill=(70, 76, 88), width=5 * S)
    for gx in range(int(sx + 30), int(sx + 140), 14):
        d.line([P(gx, sy + 34), P(gx, sy + 66)], fill=(70, 76, 88), width=3 * S)
    d.ellipse(box(sx + 16, sy - 8, sx + 150, sy + 40), fill=NOODLE)
    d.ellipse(box(sx + 16, sy - 8, sx + 150, sy + 40), outline=(222, 176, 92), width=3 * S)
    for k in range(6):
        pts = [(sx + 34 + k * 18 + math.sin(i * 0.8 + k) * 5, sy + 22 + i * 3)
               for i in range(12)]
        curve_line(d, pts, 4.5, (240, 196, 104))
    for dx in (36, 70, 104, 132):  # drips
        d.line([P(sx + dx, sy + 78), P(sx + dx, sy + 108)], fill=(252, 214, 140), width=5 * S)
        d.ellipse(box(sx + dx - 5, sy + 104, sx + dx + 5, sy + 118), fill=(252, 214, 140))

    # Arm 3 bowl catching a noodle stream from above
    bowl(d, 252, 728, 92, body=RED, rng=rng)
    steam(img, 252, 690, 0.7, 140)

    # Chopping board, arm 4 knife mid chop, onion rings flying
    d.rounded_rectangle(box(368, 756, 584, 796), radius=12 * S, fill=(222, 182, 124))
    d.rounded_rectangle(box(368, 756, 584, 768), radius=6 * S, fill=(240, 204, 150))
    for k in range(5):  # spring onion stalks
        yy = 764 + k * 6
        d.line([P(398, yy), P(520, yy - 4)], fill=GREEN, width=7 * S)
        d.line([P(398, yy), P(452, yy - 2)], fill=(226, 244, 214), width=7 * S)
    for _ in range(16):
        gx, gy = rng.uniform(470, 566), rng.uniform(726, 766)
        d.ellipse(box(gx - 8, gy - 5, gx + 8, gy + 5), outline=GREEN, width=4 * S)
    # Knife held by arm 4 tip
    kx, ky = tip4
    d.line([P(kx, ky), P(kx + 34, ky - 26)], fill=WOOD_D, width=14 * S)
    d.polygon([P(kx + 30, ky - 34), P(kx + 118, ky - 8), P(kx + 112, ky + 8),
               P(kx + 34, ky - 6)], fill=(206, 212, 220))
    d.line([P(kx + 36, ky - 4), P(kx + 110, ky + 6)], fill=(240, 244, 248), width=4 * S)

    # Centre serving bowl, arm 5 tongs lowering an egg
    bowl(d, 700, 742, 96, body=TEAL, rng=rng)
    steam(img, 700, 700, 0.75, 145)
    tx, ty = tip5
    d.line([P(tx, ty), P(726, 690)], fill=(170, 176, 186), width=8 * S)
    d.line([P(tx + 14, ty + 10), P(748, 694)], fill=(170, 176, 186), width=8 * S)
    d.ellipse(box(716, 676, 762, 712), fill=(255, 252, 244))
    d.ellipse(box(730, 684, 750, 704), fill=(250, 164, 44))

    # Arm 6: the great noodle lift, chopsticks high, strands to a bowl below
    cx6, cy6 = tip6
    d.line([P(cx6 - 26, cy6 + 44), P(cx6 + 44, cy6 - 58)], fill=WOOD_D, width=10 * S)
    d.line([P(cx6 + 8, cy6 + 52), P(cx6 + 74, cy6 - 44)], fill=WOOD_D, width=10 * S)
    # Strands fall all the way into the tray bowl arm 7 presents below,
    # so the lift, the tray and the seasoning all meet in one bowl.
    for k in range(9):
        x0 = cx6 - 18 + k * 9
        pts = [(x0 + math.sin(i * 0.42 + k * 0.9) * 6.5, cy6 + 30 + i * 16.5)
               for i in range(28)]
        curve_line(d, pts, 5.5, NOODLE if k % 2 else (240, 196, 104))
    # A narutomaki slice and an egg riding the lift, pure humour
    d.ellipse(box(cx6 - 66, cy6 + 120, cx6 - 22, cy6 + 156), fill=(255, 250, 246))
    d.arc(box(cx6 - 56, cy6 + 128, cx6 - 32, cy6 + 148), 0, 320,
          fill=(240, 110, 150), width=6 * S)
    steam(img, 846, 676, 0.7, 130)

    # Arm 7 tray with a finished bowl, presented to the viewer
    d.ellipse(box(742, 748, 962, 792), fill=WOOD_D)
    d.ellipse(box(742, 740, 962, 784), fill=WOOD)
    bowl(d, 852, 724, 82, body=RED, rng=rng)
    steam(img, 852, 688, 0.65, 150)

    # Arm 8 seasoning shaker raining specks onto the tray bowl
    hx, hy = tip8
    d.rounded_rectangle(box(hx - 26, hy - 58, hx + 26, hy + 6), radius=12 * S,
                        fill=(240, 214, 160), outline=WOOD_D, width=4 * S)
    d.rectangle(box(hx - 26, hy - 58, hx + 26, hy - 38), fill=RED)
    for _ in range(26):
        gx = hx + rng.uniform(-52, 10)
        gy = hy + rng.uniform(14, 92)
        d.ellipse(box(gx - 3.5, gy - 3.5, gx + 3.5, gy + 3.5), fill=(70, 120, 66))

    # Foreground: two small customers seen from behind at the counter,
    # a cat with raised paws and a round bird, waiting eagerly.
    # Cat, bottom left
    d.ellipse(box(64, 884, 236, 1050), fill=(92, 76, 88))
    d.polygon([P(88, 916), P(104, 852), P(142, 900)], fill=(92, 76, 88))
    d.polygon([P(212, 916), P(196, 852), P(158, 900)], fill=(92, 76, 88))
    d.polygon([P(100, 904), P(108, 872), P(130, 898)], fill=(240, 170, 180))
    d.polygon([P(200, 904), P(192, 872), P(170, 898)], fill=(240, 170, 180))
    d.ellipse(box(226, 884, 268, 946), fill=(92, 76, 88))  # raised paw
    d.ellipse(box(238, 892, 258, 916), fill=(240, 170, 180))
    # Bird, bottom right
    d.ellipse(box(788, 892, 946, 1050), fill=(96, 150, 190))
    d.ellipse(box(838, 856, 896, 916), fill=(96, 150, 190))
    d.polygon([P(862, 884), P(906, 896), P(862, 908)], fill=(250, 176, 72))
    d.ellipse(box(790, 902, 834, 958), fill=(78, 128, 168))  # wing up
    # Small bowls in front of them on the counter edge
    bowl(d, 330, 812, 54, body=TEAL, rng=rng)
    bowl(d, 700, 816, 54, body=RED, rng=rng)
    steam(img, 330, 786, 0.45, 120)
    steam(img, 700, 790, 0.45, 120)

    # Warm vignette and central glow
    glow = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse(box(112, 60, 912, 860), fill=(255, 190, 100, 24))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(90 * S)))
    vig = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    vd.ellipse(box(-260, -200, 1284, 1224), outline=(30, 16, 18, 150), width=190 * S)
    img.alpha_composite(vig.filter(ImageFilter.GaussianBlur(80 * S)))

    return img.convert("RGB").resize((1024, 1024), Image.LANCZOS)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    img = draw_scene()
    tmp = os.path.join(out_dir, ".entry.png.tmp")
    img.save(tmp, "PNG", optimize=True)
    os.replace(tmp, os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
