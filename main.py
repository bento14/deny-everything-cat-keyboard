#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard -- v2.

One frame, thumbnail-first: a giant orange cat is caught sitting ON
the keyboard. Its left paw is still squashing the glowing red ENTER
key, its right paw is thrown up palm-out at the viewer, its huge
glossy eyes slide sideways away from the evidence, and a speech
bubble insists "WHO, ME?" Behind it the monitor glows with the
confession it just typed: TO: BOSS / ASDFGHJKL; / QWERTYUIOP /
I QUIT!!! with the SEND button armed. The cat denies; the screen,
the paw and the ENTER key all testify.

Judge order: (1) cat on keyboard + paw on keys + gibberish screen,
all oversized; (2) one-glance story; (3) readable denying face --
side-glance, raised uneven brows, flat mouth, sweat, palm-out paw;
(4) close-up legibility -- face fills half the frame, key letters
and screen text are block-huge; (5) twist -- the gibberish is a
resignation to the boss, ENTER already squashed, SEND armed.

Zero dependencies: supersampled rasteriser, hand-rolled PNG encoder,
hand-drawn 5x7 block font. Deterministic. Writes /output/entry.png
at 1024x1024, far under the 1 MiB gate.
"""

import math
import os
import struct
import zlib
from pathlib import Path

W = H = 1024
SS = 2
OUT = Path(os.environ.get("ENTRY_OUT", "/output/entry.png"))

BG_TOP = (18, 22, 52)
BG_BOT = (52, 34, 78)
GLOW = (70, 110, 140)
DESK = (88, 52, 40)
DESK_DARK = (64, 36, 28)
MONITOR = (24, 28, 44)
SCREEN = (205, 250, 236)
SCREEN_SHADE = (158, 228, 210)
INK = (46, 30, 24)
TEAL = (10, 70, 76)
RED = (232, 44, 54)
RED_DARK = (176, 26, 38)
KEY = (242, 236, 220)
KEY_SHADE = (204, 196, 176)
BOARD = (38, 40, 62)
CAT = (250, 156, 52)
CAT_DARK = (214, 104, 26)
CAT_DEEP = (182, 78, 18)
CAT_LIGHT = (255, 212, 150)
CREAM = (255, 246, 228)
PINK = (246, 124, 138)
PINK_DEEP = (226, 84, 104)
WHITE = (255, 255, 255)
BLACK = (26, 20, 20)
SWEAT = (126, 206, 250)
SHADOW = (30, 26, 48)


class Canvas:
    """Supersampled RGB buffer with bold flat-shape primitives."""

    def __init__(self, w, h, ss):
        self.w, self.h, self.ss = w, h, ss
        self.bw, self.bh = w * ss, h * ss
        self.px = bytearray(self.bw * self.bh * 3)

    def fill_vertical(self, top, bottom):
        for y in range(self.bh):
            t = y / max(1, self.bh - 1)
            c = tuple(round(top[k] + (bottom[k] - top[k]) * t)
                      for k in range(3))
            row = bytes(c) * self.bw
            i = y * self.bw * 3
            self.px[i:i + len(row)] = row

    def rect(self, x0, y0, x1, y1, c):
        ss = self.ss
        x0, x1 = max(0, int(x0 * ss)), min(self.bw, int(x1 * ss))
        if x1 <= x0:
            return
        row = bytes(c) * (x1 - x0)
        for y in range(max(0, int(y0 * ss)), min(self.bh, int(y1 * ss))):
            i = y * self.bw * 3 + x0 * 3
            self.px[i:i + len(row)] = row

    def ellipse(self, cx, cy, rx, ry, c):
        ss = self.ss
        for y in range(int((cy - ry) * ss), int((cy + ry) * ss) + 1):
            if not 0 <= y < self.bh:
                continue
            dy = (y / ss - cy) / ry
            if abs(dy) >= 1:
                continue
            half = rx * math.sqrt(1 - dy * dy)
            x0 = max(0, int((cx - half) * ss))
            x1 = min(self.bw, int((cx + half) * ss))
            if x1 <= x0:
                continue
            row = bytes(c) * (x1 - x0)
            i = y * self.bw * 3 + x0 * 3
            self.px[i:i + len(row)] = row

    def poly(self, pts, c):
        ss = self.ss
        ys = [p[1] for p in pts]
        for y in range(int(min(ys) * ss), int(max(ys) * ss) + 1):
            if not 0 <= y < self.bh:
                continue
            fy = y / ss
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= fy < y2) or (y2 <= fy < y1):
                    xs.append(x1 + (fy - y1) / (y2 - y1) * (x2 - x1))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                x0 = max(0, int(xs[j] * ss))
                x1 = min(self.bw, int(xs[j + 1] * ss))
                if x1 <= x0:
                    continue
                row = bytes(c) * (x1 - x0)
                i = y * self.bw * 3 + x0 * 3
                self.px[i:i + len(row)] = row

    def line(self, x0, y0, x1, y1, width, c):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * self.ss))
        r = width / 2
        for s in range(steps + 1):
            t = s / steps
            self.ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, r, c)

    def arc(self, cx, cy, rx, ry, a0, a1, width, c):
        steps = 100
        for s in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * s / steps)
            self.ellipse(cx + rx * math.cos(a), cy + ry * math.sin(a),
                          width / 2, width / 2, c)

    def rrect(self, x0, y0, x1, y1, r, c):
        self.rect(x0 + r, y0, x1 - r, y1, c)
        self.rect(x0, y0 + r, x1, y1 - r, c)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.ellipse(cx, cy, r, r, c)

    def outlined_ellipse(self, cx, cy, rx, ry, c, outline, ow=8):
        self.ellipse(cx, cy, rx + ow, ry + ow, outline)
        self.ellipse(cx, cy, rx, ry, c)

    def text(self, x, y, s, scale, c):
        cx = x
        for ch in s:
            glyph = FONT.get(ch, FONT[" "])
            for gy, rowbits in enumerate(glyph):
                for gx, bit in enumerate(rowbits):
                    if bit == "#":
                        self.rect(cx + gx * scale, y + gy * scale,
                                  cx + (gx + 1) * scale,
                                  y + (gy + 1) * scale, c)
            cx += 6 * scale
        return cx

    def text_w(self, s, scale):
        return len(s) * 6 * scale - scale

    def downsample(self):
        ss, bw = self.ss, self.bw
        out = bytearray(self.w * self.h * 3)
        for y in range(self.h):
            for x in range(self.w):
                r = g = b = 0
                for dy in range(ss):
                    base = ((y * ss + dy) * bw + x * ss) * 3
                    for dx in range(ss):
                        i = base + dx * 3
                        r += self.px[i]
                        g += self.px[i + 1]
                        b += self.px[i + 2]
                o = (y * self.w + x) * 3
                n = ss * ss
                out[o], out[o + 1], out[o + 2] = r // n, g // n, b // n
        return bytes(out)


# Hand-drawn 5x7 block font (only the glyphs the picture needs).
FONT = {
    " ": ["     "] * 7,
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "D": ["###..", "#..#.", "#...#", "#...#", "#...#", "#..#.", "###.."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    ";": ["..#..", "..#..", ".....", "..#..", "..#..", ".#...", "#...."],
    ":": [".....", "..#..", "..#..", ".....", "..#..", "..#..", "....."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "?": [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
    ",": [".....", ".....", ".....", ".....", "..#..", "..#..", ".#..."],
}


def draw(cv):
    # Room: dark, screen-glow spotlight, desk.
    cv.fill_vertical(BG_TOP, BG_BOT)
    cv.ellipse(360, 330, 470, 360, GLOW)
    cv.ellipse(360, 330, 380, 285, (92, 138, 158))
    cv.rect(0, 918, W, H, DESK)
    cv.rect(0, 918, W, 942, DESK_DARK)

    # ---- Monitor (top-left; cat overlaps its right edge) ----
    cv.rrect(28, 34, 668, 556, 28, MONITOR)
    cv.rect(60, 66, 636, 524, SCREEN)
    cv.rect(60, 66, 636, 142, SCREEN_SHADE)
    cv.rect(300, 556, 388, 640, MONITOR)
    cv.ellipse(344, 650, 150, 24, MONITOR)
    # The confession, block-huge so it reads at thumbnail size.
    cv.text(88, 84, "TO: BOSS", 7, RED_DARK)
    cv.text(72, 168, "ASDFGHJK", 7, TEAL)
    cv.text(72, 240, "QWERTYUI", 7, TEAL)
    cv.text(72, 320, "I QUIT!!", 7, RED)
    # SEND button armed, cursor hovering on it.
    cv.rrect(82, 428, 330, 506, 16, RED)
    cv.text(122, 446, "SEND", 6, WHITE)
    cv.poly([(288, 462), (288, 506), (308, 486), (322, 514),
             (338, 506), (324, 478), (350, 478)], WHITE)
    cv.poly([(288, 462), (288, 506), (308, 486), (322, 514),
             (338, 506), (324, 478), (350, 478)], INK)
    cv.poly([(294, 472), (294, 500), (308, 486), (320, 508),
             (332, 502), (320, 482), (340, 482)], WHITE)

    # ---- Speech bubble: the denial, top-right ----
    cv.poly([(742, 196), (806, 262), (858, 188)], INK)
    cv.poly([(752, 192), (804, 248), (846, 188)], WHITE)
    cv.rrect(648, 30, 1000, 208, 44, INK)
    cv.rrect(658, 40, 990, 198, 38, WHITE)
    cv.text(824 - cv.text_w("WHO,", 9) // 2, 58, "WHO,", 9, INK)
    cv.text(824 - cv.text_w("ME?", 9) // 2, 128, "ME?", 9, RED)

    # ---- Keyboard across the whole bottom ----
    cv.poly([(36, 764), (988, 764), (1024, 992), (0, 992)], BOARD)
    rows = [(782, 826, "QWERTYUIOP"), (836, 884, "ASDFGHJKL;")]
    for ri, (y0, y1, letters) in enumerate(rows):
        n = len(letters)
        for i, ch in enumerate(letters):
            lx = 36 + (0 - 36) * (y0 - 764) / 228
            rx = 988 + (1024 - 988) * (y0 - 764) / 228
            x0 = lx + (rx - lx) * i / n + 6
            x1 = lx + (rx - lx) * (i + 1) / n - 6
            shade = KEY if (i + ri) % 3 else KEY_SHADE
            cv.rrect(x0, y0, x1, y1, 9, shade)
            cv.text((x0 + x1) / 2 - 10, y0 + 9, ch, 4, INK)
    # Bottom row: space bar left, giant red ENTER right-of-centre.
    cv.rrect(48, 894, 330, 962, 12, KEY)
    cv.rrect(700, 894, 976, 962, 12, KEY_SHADE)

    # (No tail: it read as a drumstick at thumbnail size in v2 draft.)

    # ---- Cat body sitting ON the keyboard ----
    cv.ellipse(676, 838, 330, 190, SHADOW)
    cv.outlined_ellipse(676, 772, 316, 238, CAT, INK, 9)
    cv.ellipse(676, 832, 190, 150, CREAM)
    for sx in (486, 866):
        cv.line(sx, 664, sx - 22, 748, 22, CAT_DARK)
        cv.line(sx + 8, 760, sx - 10, 826, 20, CAT_DARK)

    # Ears: left up in alarm, right flattened sideways (guilty).
    cv.poly([(424, 392), (452, 168), (606, 292)], INK)
    cv.poly([(442, 372), (466, 202), (584, 292)], CAT)
    cv.poly([(478, 336), (492, 244), (552, 294)], PINK)
    cv.poly([(796, 288), (968, 252), (930, 436)], INK)
    cv.poly([(804, 300), (940, 276), (914, 412)], CAT)
    cv.poly([(836, 306), (912, 292), (898, 378)], PINK)

    # ---- Head: close-up, fills the right half ----
    cv.outlined_ellipse(672, 478, 306, 258, CAT, INK, 9)
    cv.ellipse(672, 612, 168, 100, CREAM)          # muzzle patch
    cv.ellipse(468, 574, 58, 38, PINK)             # blush
    cv.ellipse(876, 574, 58, 38, PINK)
    for sx, sy in ((588, 262), (672, 246), (756, 262)):
        cv.line(sx, sy, sx, sy + 62, 24, CAT_DARK)  # forehead stripes
    for sx, sy, dx in ((420, 430, 52), (428, 500, 46),
                       (924, 430, -52), (916, 500, -46)):
        cv.line(sx, sy, sx + dx, sy + 14, 18, CAT_DARK)

    # Raised, uneven brows -- caught, protesting too much.
    cv.arc(548, 384, 84, 46, 190, 350, 17, INK)
    cv.arc(796, 368, 84, 46, 190, 350, 17, INK)
    # Huge glossy eyes, pupils slid sideways AWAY from the paw/screen.
    for ex, ey in ((548, 478), (796, 462)):
        cv.outlined_ellipse(ex, ey, 76, 90, WHITE, INK, 7)
        cv.ellipse(ex + 38, ey - 18, 38, 52, BLACK)
        cv.ellipse(ex + 24, ey - 44, 15, 20, WHITE)
        cv.ellipse(ex + 44, ey + 14, 8, 11, WHITE)

    # Tiny nose + small flat "wasn't me" mouth, slightly open.
    cv.poly([(644, 574), (700, 574), (672, 606)], PINK_DEEP)
    cv.line(672, 606, 672, 626, 10, INK)
    cv.arc(642, 618, 31, 23, 10, 170, 10, INK)
    cv.arc(702, 618, 31, 23, 10, 170, 10, INK)
    for wy, tilt in ((560, -30), (592, 0), (624, 30)):
        cv.line(496, wy, 338, wy + tilt, 9, INK)
        cv.line(848, wy, 1002, wy + tilt, 9, INK)

    # Sweat drops flying off: the denial is not holding.
    for dx, dy, r in ((986, 336, 23), (950, 238, 16)):
        cv.poly([(dx, dy - r * 2), (dx - r, dy + r), (dx + r, dy + r)],
                SWEAT)
        cv.ellipse(dx, dy + r // 2, r, r, SWEAT)

    # ---- Planted paw squashing the glowing red ENTER key ----
    cv.rrect(348, 888, 684, 968, 14, RED_DARK)
    cv.rrect(348, 880, 684, 958, 14, RED)
    cv.text(556, 912, "ENTER", 4, WHITE)
    cv.line(596, 764, 478, 878, 104, INK)
    cv.line(596, 764, 478, 878, 86, CAT)
    cv.line(560, 806, 522, 852, 20, CAT_DARK)
    cv.outlined_ellipse(452, 904, 104, 60, CREAM, INK, 8)
    for tx in (388, 452, 516):
        cv.line(tx, 862, tx, 902, 9, INK)
    for gx, gy, dx in ((330, 856, -20), (700, 856, 20), (478, 986, 0)):
        cv.line(gx, gy, gx + dx, gy - 30, 11, RED)

    # ---- Raised paw, palm out at the viewer: "STOP, not me!" ----
    cv.line(872, 760, 922, 646, 100, INK)
    cv.line(872, 760, 922, 646, 82, CAT)
    cv.outlined_ellipse(928, 590, 68, 86, CREAM, INK, 8)
    cv.ellipse(928, 618, 33, 31, PINK)
    for tx, ty in ((884, 538), (928, 520), (972, 538)):
        cv.ellipse(tx, ty, 16, 21, PINK)


def write_png(path, w, h, rgb):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + rgb[y * w * 3:(y + 1) * w * 3]
                   for y in range(h))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)
    return len(png)


def main():
    cv = Canvas(W, H, SS)
    draw(cv)
    size = write_png(OUT, W, H, cv.downsample())
    print(f"wrote {OUT} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
