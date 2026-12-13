#!/usr/bin/env python3
"""The Cat Is Innocent -- one single-frame visual joke, drawn in code.

Story in one glance: an empty fishbowl lies tipped on its side, a trail of
wet pawprints crosses the rug, and the (very much alive) goldfish is now
sitting in the cat's dinner bowl.  The cat sits primly beside it with a
halo, paws together, looking pointedly the other way.

Pure standard library, deterministic, no network.  Renders at 2x and
box-downsamples for anti-aliasing, then writes a PNG with zlib/struct.
Output: $MAKEFUN_OUTPUT_DIR/entry.png, else /output/entry.png.
"""

import math
import os
import struct
import zlib

SIZE = 1024
SS = 2  # supersampling factor

# palette
INK = (74, 44, 32)          # warm dark brown outlines
WALL_TOP = (250, 236, 205)
WALL_BOT = (244, 214, 160)
FLOOR = (38, 122, 120)
FLOOR_DK = (30, 100, 99)
BASEBOARD = (255, 250, 238)
RUG = (216, 84, 74)
RUG_RING = (250, 226, 180)
RUG_IN = (226, 104, 88)
SHADOW = (196, 70, 62)
CAT = (244, 140, 52)        # orange tabby
CAT_DK = (203, 98, 32)      # stripes
CAT_LT = (255, 176, 92)
CREAM = (255, 244, 222)     # muzzle / chest / paws
PINK = (250, 150, 150)
NOSE = (224, 92, 102)
GLASS = (186, 228, 240)
WATER = (86, 178, 224)
WATER_LT = (150, 214, 244)
PUDDLE = (120, 200, 236)
WET = (36, 110, 128)        # wet pawprints
BOWL_RED = (196, 48, 52)
BOWL_DK = (150, 32, 40)
FISH = (255, 122, 26)
FISH_DK = (224, 84, 16)
GOLD = (250, 196, 48)
GOLD_LT = (255, 226, 120)
GREEN = (64, 160, 84)
GREEN_DK = (42, 128, 64)
WHITE = (255, 255, 255)


class Canvas:
    def __init__(self, size, ss):
        self.size = size
        self.ss = ss
        self.w = size * ss
        self.h = size * ss
        self.pix = bytearray(self.w * self.h * 3)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        self.pix[i:i + n * 3] = bytes(color) * n

    def rect(self, x0, y0, x1, y1, color):
        s = self.ss
        for y in range(int(y0 * s), int(y1 * s)):
            self._span(y, int(x0 * s), int(x1 * s) - 1, color)

    def vgradient(self, y0, y1, top, bot):
        s = self.ss
        rows = int((y1 - y0) * s)
        for i in range(rows):
            t = i / max(1, rows - 1)
            c = tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3))
            self._span(int(y0 * s) + i, 0, self.w - 1, c)

    def ellipse(self, cx, cy, rx, ry, color):
        s = self.ss
        cx, cy, rx, ry = cx * s, cy * s, rx * s, ry * s
        y_lo, y_hi = int(cy - ry), int(cy + ry)
        for y in range(y_lo, y_hi + 1):
            t = (y - cy) / ry
            if abs(t) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - t * t)
            self._span(y, int(cx - dx), int(cx + dx), color)

    def ellipse_o(self, cx, cy, rx, ry, color, ow=7):
        self.ellipse(cx, cy, rx + ow, ry + ow, INK)
        self.ellipse(cx, cy, rx, ry, color)

    def rot_ellipse(self, cx, cy, rx, ry, deg, color):
        s = self.ss
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        ext = math.sqrt(rx * rx + ry * ry)
        x_lo, x_hi = int((cx - ext) * s), int((cx + ext) * s)
        y_lo, y_hi = int((cy - ext) * s), int((cy + ext) * s)
        for y in range(y_lo, y_hi + 1):
            dy = y / s - cy
            run_start = None
            for x in range(x_lo, x_hi + 2):
                inside = False
                if x <= x_hi:
                    dx = x / s - cx
                    u = dx * ca + dy * sa
                    v = -dx * sa + dy * ca
                    inside = (u / rx) ** 2 + (v / ry) ** 2 <= 1.0
                if inside and run_start is None:
                    run_start = x
                elif not inside and run_start is not None:
                    self._span(y, run_start, x - 1, color)
                    run_start = None

    def polygon(self, pts, color):
        s = self.ss
        ys = [p[1] for p in pts]
        y_lo, y_hi = int(min(ys) * s), int(max(ys) * s)
        n = len(pts)
        for y in range(y_lo, y_hi + 1):
            fy = y / s
            xs = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= fy < y2) or (y2 <= fy < y1):
                    xs.append(x1 + (fy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(y, int(xs[i] * s), int(xs[i + 1] * s), color)

    def line(self, x1, y1, x2, y2, width, color):
        dx, dy = x2 - x1, y2 - y1
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln * width / 2, dx / ln * width / 2
        self.polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                      (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
        self.ellipse(x1, y1, width / 2, width / 2, color)
        self.ellipse(x2, y2, width / 2, width / 2, color)

    def polyline(self, pts, width, color):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                       width, color)

    def polygon_o(self, pts, color, ow=7):
        self.polygon(pts, color)
        self.polyline(pts + [pts[0]], ow, INK)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color, rot=0):
        steps = max(12, int(abs(a1 - a0) * max(rx, ry) / 6))
        ra = math.radians(rot)
        ca, sa = math.cos(ra), math.sin(ra)
        for i in range(steps + 1):
            t = math.radians(a0 + (a1 - a0) * i / steps)
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            x = cx + ex * ca - ey * sa
            y = cy + ex * sa + ey * ca
            self.ellipse(x, y, width / 2, width / 2, color)

    def rrect(self, x0, y0, x1, y1, r, color):
        self.rect(x0 + r, y0, x1 - r, y1, color)
        self.rect(x0, y0 + r, x1, y1 - r, color)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.ellipse(cx, cy, r, r, color)

    def downsample(self):
        s, w, out = self.ss, self.w, bytearray(self.size * self.size * 3)
        area = s * s
        for y in range(self.size):
            for x in range(self.size):
                r = g = b = 0
                for dy in range(s):
                    base = ((y * s + dy) * w + x * s) * 3
                    for dx in range(s):
                        i = base + dx * 3
                        r += self.pix[i]
                        g += self.pix[i + 1]
                        b += self.pix[i + 2]
                o = (y * self.size + x) * 3
                out[o], out[o + 1], out[o + 2] = r // area, g // area, b // area
        return bytes(out)


def pawprint(c, cx, cy, scale, deg, color):
    """One paw: big pad plus three toes, rotated to the walking direction."""
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)

    def place(dx, dy):
        return cx + (dx * ca - dy * sa) * scale, cy + (dx * sa + dy * ca) * scale

    px, py = place(0, 8)
    c.rot_ellipse(px, py, 17 * scale, 13 * scale, deg, color)
    for dx, dy in ((-19, -9), (0, -15), (19, -9)):
        px, py = place(dx, dy)
        c.rot_ellipse(px, py, 8 * scale, 10 * scale, deg, color)


