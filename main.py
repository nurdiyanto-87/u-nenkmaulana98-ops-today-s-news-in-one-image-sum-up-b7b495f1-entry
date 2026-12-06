#!/usr/bin/env python3
"""The Sunday Globe: 6 December 2026 in one page.

A program that draws one PNG image (1024x1024, under 1 MiB) summing up
the world news of Sunday 6 December 2026 as a newspaper front page:
one lead story, four smaller stories, and a clearly labelled
"yesterday" strip for Saturday's news.

Stories (each verified against reporting dated 6 December 2026,
except the two items in the strip, which are labelled Saturday):
  LEAD - GAMBIA: President Adama Barrow leads the count with 49.04%
    of the first votes tallied by 3 a.m. GMT, ahead of Ousainou
    Darboe on 29.81%; full results due today. (The Alkamba Times /
    Lonestar Post, 6 Dec 2026.)
  UKRAINE: Russian attacks killed 8 and injured 59 across Ukraine
    in the past day; Ukraine says its drones hit a chemical plant
    at Redkino in Russia overnight. (The Kyiv Independent, 6 Dec.)
  USA: Washington launches an audit of H-1B visa and PERM labour
    programmes to weed out fraud. (The Hindu, 6 Dec 2026.)
  HORMUZ: Iran says five oil tankers caught fire in the Strait of
    Hormuz, as the US investigates its downed F-16. (Al Jazeera,
    6 Dec 2026.) Checked during research; not given its own card.
  CULTURE: UNESCO adds henna traditions to its Intangible Cultural
    Heritage list; India's total reaches 17. (UNESCO / Daily
    Jagran, 6 Dec 2026.)
  SPORT: World champion D Gukesh draws game eight against
    Uzbekistan's Javokhir Sindarov at the World Chess Championship.
    (Daily Jagran, 6 Dec 2026.)
  SATURDAY strip: Fort Hood gunman Nidal Hasan executed by firing
    squad, the US military's first execution in 65 years (AP);
    a US F-16 went down near the Strait of Hormuz and its pilot
    was rescued by a drone boat (India Today).

Pure Python standard library only (zlib, struct, binascii, math,
os). No network, no randomness, no clock: every run writes
byte-identical output.
Output: <MAKEFUN_OUTPUT_DIR or /output>/entry.png, 1024x1024 RGB PNG.
"""

import binascii
import math
import os
import struct
import zlib

WIDTH, HEIGHT = 1024, 1024

PAPER = (247, 242, 228)
INK = (24, 24, 24)
WHITE = (255, 255, 255)
NAVY = (16, 42, 80)
RED = (176, 32, 32)
GOLD = (198, 148, 52)
GRAY = (100, 96, 86)
TEAL = (18, 96, 88)
SLATE = (52, 74, 96)
RUST = (168, 74, 32)
DARKRED = (122, 30, 30)
PLUM = (92, 52, 92)
FOREST = (34, 92, 56)
SKY = (150, 196, 224)
CREAM = (232, 222, 196)
YELLOW = (238, 196, 52)
ORANGE = (230, 120, 28)
LIGHTBLUE = (214, 228, 238)


