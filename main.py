#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat -- one caption-free image.

Candidate gags considered (first-thought ones discarded as field-common):
 1. clock shoving the cat's side            6. clock dragging the sun up
 2. clock ringing, cat in earmuffs          7. clock with cymbals, cat curls tighter
 3. clock with a megaphone at cat's ear     8. cat asleep on top of the bells
 4. exhausted clock used as cat's pillow    9. cat's tail plugging the bell
 5. cat's paw pressing the snooze button   10. clock offering coffee and a fish

Chosen: 5, sharpened. The cat does not merely ignore the alarm, it acts
back -- one huge paw pins the snooze button down while its eyes stay shut
in bliss. The clock throws its whole body into ringing (flailing arms,
braced legs, screaming mouth, sweat, vibrating bells) and its spent tools
(tipped megaphone, empty bucket, puddle) litter the floor: every escalation
already failed. One gag, readable at thumbnail size, no text anywhere
(no numerals, no letters): tick marks only on the clock face.

Pure standard library: shapes are rasterised at 2x and box-downsampled to
1024x1024, then PNG-encoded with zlib, so the sandbox needs no Pillow.
"""
import math
import os
import struct
import sys
import zlib

S = 2                 # supersample factor
W = H = 1024          # final size (gate: at most 1024x1024, at most 1 MiB)
MAX_BYTES = 1_048_576

# palette
INK = (43, 30, 46)
NAVY_TOP = (22, 34, 74)
NAVY_BOT = (52, 84, 138)
MOON = (250, 231, 168)
STAR = (255, 244, 200)
RUG = (112, 62, 110)
RUG_IN = (146, 84, 138)
CAT = (247, 145, 45)
CAT_DARK = (214, 105, 26)
CREAM = (255, 236, 205)
PINK = (244, 140, 150)
TEAL = (24, 158, 160)
TEAL_DARK = (14, 112, 118)
FACE = (255, 248, 226)
GOLD = (250, 190, 60)
RED = (226, 62, 72)
SWEAT = (110, 200, 245)
WHITE = (255, 255, 255)
GREY = (150, 158, 175)


class Canvas:
    def __init__(self):
        self.w = self.h = W * S
        self.px = bytearray(self.w * self.h * 3)

    def _set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def gradient(self, top, bot):
        for y in range(self.h):
            t = y / (self.h - 1)
            c = bytes(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
            row = c * self.w
            self.px[y * self.w * 3:(y + 1) * self.w * 3] = row

    def _span(self, y, x0, x1, color):
        x0, x1 = max(0, x0), min(self.w - 1, x1)
        if x1 < x0 or not (0 <= y < self.h):
            return
        i = (y * self.w + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def _ellipse_span(self, cx, cy, rx, ry, color):
        for y in range(max(0, int(cy - ry)), min(self.h, int(cy + ry) + 1)):
            t = 1 - ((y - cy) / ry) ** 2
            if t < 0:
                continue
            dx = rx * math.sqrt(t)
            self._span(y, int(cx - dx), int(cx + dx), color)

    def ellipse(self, cx, cy, rx, ry, color, outline=None, ow=0):
        cx, cy, rx, ry, ow = cx * S, cy * S, rx * S, ry * S, ow * S
        if outline and ow:
            self._ellipse_span(cx, cy, rx + ow, ry + ow, outline)
        self._ellipse_span(cx, cy, rx, ry, color)

    def circle(self, cx, cy, r, color, outline=None, ow=0):
        self.ellipse(cx, cy, r, r, color, outline, ow)

    def polygon(self, pts, color, outline=None, ow=0):
        pts = [(x * S, y * S) for x, y in pts]
        ys = [p[1] for p in pts]
        for y in range(max(0, int(min(ys))), min(self.h, int(max(ys)) + 1)):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(y, int(nodes[i]), int(nodes[i + 1]), color)
        if outline:
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                self.line(x1 / S, y1 / S, x2 / S, y2 / S, ow, outline)

    def line(self, x1, y1, x2, y2, width, color):
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(dist / max(1.5, width / 8)))
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                         width / 2, width / 2, color)

    def arc(self, cx, cy, r, a0, a1, width, color):
        """Thick arc; angles in degrees, 0 = east, increasing clockwise."""
        steps = max(24, int(abs(a1 - a0) * 2))
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], width, color)
            prev = p

    def downsample(self):
        out = bytearray(W * H * 3)
        sw = self.w
        for y in range(H):
            for x in range(W):
                acc = [0, 0, 0]
                for dy in range(S):
                    base = ((y * S + dy) * sw + x * S) * 3
                    for dx in range(S):
                        i = base + dx * 3
                        acc[0] += self.px[i]
                        acc[1] += self.px[i + 1]
                        acc[2] += self.px[i + 2]
                o = (y * W + x) * 3
                n = S * S
                out[o], out[o + 1], out[o + 2] = acc[0] // n, acc[1] // n, acc[2] // n
        return bytes(out)


def draw():
    c = Canvas()
    c.gradient(NAVY_TOP, NAVY_BOT)
    # moon + stars
    c.circle(120, 118, 58, MOON, INK, 5)
    c.circle(148, 100, 50, (30, 44, 88))
    for x, y, r in [(300, 80, 5), (430, 140, 4), (560, 70, 5), (700, 110, 4),
                    (840, 70, 5), (950, 150, 4), (90, 300, 4), (960, 330, 5),
                    (380, 220, 3), (900, 240, 3)]:
        c.circle(x, y, r, STAR)
    # rug
    c.ellipse(512, 905, 500, 118, RUG, INK, 6)
    c.ellipse(512, 905, 400, 84, RUG_IN)

    # ---- giant orange cat (right), blissfully asleep ----
    # tail curling round the front, striped
    c.arc(745, 760, 235, 15, 165, 74, CAT)
    c.arc(745, 760, 235, 15, 165, 74, CAT)  # solid pass under outline arcs
    for a in (35, 65, 95, 125, 152):
        rad = math.radians(a)
        x, y = 745 + 235 * math.cos(rad), 760 + 235 * math.sin(rad)
        c.line(x - 26 * math.cos(rad), y - 26 * math.sin(rad),
               x + 26 * math.cos(rad), y + 26 * math.sin(rad), 16, CAT_DARK)
    # body
    c.ellipse(720, 640, 315, 255, CAT, INK, 9)
    c.ellipse(760, 730, 205, 150, CREAM)                     # belly
    for x, y in [(880, 470), (930, 560), (905, 660)]:        # back stripes
        c.arc(x, y, 42, 200, 320, 17, CAT_DARK)
    # hind paw tucked at the front with toe beans
    c.ellipse(600, 855, 105, 52, CAT, INK, 8)
    for dx in (-48, 0, 48):
        c.ellipse(600 + dx, 848, 17, 13, PINK)
    # ears
    c.polygon([(468, 330), (492, 168), (592, 268)], CAT, INK, 9)
    c.polygon([(492, 300), (505, 215), (562, 272)], PINK)
    c.polygon([(700, 262), (800, 150), (822, 322)], CAT, INK, 9)
    c.polygon([(728, 262), (788, 200), (798, 292)], PINK)
    # head
    c.circle(645, 420, 195, CAT, INK, 9)
    c.ellipse(645, 500, 118, 82, CREAM)                      # muzzle
    for dx in (-52, 0, 52):                                  # forehead stripes
        c.line(645 + dx, 248, 645 + dx, 300, 17, CAT_DARK)
    # shut, blissful eyes (happy downward arcs)
    c.arc(565, 405, 42, 15, 165, 13, INK)
    c.arc(725, 405, 42, 15, 165, 13, INK)
    # nose + contented smile
    c.polygon([(622, 468), (668, 468), (645, 492)], PINK, INK, 5)
    c.arc(618, 492, 30, 10, 150, 9, INK)
    c.arc(672, 492, 30, 30, 170, 9, INK)
    # blush + whiskers
    c.ellipse(512, 482, 34, 18, PINK)
    c.ellipse(778, 482, 34, 18, PINK)
    for dy, tilt in [(-16, -14), (6, 0), (28, 14)]:
        c.line(540, 478 + dy, 430, 478 + dy + tilt, 7, WHITE)
        c.line(750, 478 + dy, 860, 478 + dy + tilt, 7, WHITE)
    # sleep bubbles drifting from the nose
    for x, y, r in [(855, 360, 12), (895, 300, 18), (930, 228, 26)]:
        c.circle(x, y, r, (190, 225, 250), WHITE, 5)
        c.circle(x - r // 3, y - r // 3, max(3, r // 4), WHITE)

    # ---- frantic twin-bell alarm clock (left), pinned by the paw ----
    # spent tools on the floor: tipped megaphone, empty bucket, puddle
    c.ellipse(150, 928, 130, 26, (90, 160, 220))
    c.polygon([(70, 880), (190, 845), (190, 915)], RED, INK, 7)
    c.ellipse(190, 880, 18, 36, (255, 210, 200), INK, 6)
    c.polygon([(330, 868), (420, 868), (405, 940), (345, 940)], GREY, INK, 7)
    c.ellipse(375, 868, 46, 13, (105, 112, 130), INK, 6)
    # braced legs
    c.line(205, 700, 150, 800, 30, TEAL_DARK)
    c.line(205, 700, 150, 800, 30, INK)
    c.line(200, 695, 148, 798, 18, TEAL_DARK)
    c.line(345, 700, 405, 800, 30, INK)
    c.line(350, 695, 403, 798, 18, TEAL_DARK)
    c.ellipse(140, 808, 42, 18, INK)
    c.ellipse(412, 808, 42, 18, INK)
    # flailing arms: left thrown up, right shoving at the paw in vain
    c.line(140, 560, 62, 430, 30, INK)
    c.line(140, 560, 62, 430, 17, TEAL)
    c.circle(56, 418, 30, TEAL, INK, 7)
    c.line(412, 590, 492, 540, 30, INK)
    c.line(412, 590, 492, 540, 17, TEAL)
    c.circle(500, 536, 28, TEAL, INK, 7)
    # bells + hammer
    c.ellipse(168, 352, 82, 58, GOLD, INK, 8)
    c.ellipse(392, 352, 82, 58, GOLD, INK, 8)
    c.line(205, 392, 240, 448, 20, INK)
    c.line(355, 392, 320, 448, 20, INK)
    c.line(280, 398, 280, 350, 16, INK)
    c.circle(280, 342, 20, GREY, INK, 6)
    # ringing motion arcs round the bells
    for r in (105, 140):
        c.arc(150, 350, r, 130, 235, 11, GOLD)
        c.arc(410, 350, r, -55, 50, 11, GOLD)
    # body + face
    c.circle(280, 565, 178, TEAL, INK, 10)
    c.circle(280, 565, 148, FACE, TEAL_DARK, 6)
    for k in range(12):                                      # tick marks, no numerals
        a = math.radians(k * 30)
        r0 = 118 if k % 3 else 108
        c.line(280 + r0 * math.cos(a), 565 + r0 * math.sin(a),
               280 + 132 * math.cos(a), 565 + 132 * math.sin(a),
               11 if k % 3 == 0 else 7, INK)
    # hands stuck at wake-up time, trembling double-image
    c.line(280, 565, 218, 640, 15, INK)
    c.line(280, 565, 280, 455, 12, RED)
    c.line(288, 565, 288, 455, 5, (240, 150, 150))
    c.circle(280, 565, 15, INK)
    # panicked eyes staring up at the paw
    for ex in (222, 338):
        c.ellipse(ex, 512, 34, 42, WHITE, INK, 7)
        c.circle(ex + 6, 492, 13, INK)
        c.circle(ex + 10, 486, 4, WHITE)
    c.line(188, 452, 248, 470, 13, INK)                      # strained brows
    c.line(372, 452, 312, 470, 13, INK)
    # screaming mouth
    c.ellipse(280, 648, 46, 58, (120, 28, 40), INK, 8)
    c.ellipse(280, 678, 30, 24, PINK)
    c.polygon([(248, 602), (312, 602), (306, 626), (254, 626)], WHITE)
    # sweat flying off
    for x, y, r in [(92, 470, 17), (468, 520, 15), (120, 640, 14), (452, 660, 16)]:
        c.polygon([(x, y - r * 2), (x - r, y + r), (x + r, y + r)], SWEAT, INK, 5)
        c.circle(x, y + r // 2, r, SWEAT)
    # red snooze button on top -- the thing being pinned (front edge peeks out)
    c.ellipse(280, 392, 58, 26, RED, INK, 7)

    # ---- the cat's paw, pressing snooze, eyes still shut ----
    c.line(640, 690, 470, 560, 124, INK)                     # upper arm from the shoulder
    c.line(640, 690, 470, 560, 102, CAT)
    c.line(470, 560, 335, 408, 112, INK)                     # forearm reaching to snooze
    c.line(470, 560, 335, 408, 90, CAT)
    c.ellipse(300, 368, 92, 60, CAT, INK, 9)                 # paw over the button
    for dx, dy in [(-52, 18), (-18, 34), (18, 34), (52, 18)]:
        c.ellipse(300 + dx, 368 + dy, 16, 13, PINK)          # toe beans pressing down
    c.ellipse(300, 342, 30, 20, PINK)                       # main pad
    for t in (0.3, 0.55, 0.8):                              # arm stripes
        x, y = 470 + (335 - 470) * t, 560 + (408 - 560) * t
        c.line(x - 30, y + 34, x + 34, y - 26, 15, CAT_DARK)
    return c.downsample()


def png_bytes(rgb):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3] for y in range(H))
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))


def main():
    if W > 1024 or H > 1024:
        print("gate: image larger than 1024x1024", file=sys.stderr)
        return 1
    data = png_bytes(draw())
    if len(data) > MAX_BYTES:
        print("gate: image larger than 1 MiB", file=sys.stderr)
        return 1
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
