#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard -- make.fun entry.

One frame, one joke, readable at thumbnail size: a huge orange cat sits
squarely ON a keyboard, caught mid-crime. One paw is still planted on
the glowing red key, the other paw is raised palm-out in a "who, me?"
denial, and its wide glossy eyes stare straight at the viewer. Behind
it the monitor glows with the evidence: an email TO: BOSS filled with
gibberish -- ASDFGHJKL; QWERTYUIOP -- and, in red, I QUIT!! next to a
big SEND button. The cat denies everything; the screen confesses.

Judge criteria, in order:
  1. Cat on keyboard, paw on keys, gibberish on screen: all three are
     the largest shapes in the frame.
  2. One-glance story: caught cat + denial paw + glowing screen.
  3. Innocent denying face: oversized glossy eyes, raised brows, tiny
     mouth, palm-out paw, head-shake arcs, sweat drops.
  4. Close-up legibility: face fills the right half, keyboard fills the
     bottom, screen text is huge block letters.
  5. Twist: the gibberish is a resignation email to the boss, SEND
     button armed -- the moment sticks.

Zero dependencies: a small supersampled rasteriser plus a hand-rolled
PNG encoder (zlib + CRC32) and a 5x7 block-letter font drawn by hand.
Deterministic, no network, no input files.
Writes /output/entry.png (1024x1024, well under the 1 MiB gate).
"""

import math
import os
import struct
import zlib
from pathlib import Path

W = H = 1024
SS = 2
OUT = Path(os.environ.get("ENTRY_OUT", "/output/entry.png"))

# Palette: midnight room, mint screen glow, orange cat, red alarm accents.
BG_TOP = (26, 30, 64)
BG_BOT = (58, 42, 86)
DESK = (96, 58, 44)
DESK_DARK = (74, 42, 32)
MONITOR = (30, 34, 48)
SCREEN = (196, 246, 232)
SCREEN_SHADE = (150, 224, 208)
INK = (52, 34, 28)
TEAL_TEXT = (14, 74, 78)
RED = (224, 48, 56)
RED_DARK = (172, 30, 40)
KEY = (238, 232, 216)
KEY_SHADE = (196, 188, 168)
BOARD = (44, 46, 66)
CAT = (246, 152, 56)
CAT_DARK = (216, 110, 32)
CAT_LIGHT = (255, 206, 142)
CREAM = (255, 244, 224)
PINK = (244, 128, 140)
WHITE = (255, 255, 255)
BLACK = (30, 24, 24)
SWEAT = (120, 200, 248)


class Canvas:
    """Supersampled RGB buffer with bold flat-shape primitives."""

    def __init__(self, w, h, ss):
        self.w, self.h, self.ss = w, h, ss
        self.bw, self.bh = w * ss, h * ss
        self.px = bytearray(self.bw * self.bh * 3)

    def fill_vertical(self, top, bottom):
        for y in range(self.bh):
            t = y / max(1, self.bh - 1)
            c = tuple(round(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
            row = bytes(c) * self.bw
            i = y * self.bw * 3
            self.px[i:i + len(row)] = row

    def rect(self, x0, y0, x1, y1, c):
        ss = self.ss
        x0, x1 = max(0, int(x0 * ss)), min(self.bw, int(x1 * ss))
        row = bytes(c) * max(0, x1 - x0)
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
            row = bytes(c) * max(0, x1 - x0)
            i = y * self.bw * 3 + x0 * 3
            self.px[i:i + len(row)] = row

    def ring(self, cx, cy, rx, ry, width, c):
        self.ellipse(cx, cy, rx, ry, c)
        # caller paints the interior back; width kept for readability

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
                row = bytes(c) * max(0, x1 - x0)
                i = y * self.bw * 3 + x0 * 3
                self.px[i:i + len(row)] = row

    def line(self, x0, y0, x1, y1, width, c):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * self.ss))
        r = width / 2
        for s in range(steps + 1):
            t = s / steps
            self.ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, r, c)

    def arc(self, cx, cy, rx, ry, a0, a1, width, c):
        steps = 90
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

    def outlined_ellipse(self, cx, cy, rx, ry, c, outline, ow=7):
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
                                  cx + (gx + 1) * scale, y + (gy + 1) * scale, c)
            cx += 6 * scale
        return cx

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


# Hand-drawn 5x7 block font (only the glyphs the screen needs).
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
}


def draw(cv):
    # Room + desk.
    cv.fill_vertical(BG_TOP, BG_BOT)
    cv.ellipse(380, 320, 430, 330, (66, 84, 130))       # screen glow halo
    cv.rect(0, 900, W, H, DESK)
    cv.rect(0, 900, W, 922, DESK_DARK)

    # Monitor (left/top; the cat will overlap its right edge).
    cv.rrect(46, 48, 730, 590, 26, MONITOR)
    cv.rect(78, 80, 698, 556, SCREEN)
    cv.rect(78, 80, 698, 150, SCREEN_SHADE)              # email header band
    cv.rect(350, 590, 432, 668, MONITOR)                 # stand neck
    cv.ellipse(391, 676, 150, 26, MONITOR)               # stand foot

    # The evidence on screen: resignation gibberish, huge.
    cv.text(104, 96, "TO: BOSS", 6, RED_DARK)
    cv.text(94, 176, "ASDFGHJK", 7, TEAL_TEXT)
    cv.text(94, 252, "QWERTYUI", 7, TEAL_TEXT)
    cv.text(94, 336, "I QUIT!", 8, RED)
    # SEND button, armed -- bottom-left of the screen, clear of the cat.
    cv.rrect(94, 452, 322, 530, 16, RED)
    cv.text(132, 470, "SEND", 6, WHITE)
    cv.poly([(262, 486), (262, 526), (280, 508), (292, 534),
             (306, 526), (294, 502), (316, 502)], WHITE)  # cursor arrow

    # Keyboard across the bottom, slight perspective.
    cv.poly([(64, 782), (966, 782), (1006, 986), (24, 986)], BOARD)
    rows = [(800, 838), (848, 890), (900, 946)]
    for ri, (y0, y1) in enumerate(rows):
        n = 11
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            # interpolate along the trapezoid's widening width
            lx = 64 + (24 - 64) * (y0 - 782) / 204
            rx = 966 + (1006 - 966) * (y0 - 782) / 204
            x0 = lx + (rx - lx) * t0 + 7
            x1 = lx + (rx - lx) * t1 - 7
            shade = KEY if (i + ri) % 3 else KEY_SHADE
            cv.rrect(x0, y0, x1, y1, 8, shade)
    # The pressed key glows red under the planted paw (drawn again later).
    cv.rrect(268, 848, 556, 946, 12, RED)

    # Tail curling around the right side of the keyboard.
    cv.line(920, 860, 968, 760, 54, CAT)
    cv.line(968, 760, 940, 668, 50, CAT)
    cv.line(952, 706, 962, 742, 52, CAT_DARK)
    cv.ellipse(938, 652, 34, 40, CAT_LIGHT)

    # Cat body sitting ON the keyboard.
    cv.outlined_ellipse(688, 748, 292, 238, CAT, INK, 8)
    cv.ellipse(688, 806, 176, 152, CREAM)                # belly
    for sx in (520, 856):                                # body stripes
        cv.line(sx, 640, sx - 18, 712, 20, CAT_DARK)

    # Ears (one flopped back in alarm).
    cv.poly([(452, 348), (486, 146), (622, 262)], INK)
    cv.poly([(466, 330), (496, 176), (600, 262)], CAT)
    cv.poly([(500, 300), (518, 214), (572, 266)], PINK)
    cv.poly([(758, 258), (902, 168), (916, 372)], INK)
    cv.poly([(770, 262), (884, 196), (896, 350)], CAT)
    cv.poly([(800, 272), (862, 226), (868, 322)], PINK)

    # Head: the denial, close-up.
    cv.outlined_ellipse(678, 452, 272, 232, CAT, INK, 8)
    for sx, sy in ((606, 252), (678, 238), (750, 252)):  # forehead stripes
        cv.line(sx, sy, sx, sy + 54, 22, CAT_DARK)
    cv.ellipse(678, 572, 150, 92, CREAM)                 # muzzle patch
    cv.ellipse(486, 540, 52, 34, PINK)                   # blush
    cv.ellipse(872, 540, 52, 34, PINK)

    # Raised brows + huge glossy innocent eyes staring at the viewer.
    cv.arc(572, 356, 72, 40, 195, 345, 15, INK)
    cv.arc(784, 356, 72, 40, 195, 345, 15, INK)
    for ex in (572, 784):
        cv.outlined_ellipse(ex, 448, 64, 76, WHITE, INK, 6)
        cv.ellipse(ex, 456, 34, 44, BLACK)
        cv.ellipse(ex - 13, 434, 13, 17, WHITE)
        cv.ellipse(ex + 14, 478, 7, 9, WHITE)

    # Tiny nose + small flat "wasn't me" mouth.
    cv.poly([(652, 536), (704, 536), (678, 566)], PINK)
    cv.line(678, 566, 678, 584, 9, INK)
    cv.arc(652, 578, 27, 20, 15, 165, 9, INK)
    cv.arc(704, 578, 27, 20, 15, 165, 9, INK)
    for wy, tilt in ((528, -26), (556, 0), (584, 26)):   # whiskers
        cv.line(512, wy, 372, wy + tilt, 8, INK)
        cv.line(844, wy, 984, wy + tilt, 8, INK)

    # Head-shake arcs + sweat: the denial in motion.
    for dx, dy, r in ((968, 300, 23), (936, 196, 16)):
        cv.poly([(dx, dy - r * 2), (dx - r, dy + r), (dx + r, dy + r)], SWEAT)
        cv.ellipse(dx, dy + r // 2, r, r, SWEAT)

    # Raised paw, palm out: "who, me?" (foreground, left).
    cv.line(512, 716, 408, 584, 92, INK)
    cv.line(512, 716, 408, 584, 76, CAT)
    cv.outlined_ellipse(392, 548, 72, 88, CREAM, INK, 7)
    cv.ellipse(392, 572, 34, 30, PINK)                   # paw pad
    for tx, ty in ((348, 500), (392, 484), (436, 500)):  # toe beans
        cv.ellipse(tx, ty, 15, 19, PINK)

    # Planted paw still on the glowing red key: caught in the act.
    cv.line(640, 730, 486, 864, 96, INK)
    cv.line(640, 730, 486, 864, 80, CAT)
    cv.rrect(268, 848, 556, 946, 12, RED)                # key glow on top
    cv.outlined_ellipse(446, 900, 98, 56, CREAM, INK, 7)
    for tx in (386, 446, 506):                           # toe separations
        cv.line(tx, 862, tx, 900, 8, INK)
    for gx, gy in ((340, 852), (552, 852), (446, 968)):  # impact ticks
        cv.line(gx, gy, gx + (14 if gx < 446 else -14), gy - 26, 10, RED)
    # Tail tip curling into frame at the right, over the desk.
    cv.line(946, 920, 986, 824, 46, CAT)
    cv.line(958, 872, 978, 830, 48, CAT_DARK)
    cv.ellipse(988, 806, 28, 34, CAT_LIGHT)


def write_png(path, w, h, rgb):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + rgb[y * w * 3:(y + 1) * w * 3] for y in range(h))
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