class Canvas:
    """A plain RGB pixel buffer with tiny vector drawing helpers."""

    def __init__(self, width, height, background):
        self.w = width
        self.h = height
        self.buf = bytearray(width * height * 3)
        self.fill_rect(0, 0, width, height, background)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i] = color[0]
            self.buf[i + 1] = color[1]
            self.buf[i + 2] = color[2]

    def fill_rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        n = len(row)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.buf[i:i + n] = row

    def outline_rect(self, x, y, w, h, color, thick=1):
        self.fill_rect(x, y, w, thick, color)
        self.fill_rect(x, y + h - thick, w, thick, color)
        self.fill_rect(x, y, thick, h, color)
        self.fill_rect(x + w - thick, y, thick, h, color)

    def line(self, x0, y0, x1, y1, color):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, color)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def fill_circle(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(r * r - dy * dy))
            self.fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, color)

    def ring(self, cx, cy, r, color, thick=2):
        for rr in range(r - thick + 1, r + 1):
            for dy in range(-rr, rr + 1):
                dx = int(math.sqrt(rr * rr - dy * dy))
                self.set(cx - dx, cy + dy, color)
                self.set(cx + dx, cy + dy, color)

    def fill_triangle(self, p1, p2, p3, color):
        pts = sorted([p1, p2, p3], key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = pts

        def edge(xa, ya, xb, yb, y):
            if yb == ya:
                return float(xa)
            return xa + (xb - xa) * (y - ya) / (yb - ya)

        for y in range(ay, cy + 1):
            if y < by:
                xa = edge(ax, ay, bx, by, y)
                xb = edge(ax, ay, cx, cy, y)
            else:
                xa = edge(bx, by, cx, cy, y)
                xb = edge(ax, ay, cx, cy, y)
            if xa > xb:
                xa, xb = xb, xa
            self.fill_rect(int(xa), y, int(xb) - int(xa) + 1, 1, color)


def png_bytes(canvas):
    """Encode the canvas as a PNG (8-bit RGB, no filtering)."""
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)
        raw += canvas.buf[y * stride:(y + 1) * stride]
    packed = zlib.compress(bytes(raw), 9)

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)
        return out

    header = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", header)
            + chunk(b"IDAT", packed)
            + chunk(b"IEND", b""))