def draw():
    c = Canvas(SIZE, SS)

    # ---- room -------------------------------------------------------------
    c.vgradient(0, 724, WALL_TOP, WALL_BOT)
    c.rect(0, 724, SIZE, SIZE, FLOOR)
    for y in (792, 868, 948):
        c.rect(0, y, SIZE, y + 5, FLOOR_DK)
    c.rect(0, 700, SIZE, 728, BASEBOARD)
    c.rect(0, 724, SIZE, 730, INK)

    # rug
    c.ellipse(540, 892, 452, 112, RUG)
    c.ellipse(540, 892, 404, 92, RUG_RING)
    c.ellipse(540, 892, 356, 74, RUG_IN)

    # a framed portrait of the goldfish, knocked crooked on the wall
    def rect_pts(cx, cy, w, h, deg):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        return [(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)
                for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2),
                               (w / 2, h / 2), (-w / 2, h / 2))]

    frame = rect_pts(252, 268, 326, 244, -14)
    c.line(252, 104, frame[0][0] + 30, frame[0][1] + 6, 5, INK)
    c.line(252, 104, frame[1][0] - 30, frame[1][1] + 6, 5, INK)
    c.ellipse_o(252, 100, 10, 10, GOLD, 4)
    c.polygon_o(frame, (166, 106, 54), 8)
    c.polygon(rect_pts(252, 268, 288, 206, -14), CREAM)
    c.polygon(rect_pts(252, 268, 254, 174, -14), (146, 208, 224))
    c.polygon_o([(196, 268), (146, 232), (154, 268), (146, 304)], FISH_DK, 5)
    c.rot_ellipse(258, 262, 72, 40, -14, INK)
    c.rot_ellipse(258, 262, 65, 34, -14, FISH)
    c.ellipse(296, 244, 8, 8, INK)
    for bx_, by_, br in ((330, 206, 9), (352, 182, 7), (176, 330, 7)):
        c.ellipse_o(bx_, by_, br, br, WATER_LT, 3)

    # ---- spilled water + tipped fishbowl (left) ---------------------------
    c.ellipse(372, 806, 238, 50, WET)
    c.ellipse(372, 802, 232, 46, PUDDLE)
    c.ellipse(300, 790, 120, 24, WATER_LT)
    c.ellipse(520, 822, 90, 20, WATER_LT)

    # bowl body lying on its side
    c.ellipse_o(228, 622, 148, 148, GLASS, 8)
    c.ellipse(196, 690, 104, 62, WATER)          # dregs left inside
    c.ellipse(196, 664, 104, 30, WATER_LT)
    for gx, gy, gr, gc in ((140, 724, 13, FISH), (182, 736, 11, GOLD),
                           (224, 728, 12, GREEN), (262, 716, 10, PINK),
                           (116, 700, 10, GOLD), (300, 742, 11, FISH_DK),
                           (348, 770, 10, GOLD), (402, 788, 9, PINK)):
        c.ellipse_o(gx, gy, gr, gr * 0.8, gc, 3)
    # opening, facing right where the water escaped
    c.ellipse_o(348, 622, 40, 112, (226, 246, 252), 8)
    c.ellipse(348, 622, 24, 92, WATER_LT)
    # glass highlight
    c.arc(228, 622, 112, 112, 150, 215, 15, WHITE)
    # escaped plant, flopped in the puddle to the left of the dinner bowl
    c.polyline([(316, 748), (272, 788), (228, 806)], 11, GREEN_DK)
    c.polyline([(306, 770), (262, 806), (222, 826)], 9, GREEN)
    for lx, ly, la in ((252, 796, -28), (224, 820, 10)):
        c.rot_ellipse(lx, ly, 22, 10, la, GREEN)

    # ---- the cat (right), prim and blameless ------------------------------
    cx = 724
    # body
    c.ellipse_o(cx, 692, 188, 238, CAT, 8)
    c.ellipse(cx, 726, 104, 158, CREAM)          # chest / belly
    for sx, sy in ((cx - 146, 600), (cx - 156, 660), (cx + 146, 600),
                   (cx + 156, 660)):
        c.line(sx - 20, sy, sx + 20, sy + 9, 15, CAT_DK)

    # tail wrapped neatly around the base, in front of the body
    tail = [(cx + 196 * math.cos(math.radians(a)),
             862 + 82 * math.sin(math.radians(a)))
            for a in range(-6, 187, 6)]
    c.polyline(tail, 70, INK)
    c.polyline(tail, 54, CAT)
    for a in (24, 62, 118, 156):
        t = math.radians(a)
        px, py = cx + 196 * math.cos(t), 862 + 82 * math.sin(t)
        c.line(px - 19 * math.cos(t), py - 19 * math.sin(t),
               px + 19 * math.cos(t), py + 19 * math.sin(t), 14, CAT_DK)
    c.ellipse(cx + 192, 852, 25, 22, CREAM)       # pale tail tip

    # front legs, perfectly parallel, paws together
    for lx in (cx - 66, cx + 22):
        c.rrect(lx - 7, 648, lx + 51, 918, 26, INK)
        c.rrect(lx, 655, lx + 44, 912, 22, CAT)
    c.ellipse_o(cx - 44, 918, 46, 30, CREAM, 7)
    c.ellipse_o(cx + 44, 918, 46, 30, CREAM, 7)
    for tx in (cx - 60, cx - 30, cx + 28, cx + 58):
        c.line(tx, 900, tx, 928, 6, INK)
    # ...except the left paw is still wet, dripping onto the rug
    c.ellipse(cx - 52, 932, 30, 15, WATER)
    c.ellipse(cx - 52, 958, 8, 12, WATER)
    c.ellipse(cx - 52, 976, 22, 7, PUDDLE)

    # ears
    c.polygon_o([(cx - 148, 330), (cx - 128, 168), (cx - 28, 252)], CAT, 8)
    c.polygon_o([(cx + 148, 330), (cx + 128, 168), (cx + 28, 252)], CAT, 8)
    c.polygon([(cx - 122, 300), (cx - 112, 208), (cx - 56, 256)], PINK)
    c.polygon([(cx + 122, 300), (cx + 112, 208), (cx + 56, 256)], PINK)

    # head
    c.ellipse_o(cx, 392, 172, 158, CAT, 8)
    for dx in (-52, 0, 52):                      # forehead stripes
        c.line(cx + dx, 252, cx + dx, 300, 17, CAT_DK)
    for sx, sy, ex, ey in ((cx - 166, 420, cx - 116, 434),
                           (cx - 160, 472, cx - 114, 474),
                           (cx + 166, 420, cx + 116, 434),
                           (cx + 160, 472, cx + 114, 474)):
        c.line(sx, sy, ex, ey, 14, CAT_DK)
    c.ellipse(cx, 486, 92, 62, CREAM)            # muzzle
    c.ellipse(cx - 118, 470, 30, 20, PINK)       # cheeks
    c.ellipse(cx + 118, 470, 30, 20, PINK)

    # wide innocent eyes, looking up and away from the evidence
    for ex in (cx - 66, cx + 66):
        c.ellipse_o(ex, 392, 40, 48, WHITE, 6)
        c.ellipse(ex + 17, 372, 17, 21, INK)
        c.ellipse(ex + 23, 362, 6, 7, WHITE)
    c.arc(cx - 66, 330, 44, 26, 205, 335, 9, INK)   # raised brows
    c.arc(cx + 66, 330, 44, 26, 205, 335, 9, INK)

    # tiny nose and a very small, very innocent mouth
    c.polygon_o([(cx - 17, 462), (cx + 17, 462), (cx, 484)], NOSE, 4)
    c.arc(cx - 20, 492, 20, 15, 15, 165, 7, INK)
    c.arc(cx + 20, 492, 20, 15, 15, 165, 7, INK)

    # whiskers
    for sx, sy, ex, ey in ((cx - 84, 472, cx - 196, 448),
                           (cx - 86, 496, cx - 198, 502),
                           (cx + 84, 472, cx + 196, 448),
                           (cx + 86, 496, cx + 198, 502)):
        c.line(sx, sy, ex, ey, 6, INK)

    # halo, tilted just a little too casually, with innocent sparkles
    c.arc(cx, 150, 112, 30, 0, 360, 19, GOLD, rot=-9)
    c.arc(cx, 150, 112, 30, 150, 250, 8, GOLD_LT, rot=-9)
    for sx, sy, sr in ((cx - 168, 128, 20), (cx + 176, 104, 15),
                       (cx + 150, 196, 12)):
        c.polygon([(sx, sy - sr), (sx + sr * 0.32, sy - sr * 0.32),
                   (sx + sr, sy), (sx + sr * 0.32, sy + sr * 0.32),
                   (sx, sy + sr), (sx - sr * 0.32, sy + sr * 0.32),
                   (sx - sr, sy), (sx - sr * 0.32, sy - sr * 0.32)], GOLD)

    # ---- dinner bowl with the goldfish in it (centre front) ---------------
    bx, by = 452, 852
    c.ellipse(bx, by + 78, 150, 26, SHADOW)
    # bowl shell: half-ellipse body under an elliptical rim
    pts = [(bx + 158 * math.cos(math.radians(a)),
            by + 92 * math.sin(math.radians(a))) for a in range(0, 181, 6)]
    c.polygon_o(pts, BOWL_RED, 8)
    c.ellipse_o(bx, by, 158, 40, BOWL_DK, 8)
    c.ellipse(bx, by, 138, 31, WATER)
    c.ellipse(bx - 40, by - 6, 70, 15, WATER_LT)
    c.arc(bx, by + 34, 120, 52, 25, 155, 12, (232, 110, 110))

    # the goldfish, alive, relocated, staring at the cat
    fx, fy = bx + 6, by - 52
    c.polygon_o([(fx - 62, fy), (fx - 128, fy - 48), (fx - 116, fy),
                 (fx - 128, fy + 48)], FISH_DK, 6)
    c.rot_ellipse(fx, fy, 86, 48, -8, INK)
    c.rot_ellipse(fx, fy, 79, 42, -8, FISH)
    c.rot_ellipse(fx - 6, fy - 44, 34, 17, -24, FISH_DK)   # dorsal fin
    c.rot_ellipse(fx + 8, fy + 26, 30, 14, 32, FISH_DK)    # side fin
    c.arc(fx + 34, fy, 30, 34, -70, 70, 7, FISH_DK)        # gill
    c.ellipse_o(fx + 52, fy - 14, 14, 14, WHITE, 4)
    c.ellipse(fx + 57, fy - 14, 7, 7, INK)                 # eye on the cat
    c.ellipse(fx + 78, fy + 12, 9, 11, INK)                # shocked O mouth
    for dx, dy, r in ((fx - 104, fy - 70, 10), (fx - 76, fy - 96, 7)):
        c.ellipse_o(dx, dy, r, r, WATER_LT, 4)
    for dx, dy in ((bx - 118, by - 26), (bx + 128, by - 20)):
        c.ellipse(dx, dy, 9, 14, WATER)                    # splashes

    # ---- wet pawprint trail: puddle -> across the rug -> the wet paw ------
    pawprint(c, 238, 866, 0.95, 80, WET)
    trail = [(316, 946, 82), (420, 970, 86), (524, 946, 80),
             (614, 968, 84), (664, 952, 78)]
    for px, py, pa in trail:
        pawprint(c, px, py, 1.12, pa, WET)

    return c


def write_png(path, size, rgb):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = bytearray()
    stride = size * 3
    for y in range(size):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    canvas = draw()
    path = os.path.join(out_dir, "entry.png")
    n = write_png(path, SIZE, canvas.downsample())
    print(f"wrote {path} ({SIZE}x{SIZE}, {n} bytes)")


if __name__ == "__main__":
    main()
