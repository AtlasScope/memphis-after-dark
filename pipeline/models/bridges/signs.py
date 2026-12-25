"""Draws the highway signs of the bridges into one picture. Texts and arrangement follow photographs taken from 2008 to
2023; letters are Overpass (highway gothic) with two display faces for the names of the states, all under the SIL Open
Font License. The state logos and the emblem of Big River Crossing are redrawn in outline, not copied."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from common import RAW

GREEN, BLUE, WHITE, BLACK, YELLOW = (4, 122, 82), (18, 84, 160), (238, 238, 232), (22, 22, 24), (240, 190, 40)
UP = 4  # drawn larger, then averaged
FONTS = {"gothic": "overpass/Overpass-Bold.ttf", "heavy": "overpass/Overpass-ExtraBold.ttf", "serif": "librebaskerville/LibreBaskerville-Bold.ttf", "script": "kaushan/KaushanScript-Regular.ttf"}


class Panel:
    """One sign, with places given as shares of its width and height from the upper left corner."""

    def __init__(self, width, height, ground):
        self.w, self.h = width * UP, height * UP
        self.image = Image.new("RGB", (self.w, self.h), ground)
        self.draw = ImageDraw.Draw(self.image)

    def border(self, colour, inset=0.014, thick=0.012):
        a, t, r = self.w * inset, int(self.w * thick), self.w * 0.045
        self.draw.rounded_rectangle([a, a, self.w - a, self.h - a], r, outline=colour, width=t)

    def text(self, words, x, y, size, colour=WHITE, face="gothic", spread=0.0, stretch=1.0, side=0):
        """Words centred on a place, or beginning there (side -1), or ending there (1); `size` is the height of a capital
        letter as a share of the sign."""
        font = ImageFont.truetype(str(RAW / "fonts" / FONTS[face]), int(self.h * size / 0.7))
        gaps = [font.getlength(c) + spread * font.size for c in words]
        w, h = int(sum(gaps)) + 8, int(font.size * 1.6)
        mask = Image.new("L", (w, h))
        d, at = ImageDraw.Draw(mask), 4
        for c, g in zip(words, gaps):
            d.text((at, h * 0.75), c, font=font, fill=255, anchor="ls")
            at += g
        if stretch != 1:
            mask = mask.resize((int(w * stretch), h), Image.LANCZOS)
        self.image.paste(Image.new("RGB", mask.size, colour), (int(self.w * x - mask.width * (1 + side) / 2), int(self.h * y - h * 0.75 + font.size * 0.35)), mask)

    def box(self, x0, y0, x1, y1, colour):
        self.draw.rectangle([self.w * x0, self.h * y0, self.w * x1, self.h * y1], fill=colour)

    def shape(self, points, colour):
        self.draw.polygon([(self.w * x, self.h * y) for x, y in points], fill=colour)

    def arrow(self, x, y, size, lean=0.0, colour=WHITE):
        """An arrow pointing down, or leaning to one side."""
        s = size * self.h
        c, n = np.cos(lean), np.sin(lean)
        head = [(-0.42, 0.05), (0, 0.5), (0.42, 0.05), (0.13, 0.16), (0.13, -0.5), (-0.13, -0.5), (-0.13, 0.16)]
        self.draw.polygon([(self.w * x + s * (a * c - b * n), self.h * y + s * (a * n + b * c)) for a, b in head], fill=colour)

    def shield(self, x, y, size, number):
        """The Interstate shield."""
        s = size * self.h
        cx, cy = self.w * x, self.h * y
        side = [(0, 0.5), (0.27, 0.32), (0.45, 0.02), (0.44, -0.28), (0.36, -0.5), (0.18, -0.44), (0, -0.5)]
        ring = side + [(-a, b) for a, b in reversed(side[1:-1])]
        for k, colour in ((1.12, WHITE), (1.0, BLUE)):
            self.draw.polygon([(cx + s * a * k, cy + s * b * k) for a, b in ring], fill=colour)
        self.draw.polygon([(cx - s * 0.41, cy - s * 0.24), (cx + s * 0.41, cy - s * 0.24), (cx + s * 0.35, cy - s * 0.47), (cx + s * 0.18, cy - s * 0.42), (cx, cy - s * 0.47), (cx - s * 0.18, cy - s * 0.42), (cx - s * 0.35, cy - s * 0.47)], fill=(190, 40, 45))
        self.text(number, x, y + size * 0.08, size * 0.42, WHITE, "heavy")

    def done(self):
        return self.image.resize((self.w // UP, self.h // UP), Image.LANCZOS)


def tennessee():
    p = Panel(560, 208, BLUE)
    p.border(WHITE)
    # The outline of the state, simplified
    p.shape([(0.05, 0.72), (0.085, 0.5), (0.075, 0.42), (0.115, 0.18), (0.30, 0.18), (0.31, 0.13), (0.60, 0.13), (0.98, 0.085), (0.975, 0.16), (0.90, 0.32), (0.86, 0.36), (0.80, 0.50), (0.745, 0.62), (0.70, 0.72)], WHITE)
    p.text("Tennessee", 0.44, 0.36, 0.27, BLACK, "script", stretch=1.3)
    p.text("The Volunteer State", 0.47, 0.62, 0.062, BLACK, "serif")
    p.text("Welcomes You", 0.44, 0.85, 0.10, WHITE, "gothic", 0.05)
    # State flag
    p.box(0.85, 0.62, 0.94, 0.80, (200, 36, 44))
    p.box(0.932, 0.62, 0.94, 0.80, (30, 60, 140))
    p.draw.ellipse([p.w * 0.874, p.h * 0.65, p.w * 0.874 + p.h * 0.12, p.h * 0.77], fill=(30, 60, 140), outline=WHITE, width=UP)
    return p.done()


def arkansas():
    p = Panel(560, 220, WHITE)
    p.box(0, 0, 1, 0.19, BLUE)
    p.box(0, 0.81, 1, 1, BLUE)
    p.border(WHITE, 0.008, 0.007)
    p.text("WELCOME   TO", 0.5, 0.102, 0.08, WHITE, "serif", 0.06)
    p.text("Arkansas", 0.5, 0.45, 0.28, BLACK, "serif", -0.03)
    p.shape([(0.33, 0.44), (0.36, 0.38), (0.40, 0.39), (0.375, 0.45)], (20, 150, 95))
    p.text("THE  NATURAL  STATE", 0.5, 0.71, 0.075, (20, 140, 90), "serif", 0.06)
    p.text("BUCKLE UP FOR SAFETY", 0.5, 0.9, 0.075, WHITE, "serif", 0.05)
    return p.done()


def lines(width, height, ground, rows, face="gothic"):
    p = Panel(width, height, ground)
    p.border(WHITE)
    for words, y, size in rows:
        p.text(words, 0.5, y, size, WHITE, face, 0.03)
    return p


def nashville():
    p = Panel(312, 186, GREEN)
    p.border(WHITE)
    p.shield(0.27, 0.27, 0.32, "40")
    p.text("EAST", 0.62, 0.27, 0.15, spread=0.06)
    p.text("Nashville", 0.5, 0.58, 0.18, spread=0.02)
    p.arrow(0.15, 0.83, 0.18)
    p.arrow(0.85, 0.83, 0.18)
    return p.done()


def riverside():
    p = Panel(336, 240, (0, 0, 0))
    p.box(0, 0.12, 1, 0.83, GREEN)
    p.box(0.62, 0, 1, 0.135, GREEN)
    p.box(0, 0.83, 1, 1, BLUE)
    p.draw.rounded_rectangle([p.w * 0.012, p.h * 0.135, p.w * 0.988, p.h * 0.82], p.w * 0.03, outline=WHITE, width=int(p.w * 0.011))
    p.draw.rounded_rectangle([p.w * 0.63, p.h * 0.012, p.w * 0.988, p.h * 0.125], p.w * 0.02, outline=WHITE, width=int(p.w * 0.008))
    p.draw.rounded_rectangle([p.w * 0.012, p.h * 0.84, p.w * 0.988, p.h * 0.985], p.w * 0.03, outline=WHITE, width=int(p.w * 0.009))
    p.text("EXIT 1", 0.81, 0.068, 0.06)
    p.text("Riverside Dr", 0.5, 0.26, 0.12)
    p.text("Front St", 0.5, 0.43, 0.12)
    p.text("NORTH", 0.17, 0.575, 0.06, spread=0.05)
    p.text("SOUTH", 0.83, 0.575, 0.06, spread=0.05)
    p.arrow(0.28, 0.71, 0.15)
    p.arrow(0.72, 0.71, 0.15)
    p.text("WELCOME CENTER", 0.5, 0.91, 0.07, spread=0.02)
    return p.done()


def exit_only():
    """Seen only from behind in the photographs; the wording follows the next signs down the road."""
    p = Panel(330, 257, GREEN)
    p.box(0, 0.74, 1, 1, YELLOW)
    p.border(WHITE)
    p.draw.line([p.w * 0.02, p.h * 0.74, p.w * 0.98, p.h * 0.74], fill=WHITE, width=int(p.w * 0.011))
    p.text("EXIT 1", 0.80, 0.12, 0.075)
    p.text("Riverside Dr", 0.5, 0.33, 0.13)
    p.text("Front St", 0.5, 0.56, 0.13)
    p.text("EXIT", 0.24, 0.87, 0.10, BLACK, spread=0.03)
    p.text("ONLY", 0.76, 0.87, 0.10, BLACK, spread=0.03)
    p.arrow(0.5, 0.87, 0.20, colour=BLACK)
    return p.done()


def south_front():
    p = Panel(300, 216, GREEN)
    p.box(0, 0.78, 1, 1, BLUE)
    p.border(WHITE)
    for words, y in (("South Front St", 0.17), ("Riverside Dr", 0.36)):
        p.text(words, 0.5, y, 0.12)
    p.arrow(0.5, 0.60, 0.22, -2.4)
    p.text("Welcome Center", 0.5, 0.88, 0.09)
    return p.done()


def north_front():
    p = Panel(210, 120, GREEN)
    p.border(WHITE)
    p.text("North Front St", 0.5, 0.33, 0.20, stretch=0.8)
    p.arrow(0.5, 0.70, 0.36, 2.4)
    return p.done()


def exit1():
    p = Panel(108, 108, GREEN)
    p.border(WHITE, 0.03, 0.022)
    p.text("EXIT", 0.5, 0.27, 0.18, spread=0.04)
    p.text("1", 0.30, 0.66, 0.34, face="heavy")
    p.arrow(0.66, 0.66, 0.42, -2.36)
    return p.done()


def board(feet):
    p = Panel(126, 90, WHITE)
    p.text(feet, 0.5, 0.5, 0.62, BLACK, "heavy", stretch=1.0)
    return p.done()


NAVY, PALE, WATER = (22, 44, 84), (164, 190, 206), (86, 178, 220)


def crossing_name():
    """The lintel of the gates to Big River Crossing: blue letters on galvanised steel, a gap for the diamond."""
    p = Panel(520, 38, (142, 147, 150))
    p.text("BIG RIVER", 0.205, 0.5, 0.60, NAVY, "heavy", 0.08)
    p.text("CROSSING", 0.795, 0.5, 0.60, NAVY, "heavy", 0.08)
    return p.done()


def crossing_diamond():
    """Emblem with the line of the bridge over three waves; the corners stay empty."""
    p = Panel(112, 112, (0, 0, 0))
    ring = lambda k: [(0.5 + k * a, 0.5 + k * b) for a, b in ((0, -0.5), (0.5, 0), (0, 0.5), (-0.5, 0))]
    for k, colour in ((1.0, NAVY), (0.86, PALE), (0.78, NAVY)):
        p.shape(ring(k), colour)
    p.box(0.27, 0.42, 0.73, 0.455, PALE)
    for i in range(3):
        half = 0.23 - 0.045 * i
        x = np.linspace(-half, half, 41)
        y = 0.525 + 0.07 * i + 0.012 * np.sin(x * 2 * np.pi / 0.115)
        p.shape([*zip(0.5 + x, y), *zip(0.5 + x[::-1], y[::-1] + 0.032)], WATER)
    return p.done()


def crossing_leaf(rows, flip):
    """Half a diamond on a gate leaf, its long side at the hinge."""
    p = Panel(150, 300, (0, 0, 0))
    m = (lambda x: 1 - x) if flip else (lambda x: x)
    p.shape([(m(0), 0), (m(1), 0.5), (m(0), 1)], NAVY)
    for words, y, size, colour, wide in rows:
        p.text(words, m(wide), y, size, colour, "heavy" if size > 0.03 else "gothic")
    return p.done()


def crossing_rules():
    """A board of rules by the gate. The real wording is not known; this one says what the opening hours imply."""
    p = Panel(124, 160, WHITE)
    red = (178, 34, 40)
    p.box(0, 0, 1, 0.2, red)
    p.text("TRAIL RULES", 0.5, 0.10, 0.075, WHITE, "heavy", 0.02)
    for i, words in enumerate(("Open 6 AM to 10 PM", "Keep to the right", "Cyclists yield", "No motor vehicles", "Stay off the tracks", "Trains at any hour")):
        p.text(words, 0.5, 0.29 + 0.108 * i, 0.047, BLACK, "gothic")
    p.border(red, 0.02, 0.018)
    return p.done()


def span(p, x0, x1, y, rise, colour, thick, posts=0, sag=False):
    """One arch of a bridge in outline, with its hangers."""
    x = np.linspace(x0, x1, 49)
    k = (x - x0) / (x1 - x0) * 2 - 1
    top = y - rise * (1 - k * k)
    p.shape([*zip(x, top - thick), *zip(x[::-1], top[::-1] + thick)], colour)
    for i in range(1, posts):
        at = x0 + (x1 - x0) * i / posts
        h = y - rise * (1 - ((at - x0) / (x1 - x0) * 2 - 1) ** 2)
        p.box(at - 0.0012, h, at + 0.0012, y, colour)


def dusk(p, stops):
    """An evening sky from top to bottom."""
    for i in range(p.h):
        f = i / p.h * (len(stops) - 1)
        k = min(int(f), len(stops) - 2)
        c = tuple(int(a + (b - a) * (f - k)) for a, b in zip(stops[k], stops[k + 1]))
        p.draw.line([(0, i), (p.w, i)], fill=c)


def board_evening():
    """Invented picture for the drivers who come from Arkansas: the two arches in lights."""
    p = Panel(560, 165, (12, 18, 40))
    dusk(p, [(16, 22, 52), (52, 40, 86), (196, 92, 72), (246, 176, 96), (40, 44, 78), (18, 24, 48)])
    for i, x in enumerate((0.06, 0.29)):
        span(p, x, x + 0.23, 0.66, 0.40, (250, 238, 206), 0.011, 12)
    p.box(0, 0.655, 1, 0.675, (22, 22, 40))
    p.text("GOOD EVENING,", 0.765, 0.30, 0.125, (255, 246, 226), "heavy", 0.05)
    p.text("Memphis", 0.765, 0.56, 0.25, (255, 214, 128), "script")
    p.text("next two exits to the river", 0.765, 0.84, 0.062, (226, 222, 230), "gothic", 0.03)
    return p.done()


def board_river():
    """Invented picture for the drivers who leave Memphis: the walk across the river."""
    p = Panel(560, 165, (24, 96, 112))
    dusk(p, [(238, 226, 196), (232, 214, 176), (120, 170, 168), (36, 104, 118), (22, 70, 88)])
    dark = (40, 46, 56)
    for x in (0.05, 0.20, 0.35):  # trusses in outline
        p.shape([(x, 0.52), (x + 0.03, 0.30), (x + 0.12, 0.30), (x + 0.15, 0.52), (x + 0.145, 0.52), (x + 0.117, 0.325), (x + 0.033, 0.325), (x + 0.005, 0.52)], dark)
        for i in range(4):
            a = x + 0.03 + 0.0225 * i
            p.shape([(a, 0.31), (a + 0.0225, 0.52), (a + 0.0255, 0.52), (a + 0.003, 0.31)], dark)
    p.box(0.02, 0.51, 0.53, 0.55, dark)
    p.text("SEE YOU ACROSS", 0.765, 0.30, 0.12, dark, "heavy", 0.04)
    p.text("THE RIVER", 0.765, 0.53, 0.17, (178, 58, 44), "heavy", 0.04)
    p.text("Big River Crossing, on foot or by bike", 0.765, 0.82, 0.058, WHITE, "gothic", 0.02)
    return p.done()


def diamond(p, x, y, size, colour):
    """A square standing on its corner; size: from corner to corner, as a share of the width."""
    h = size / 2
    p.shape([(x, y - h * p.w / p.h), (x + h, y), (x, y + h * p.w / p.h), (x - h, y)], colour)


BAND, GREY = (36, 158, 222), (150, 156, 160)


def state_line():
    """The marker on Big River Crossing where Tennessee ends: a blue band over the railing with four diamonds on it."""
    p = Panel(128, 407, (0, 0, 0))
    p.box(0.346, 0, 0.654, 1, BAND)
    y, k = 0.36, p.w / p.h
    diamond(p, 0.5, y, 0.97, GREY)
    for dx, dy, colour in ((0, -1, (26, 30, 90)), (-1, 0, BAND), (1, 0, BAND), (0, 1, (26, 30, 90))):
        diamond(p, 0.5 + dx * 0.225, y + dy * 0.225 * k, 0.41, colour)
    diamond(p, 0.5, y - 0.105, 0.09, WHITE)
    diamond(p, 0.5, y - 0.105, 0.06, (26, 30, 90))
    p.text("BIG RIVER", 0.5, y - 0.068, 0.0125, WHITE, "heavy")
    p.text("CROSSING", 0.5, y - 0.048, 0.0085, BAND, "gothic", 0.1)
    p.text("<AR", 0.275, y, 0.022, WHITE, "heavy")
    p.text("TN>", 0.725, y, 0.022, WHITE, "heavy")
    p.text("STATE", 0.5, y + 0.053, 0.0145, WHITE, "heavy", 0.04)
    p.text("LINE", 0.5, y + 0.080, 0.026, BAND, "heavy", 0.03)
    return p.done()


def love_locks():
    """A plea beside it. Below the blue words the real one has small print that no photograph shows sharply."""
    p = Panel(150, 150, (0, 0, 0))
    diamond(p, 0.5, 0.5, 1.0, GREY)
    diamond(p, 0.5, 0.5, 0.92, (26, 30, 90))
    p.text("BIG RIVER", 0.5, 0.275, 0.045, WHITE, "heavy")
    p.text("CROSSING", 0.5, 0.33, 0.03, BAND, "gothic", 0.1)
    for i, words in enumerate(("YOUR LOVE MAY BE", "ETERNAL BUT YOUR", "LOCK WON'T BE.")):
        p.text(words, 0.5, 0.435 + 0.066 * i, 0.041, BAND, "heavy")
    for i, half in enumerate((0.21, 0.17, 0.12)):
        p.box(0.5 - half, 0.645 + 0.04 * i, 0.5 + half, 0.655 + 0.04 * i, (120, 126, 158))
    return p.done()


def harahan_plaque():
    """The bronze plate on the eastern portal, as cast in 1916."""
    p = Panel(320, 420, (108, 108, 90))
    grain = np.random.default_rng(1916).random((13, 10))
    patina = np.asarray(Image.fromarray((grain * 255).astype(np.uint8)).resize((p.w, p.h), Image.BICUBIC), float)[..., None] / 255
    p.image.paste(Image.fromarray((np.array([92, 96, 80]) * (1 - patina) + np.array([140, 136, 122]) * patina).astype(np.uint8)))
    rim, ink = (186, 188, 148), (188, 194, 168)
    p.draw.rounded_rectangle([p.w * 0.045, p.h * 0.035, p.w * 0.955, p.h * 0.965], p.w * 0.05, outline=rim, width=int(p.w * 0.013))
    p.border(rim, 0.006, 0.010)
    p.text("HARAHAN BRIDGE", 0.5, 0.115, 0.038, ink, "gothic", 0.12)
    p.text("ARKANSAS & MEMPHIS RAILWAY BRIDGE & TERMINAL COMPANY", 0.5, 0.178, 0.0215, ink, "gothic", stretch=0.655)
    for i, (name, office) in enumerate((("A. C. RIDGWAY", "PRESIDENT"), ("F. H. BRITTON", "VICE-PRESIDENT"), ("G. H. CROSBY", "SECRETARY & TREASURER"), ("J. W. CANADA", "GENERAL COUNSEL"))):
        p.text(name, 0.095, 0.240 + 0.049 * i, 0.0215, ink, "gothic", 0.0, 0.9, side=-1)
        p.text(office, 0.905, 0.240 + 0.049 * i, 0.0215, ink, "gothic", 0.0, 0.88, side=1)
    p.text("DIRECTORS", 0.5, 0.455, 0.026, ink, "gothic", 0.06)
    for i, (a, b) in enumerate((("A. C. RIDGWAY", "C. D. PURDON"), ("ALEX ROBERTSON", "J. G. DREW"), ("F. H. BRITTON", "C. A. MORSE"))):
        p.text(a, 0.115, 0.518 + 0.049 * i, 0.0215, ink, "gothic", 0.03, side=-1)
        p.text(b, 0.885, 0.518 + 0.049 * i, 0.0215, ink, "gothic", 0.03, side=1)
    for words, y, size in (("CONSULTING ENGINEER IN CHARGE", 0.685, 0.0205), ("RALPH MODJESKI", 0.735, 0.025), ("RESIDENT ENGINEER", 0.797, 0.0205), ("M. B. CASE", 0.845, 0.025), ("1916", 0.905, 0.034)):
        p.text(words, 0.5, y, size, ink, "gothic", 0.06)
    return p.done()


def arkansas_blue():
    """Over the road of the Memphis & Arkansas Bridge, read from a photograph of 2023."""
    p = Panel(364, 260, (20, 102, 168))
    p.box(0, 0.285, 1, 0.72, WHITE)
    p.border(WHITE, 0.008, 0.007)
    p.text("WELCOME TO", 0.5, 0.155, 0.0725, WHITE, "serif", 0.02, stretch=0.82)
    p.text("Arkansas", 0.5, 0.465, 0.215, BLACK, "script")
    p.shape([(0.315, 0.455), (0.335, 0.40), (0.372, 0.395), (0.355, 0.46)], (20, 150, 95))
    p.text("THE NATURAL STATE", 0.5, 0.662, 0.054, (20, 140, 90), "serif", 0.03)
    p.text("BUCKLE UP FOR SAFETY", 0.5, 0.855, 0.066, WHITE, "serif", -0.01)
    return p.done()


PANELS = {
    "state_line": state_line,
    "love_locks": love_locks,
    "harahan_plaque": harahan_plaque,
    "crossing_name": crossing_name,
    "crossing_rules": crossing_rules,
    "board_evening": board_evening,
    "board_river": board_river,
    "crossing_diamond": crossing_diamond,
    "crossing_share": lambda: crossing_leaf((("SHARE YOUR", 0.41, 0.036, WATER, 0.36), ("EXPERIENCE", 0.465, 0.036, WATER, 0.36), ("#BigRiverCrossing", 0.535, 0.022, WHITE, 0.33), ("@BigRiverCrossing", 0.575, 0.022, WHITE, 0.33)), True),
    "crossing_hours": lambda: crossing_leaf((("OPEN DAILY", 0.39, 0.036, WATER, 0.33), ("6:00AM - 10:00PM", 0.44, 0.028, WATER, 0.36), ("Gates are locked after hours", 0.50, 0.0165, WHITE, 0.36), ("and in inclement weather", 0.53, 0.0165, WHITE, 0.33)), False),
    "tennessee": tennessee,
    "arkansas": arkansas,
    "welcome_center": lambda: lines(324, 176, BLUE, (("TENNESSEE", 0.15, 0.115), ("WELCOME CENTER", 0.38, 0.115), ("EXIT 1", 0.60, 0.115), ("NO TRUCKS", 0.84, 0.115))).done(),
    "river": lambda: lines(300, 130, GREEN, (("Mississippi", 0.31, 0.21), ("River", 0.70, 0.21))).done(),
    "nashville": nashville,
    "riverside": riverside,
    "exit_only": exit_only,
    "south_front": south_front,
    "north_front": north_front,
    "exit1": exit1,
    "arkansas_blue": arkansas_blue,
}
WIDE = 1024
GAP = 4


def atlas(names):
    """Packs the signs, the largest first, each as high up as it fits. Returns the header entry and the picture as RGBA
    bytes, first row on top; pure black stands for the empty place beside an exit tab."""
    done = {n: PANELS[n]() if n in PANELS else board(n[6:]) for n in dict.fromkeys(names)}
    at, free = {}, [(GAP, GAP, WIDE, 1 << 14)]  # empty rectangles that may overlap: left, top, right, bottom
    for name, im in sorted(done.items(), key=lambda kv: -kv[1].height * kv[1].width):
        w, h = im.width + GAP, im.height + GAP
        x, y = min(((a, b) for a, b, c, d in free if c - a >= w and d - b >= h), key=lambda q: (q[1] + h, q[0]))
        at[name] = [x, y, im.width, im.height]
        rest = []
        for a, b, c, d in free:
            if a >= x + w or c <= x or b >= y + h or d <= y:
                rest.append((a, b, c, d))
            else:
                rest += [r for r in ((a, b, x, d), (x + w, b, c, d), (a, b, c, y), (a, y + h, c, d)) if r[2] - r[0] > 40 and r[3] - r[1] > 40]
        inside = lambda r, s: r[0] >= s[0] and r[1] >= s[1] and r[2] <= s[2] and r[3] <= s[3]
        rest = list(dict.fromkeys(rest))
        free = [r for r in rest if not any(s != r and inside(r, s) for s in rest)]
    height = int(np.ceil(max(y + h + GAP for _, y, _, h in at.values()) / 128) * 128)
    sheet = Image.new("RGB", (WIDE, height), (90, 92, 94))
    for name, im in done.items():
        sheet.paste(im, tuple(at[name][:2]))
    rgb = np.asarray(sheet)
    rgba = np.dstack([rgb, np.where(rgb.max(2) > 8, 255, 0).astype(np.uint8)])
    return {"width": WIDE, "height": height, "at": at}, rgba.tobytes()


if __name__ == "__main__":
    import sys

    head, data = atlas([*PANELS, "board_50", "board_60", "board_70", "board_80", "board_90"])
    Image.frombytes("RGBA", (head["width"], head["height"]), data).convert("RGB").save(sys.argv[1])
    print(head)