# A 5x7 pixel font, drawn from scratch for this entry. Each glyph is
# 7 rows of 5 cells; '#' is ink, ' ' is blank. Uppercase only, plus
# digits and the punctuation the page needs.
FONT = {
    "A": (" ### ", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"),
    "B": ("#### ", "#   #", "#   #", "#### ", "#   #", "#   #", "#### "),
    "C": (" ####", "#    ", "#    ", "#    ", "#    ", "#    ", " ####"),
    "D": ("#### ", "#   #", "#   #", "#   #", "#   #", "#   #", "#### "),
    "E": ("#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#####"),
    "F": ("#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#    "),
    "G": (" ####", "#    ", "#    ", "# ###", "#   #", "#   #", " ### "),
    "H": ("#   #", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"),
    "I": (" ### ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", " ### "),
    "J": ("  ###", "   # ", "   # ", "   # ", "   # ", "#  # ", " ##  "),
    "K": ("#   #", "#  # ", "# #  ", "##   ", "# #  ", "#  # ", "#   #"),
    "L": ("#    ", "#    ", "#    ", "#    ", "#    ", "#    ", "#####"),
    "M": ("#   #", "## ##", "# # #", "# # #", "#   #", "#   #", "#   #"),
    "N": ("#   #", "##  #", "##  #", "# # #", "#  ##", "#  ##", "#   #"),
    "O": (" ### ", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "),
    "P": ("#### ", "#   #", "#   #", "#### ", "#    ", "#    ", "#    "),
    "Q": (" ### ", "#   #", "#   #", "#   #", "# # #", "#  # ", " ## #"),
    "R": ("#### ", "#   #", "#   #", "#### ", "# #  ", "#  # ", "#   #"),
    "S": (" ####", "#    ", "#    ", " ### ", "    #", "    #", "#### "),
    "T": ("#####", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  "),
    "U": ("#   #", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "),
    "V": ("#   #", "#   #", "#   #", "#   #", "#   #", " # # ", "  #  "),
    "W": ("#   #", "#   #", "#   #", "# # #", "# # #", "## ##", "#   #"),
    "X": ("#   #", "#   #", " # # ", "  #  ", " # # ", "#   #", "#   #"),
    "Y": ("#   #", "#   #", " # # ", "  #  ", "  #  ", "  #  ", "  #  "),
    "Z": ("#####", "    #", "   # ", "  #  ", " #   ", "#    ", "#####"),
    "0": (" ### ", "#  ##", "# # #", "##  #", "#   #", "#   #", " ### "),
    "1": ("  #  ", " ##  ", "  #  ", "  #  ", "  #  ", "  #  ", " ### "),
    "2": (" ### ", "#   #", "    #", "   # ", "  #  ", " #   ", "#####"),
    "3": ("#### ", "    #", "    #", " ### ", "    #", "    #", "#### "),
    "4": ("   # ", "  ## ", " # # ", "#  # ", "#####", "   # ", "   # "),
    "5": ("#####", "#    ", "#### ", "    #", "    #", "#   #", " ### "),
    "6": (" ### ", "#    ", "#    ", "#### ", "#   #", "#   #", " ### "),
    "7": ("#####", "    #", "   # ", "  #  ", "  #  ", "  #  ", "  #  "),
    "8": (" ### ", "#   #", "#   #", " ### ", "#   #", "#   #", " ### "),
    "9": (" ### ", "#   #", "#   #", " ####", "    #", "    #", " ### "),
    " ": ("     ", "     ", "     ", "     ", "     ", "     ", "     "),
    ".": ("     ", "     ", "     ", "     ", "     ", " ##  ", " ##  "),
    ",": ("     ", "     ", "     ", "     ", " ##  ", " ##  ", " #   "),
    ":": ("     ", " ##  ", " ##  ", "     ", " ##  ", " ##  ", "     "),
    ";": ("     ", " ##  ", " ##  ", "     ", " ##  ", " ##  ", " #   "),
    "!": ("  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "     ", "  #  "),
    "?": (" ### ", "#   #", "    #", "   # ", "  #  ", "     ", "  #  "),
    "'": ("  #  ", "  #  ", " #   ", "     ", "     ", "     ", "     "),
    '"': (" # # ", " # # ", " # # ", "     ", "     ", "     ", "     "),
    "-": ("     ", "     ", "     ", " ### ", "     ", "     ", "     "),
    "(": ("   ##", "  #  ", " #   ", " #   ", " #   ", "  #  ", "   ##"),
    ")": ("##   ", "  #  ", "   # ", "   # ", "   # ", "  #  ", "##   "),
    "/": ("    #", "    #", "   # ", "  #  ", " #   ", "#    ", "#    "),
    "&": (" ### ", "#   #", "# #  ", " #   ", "# # #", "#  # ", " ## #"),
    "%": ("#   #", "#  # ", "   # ", "  #  ", " #   ", "#  # ", "#   #"),
    "+": ("     ", "  #  ", "  #  ", "#####", "  #  ", "  #  ", "     "),
    "=": ("     ", "     ", "#####", "     ", "#####", "     ", "     "),
}


def text_width(text, scale):
    """Pixel width of text at a scale (5px glyph + 1px gap per char)."""
    if not text:
        return 0
    return len(text) * 6 * scale - scale


def draw_text(canvas, text, x, y, scale, color, align="left"):
    """Draw text; returns its pixel width. Unknown chars become blanks."""
    text = text.upper()
    width = text_width(text, scale)
    if align == "center":
        x -= width // 2
    elif align == "right":
        x -= width
    cx = x
    for ch in text:
        glyph = FONT.get(ch)
        if glyph:
            for row, line in enumerate(glyph):
                for col, cell in enumerate(line):
                    if cell == "#":
                        canvas.fill_rect(cx + col * scale, y + row * scale,
                                         scale, scale, color)
        cx += 6 * scale
    return width


def wrap(text, max_width, scale):
    """Greedy word wrap to lines that fit max_width pixels."""
    lines = []
    current = ""
    for word in text.split(" "):
        trial = word if not current else current + " " + word
        if text_width(trial, scale) <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


# --- scenes: each draws inside a box (bx, by, bw, bh) ---

def scene_ballot(cv, bx, by, bw, bh):
    """A ballot drum with glass marbles dropping in."""
    cx = bx + bw // 2
    top = by + 26
    # falling marbles
    for dx, dy, col in ((-52, 8, RED), (38, 0, GOLD), (-8, -2, TEAL)):
        cv.fill_circle(cx + dx, top + dy, 9, col)
        cv.fill_circle(cx + dx - 3, top + dy - 3, 3, WHITE)
    # drum: body + rims
    cv.fill_rect(cx - 62, top + 26, 124, 78, (232, 222, 196))
    cv.outline_rect(cx - 62, top + 26, 124, 78, INK, 3)
    cv.fill_rect(cx - 62, top + 26, 124, 12, (120, 84, 46))
    cv.fill_rect(cx - 70, top + 18, 140, 12, GOLD)
    cv.fill_rect(cx - 70, top + 104, 140, 10, GOLD)
    # marbles visible through the drum slit
    for dx, col in ((-40, RED), (-12, TEAL), (16, GOLD), (42, RED)):
        cv.fill_circle(cx + dx, top + 66, 10, col)
    # slot
    cv.fill_rect(cx - 30, top + 18, 60, 5, INK)
    # ground line
    cv.fill_rect(bx + 14, by + bh - 22, bw - 28, 3, WHITE)


def scene_city(cv, bx, by, bw, bh):
    """A city skyline under a burst of light, with smoke."""
    base = by + bh - 24
    cv.fill_rect(bx + 12, base, bw - 24, 3, WHITE)
    heights = (48, 76, 58, 88)
    x = bx + 18
    for h in heights:
        cv.fill_rect(x, base - h, 26, h, (28, 40, 56))
        cv.fill_rect(x, base - h, 26, 4, GOLD)
        x += 32
    # burst above the tallest tower
    cx, cy = bx + bw // 2 + 10, by + 34
    for dx, dy in ((0, -22), (17, -13), (22, 5), (10, 20), (-9, 20),
                   (-22, 7), (-18, -12)):
        cv.fill_triangle((cx, cy), (cx + dx - 5, cy + dy - 5),
                         (cx + dx + 5, cy + dy + 5), YELLOW)
    cv.fill_circle(cx, cy, 9, WHITE)
    # smoke puffs
    for dx, dy, r in ((-44, -4, 10), (46, 4, 9)):
        cv.fill_circle(bx + bw // 2 + dx, by + 66 + dy, r, LIGHTBLUE)


def scene_audit(cv, bx, by, bw, bh):
    """A document under a magnifier, with a check mark."""
    cx = bx + bw // 2 - 14
    top = by + 24
    cv.fill_rect(cx - 52, top, 104, 118, WHITE)
    cv.outline_rect(cx - 52, top, 104, 118, INK, 3)
    for i in range(4):
        cv.fill_rect(cx - 40, top + 18 + i * 20, 80 - i * 14, 6, SLATE)
    cv.fill_rect(cx - 40, top + 96, 44, 6, RED)
    # magnifier
    mx, my = cx + 44, top + 92
    cv.ring(mx, my, 30, GOLD, 6)
    cv.fill_circle(mx, my, 24, (255, 250, 220))
    draw_text(cv, "?", mx - 8, my - 16, 4, INK)
    cv.line(mx + 22, my + 22, mx + 46, my + 46, GOLD)
    cv.fill_rect(mx + 42, my + 42, 10, 10, GOLD)


def scene_henna(cv, bx, by, bw, bh):
    """A henna flower: petals around a centre, with dots."""
    cx = bx + bw // 2
    cy = by + bh // 2 - 4
    for ang in range(0, 360, 45):
        rad = math.radians(ang)
        px = cx + int(46 * math.cos(rad))
        py = cy + int(46 * math.sin(rad))
        cv.fill_circle(px, py, 20, GOLD)
        cv.fill_circle(px, py, 12, (232, 222, 196))
    cv.fill_circle(cx, cy, 22, RED)
    cv.fill_circle(cx, cy, 12, WHITE)
    cv.fill_circle(cx, cy, 5, GOLD)
    for ang in range(0, 360, 45):
        rad = math.radians(ang)
        px = cx + int(76 * math.cos(rad))
        py = cy + int(76 * math.sin(rad))
        cv.fill_circle(px, py, 5, WHITE)


def scene_chess(cv, bx, by, bw, bh):
    """A chessboard with a pawn and a knight's head."""
    cx = bx + bw // 2
    top = by + 22
    sq = 30
    for r in range(4):
        for c in range(4):
            col = WHITE if (r + c) % 2 == 0 else INK
            cv.fill_rect(cx - 60 + c * sq, top + r * sq, sq, sq, col)
    cv.outline_rect(cx - 60, top, 120, 120, GOLD, 3)
    # pawn on the board
    px, py = cx - 30, top + 60
    cv.fill_circle(px, py - 18, 10, RED)
    cv.fill_triangle((px - 14, py + 8), (px + 14, py + 8), (px, py - 12), RED)
    cv.fill_rect(px - 16, py + 8, 32, 6, RED)
    # knight's head, top right
    kx, ky = cx + 42, top + 18
    cv.fill_triangle((kx - 16, ky + 22), (kx + 14, ky + 22), (kx + 10, ky - 18),
                     GOLD)
    cv.fill_triangle((kx + 10, ky - 18), (kx + 22, ky - 6), (kx + 6, ky - 2),
                     GOLD)
    cv.fill_circle(kx - 2, ky - 4, 3, INK)


SCENES = {
    "ballot": scene_ballot,
    "city": scene_city,
    "audit": scene_audit,
    "henna": scene_henna,
    "chess": scene_chess,
}

LEAD = {
    "bg": TEAL, "scene": "ballot",
    "kicker": "AFRICA - THE GAMBIA VOTES",
    "head": "BARROW LEADS THE MARBLE COUNT",
    "body": ("President Adama Barrow leads with 49% of the first votes "
             "counted by 3 a.m. GMT on Sunday, ahead of Ousainou Darboe "
             "on 30%, as The Gambia counts its presidential election."),
    "source": "SOURCE: THE ALKAMBA TIMES - 6 DEC 2026",
}

WIDE = [
    {"bg": SLATE, "scene": "city",
     "kicker": "WAR IN UKRAINE",
     "head": "STRIKES GRIND ON IN UKRAINE",
     "body": ("Russian attacks killed 8 and injured 59 in Ukraine "
              "in the past day, Kyiv reports, as Ukraine hit a plant "
              "at Redkino."),
     "source": "THE KYIV INDEPENDENT - 6 DEC 2026"},
    {"bg": RUST, "scene": "audit",
     "kicker": "UNITED STATES",
     "head": "US OPENS AUDIT OF H-1B VISAS",
     "body": ("Washington launches an audit of H-1B visa and PERM "
              "labour programmes to weed out fraud in skilled-worker "
              "hiring."),
     "source": "THE HINDU - 6 DEC 2026"},
    {"bg": PLUM, "scene": "henna",
     "kicker": "CULTURE",
     "head": "HENNA JOINS UNESCO LIST",
     "body": ("UNESCO adds henna traditions to its Intangible Cultural "
              "Heritage list, taking India's total to 17 listings."),
     "source": "UNESCO / DAILY JAGRAN - 6 DEC 2026"},
    {"bg": FOREST, "scene": "chess",
     "kicker": "SPORT - CHESS",
     "head": "GUKESH DRAWS GAME EIGHT",
     "body": ("World champion D Gukesh draws the eighth game against "
              "Uzbekistan's Javokhir Sindarov at the World Chess "
              "Championship."),
     "source": "DAILY JAGRAN - 6 DEC 2026"},
]

YESTERDAY = [
    "HASAN EXECUTED BY FIRING SQUAD - FIRST US MILITARY EXECUTION IN "
    "65 YEARS. (AP)",
    "US F-16 DOWN NEAR HORMUZ - PILOT RESCUED BY A DRONE BOAT. "
    "(INDIA TODAY)",
]


def draw_lead(canvas, x, y, w, h):
    canvas.fill_rect(x, y, w, h, WHITE)
    canvas.outline_rect(x, y, w, h, INK, 3)
    iw = 300
    canvas.fill_rect(x + 3, y + 3, iw, h - 6, LEAD["bg"])
    SCENES[LEAD["scene"]](canvas, x + 3, y + 3, iw, h - 6)
    tx = x + iw + 24
    tw = w - iw - 48
    ly = y + 22
    draw_text(canvas, LEAD["kicker"], tx, ly, 2, RED)
    ly += 28
    for line in wrap(LEAD["head"], tw, 4)[:2]:
        draw_text(canvas, line, tx, ly, 4, INK)
        ly += 36
    ly += 8
    for line in wrap(LEAD["body"], tw, 2):
        draw_text(canvas, line, tx, ly, 2, INK)
        ly += 17
    draw_text(canvas, LEAD["source"], tx, y + h - 30, 2, RED)


def draw_wide(canvas, x, y, w, h, story):
    canvas.fill_rect(x, y, w, h, WHITE)
    canvas.outline_rect(x, y, w, h, INK, 3)
    iw = 170
    canvas.fill_rect(x + 3, y + 3, iw, h - 6, story["bg"])
    SCENES[story["scene"]](canvas, x + 3, y + 3, iw, h - 6)
    tx = x + iw + 20
    tw = w - iw - 40
    ly = y + 14
    draw_text(canvas, story["kicker"], tx, ly, 2, RED)
    ly += 22
    for line in wrap(story["head"], tw, 3)[:2]:
        draw_text(canvas, line, tx, ly, 3, INK)
        ly += 24
    ly += 4
    for line in wrap(story["body"], tw, 2):
        draw_text(canvas, line, tx, ly, 2, INK)
        ly += 15
    for i, line in enumerate(wrap(story["source"], tw, 2)):
        draw_text(canvas, line, tx, y + h - 46 + i * 16, 2, RED)


def draw(canvas):
    canvas.fill_rect(0, 0, WIDTH, HEIGHT, PAPER)
    # Masthead: navy band with the paper's name, gold rule, dateline.
    canvas.fill_rect(0, 0, WIDTH, 104, NAVY)
    draw_text(canvas, "THE SUNDAY GLOBE", WIDTH // 2, 30, 6, WHITE, "center")
    canvas.fill_rect(0, 104, WIDTH, 6, GOLD)
    draw_text(canvas, "SUNDAY, 6 DECEMBER 2026", 24, 124, 2, INK)
    draw_text(canvas, "THE WORLD IN ONE PAGE", WIDTH - 24, 124, 2, RED,
              "right")
    canvas.fill_rect(24, 146, WIDTH - 48, 3, INK)
    # Lead story, full width.
    draw_lead(canvas, 24, 152, WIDTH - 48, 234)
    # Four wide cards, two rows of two.
    ww, gap = 480, 16
    for i, story in enumerate(WIDE):
        col = i % 2
        row = i // 2
        draw_wide(canvas, 24 + col * (ww + gap), 400 + row * 244,
                  ww, 230, story)
    # Yesterday strip: Saturday's news, clearly labelled as such.
    sy = 888
    canvas.fill_rect(24, sy, WIDTH - 48, 78, INK)
    draw_text(canvas, "YESTERDAY - SATURDAY 5 DECEMBER", 40, sy + 10, 2, GOLD)
    ly = sy + 34
    for line in YESTERDAY:
        draw_text(canvas, line, 40, ly, 2, WHITE)
        ly += 17
    # Footer.
    draw_text(canvas, "ALL STORIES REPORTED 6 DECEMBER 2026 UNLESS MARKED",
              WIDTH // 2, 978, 2, GRAY, "center")
    draw_text(canvas, "DRAWN BY PROGRAM - NO PHOTOGRAPHS",
              WIDTH // 2, 994, 2, GRAY, "center")


def main():
    canvas = Canvas(WIDTH, HEIGHT, PAPER)
    draw(canvas)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(png_bytes(canvas))


if __name__ == "__main__":
    main()
