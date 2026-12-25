"""Words, figures and wall paintings for the sides of the cars.

Lettering is plain: open typefaces, no emblem of any company. The picture holds two readings of every word: how far each
point is from the edge of a letter (red, sharp from close by) and how much of it is covered (green, right from afar).
The graffiti are abstract originals, drawn here by a seeded script; they spell nothing.
"""

import functools

import numpy as np
import shapely
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

from mesh_format import lettering

WIDE, PAD, REACH = 1024, 7, 6.0  # width of the picture, border around a word and reach of the distances, pixels

# Text: typeface, weight, height of its capitals in pixels, extra space between letters in heights.
SANS, HEAVY, ROMAN, NARROW = ("barlow", 700), ("archivo-black", 400), ("gelasio", 700), ("barlow-condensed", 600)
WORDS = {
    "UNION PACIFIC": (HEAVY, 44, 0.02), "BNSF": (HEAVY, 52, 0.06), "CN": (HEAVY, 60, 0.0), "NORFOLK SOUTHERN": (HEAVY, 34, 0.04), "CSX": (HEAVY, 56, 0.04), "Amtrak": (("open-sans", 700), 48, 0.0), "AMTRAK": (("open-sans", 700), 34, 0.30),
    # Names on containers and trailers' boxes are invented: birds of the river.
    "PELICAN": (HEAVY, 40, 0.10), "HERON": (("montserrat", 800), 44, 0.12), "EGRET": (("josefin-sans", 700), 44, 0.14), "TERN": (("league-gothic", 400), 60, 0.10), "KINGFISHER": (("oswald", 700), 42, 0.06), "KESTREL": (("jost", 700), 42, 0.10), "BITTERN": (("rokkitt", 800), 42, 0.06), "GREBE": (("righteous", 400), 44, 0.06), "OSPREY": (("anton", 400), 46, 0.08), "SWIFT WATER": (("cabin", 700), 34, 0.04),
    # Reporting marks: also invented.
    "BLUF": (SANS, 30, 0.05), "DELT": (SANS, 30, 0.05), "WOLF": (SANS, 30, 0.05), "COTN": (SANS, 30, 0.05), "RIVR": (SANS, 30, 0.05), "HATC": (SANS, 30, 0.05),
    "PLCU": (NARROW, 26, 0.05), "HRNU": (NARROW, 26, 0.05),
    # Trolleys
    "MAIN STREET TROLLEY": (ROMAN, 32, 0.06), "MEMPHIS, TENNESSEE": (ROMAN, 24, 0.10), "MATA": (ROMAN, 28, 0.06),
    "MAIN STREET": (NARROW, 26, 0.06), "RIVERFRONT LOOP": (NARROW, 26, 0.04), "MEDICAL CENTER": (NARROW, 26, 0.04), "NOT IN SERVICE": (NARROW, 26, 0.04),
    # Cards above the windows of the trolleys
    "HOLD ON, PLEASE": (("limelight", 400), 24, 0.03), "HOT TAMALES": (("rye", 400), 26, 0.03), "BLUES TONIGHT": (("lobster", 400), 28, 0.02), "FISH ON FRIDAY": (("pacifico", 400), 26, 0.02), "RIVER ICE CO.": (("bevan", 400), 24, 0.03), "SHOES SHINED": (("oswald", 600), 26, 0.05), "RIDE THE LOOP": (("righteous", 400), 26, 0.03), "SEE THE RIVER": (("anton", 400), 26, 0.04),
    # Level crossings
    "RAILROAD": (NARROW, 30, 0.04), "CROSSING": (NARROW, 30, 0.04), "TRACKS": (NARROW, 22, 0.04),
}
BLOCKS = {
    "stencil1": ["CAPY   223500", "LD LMT 222900", "LT WT   63100"],
    "stencil2": ["BLT 08-06", "EXW 10-8", "IL 60-9"],
    "stencil3": ["KEEP OFF", "NO AIR  NO HAND BRAKE"],
}
DIGITS = {"sans": SANS, "roman": ("source-serif-4", 700)}
# The first and the last hang only inside; see stock.frag.glsl.
CARDS = ["HOLD ON, PLEASE", "HOT TAMALES", "BLUES TONIGHT", "FISH ON FRIDAY", "RIVER ICE CO.", "SHOES SHINED", "SEE THE RIVER", "RIDE THE LOOP"]


def draw(shapes, w, h, scale, dx, dy):
    """Shapes (y up) as covered pixels, four samples a side."""
    k = 4
    img = Image.new("L", (w * k, h * k), 0)
    pen = ImageDraw.Draw(img)
    at = lambda ring: [((x * scale + dx) * k, (h - dy - y * scale) * k) for x, y in ring.coords]
    for s in shapes:
        for p in getattr(s, "geoms", [s]):
            if p.is_empty or p.geom_type != "Polygon":
                continue
            pen.polygon(at(p.exterior), fill=255)
            for r in p.interiors:
                pen.polygon(at(r), fill=0)
    big = np.asarray(img) > 127
    far = ndimage.distance_transform_edt(big) - ndimage.distance_transform_edt(~big)
    small = lambda a: a.reshape(h, k, w, k).mean((1, 3))
    return small(np.clip(far / k / REACH * 0.5 + 0.5, 0, 1)), small(big.astype(float))


@functools.cache
def capital(face):
    """Real height of a capital: some typefaces state another one."""
    return lettering("H", *face)[0][0].bounds[3]


def word(text, face, px, spacing=0.0):
    font, weight = face
    shapes, width = lettering(text, font, weight, 1 / capital(face), spacing, curve=6)
    w, h = int(np.ceil(width * px)) + 2 * PAD, int(px * 1.34) + 2 * PAD
    dy = PAD + px * 0.27  # room for descenders
    return (*draw(shapes, w, h, px, PAD, dy), dict(size=(w / px, h / px), middle=((w / 2 - PAD) / px, (h / 2 - dy) / px), width=width))


def block(lines, px=13):
    """A few lines of small print."""
    out, y, wide = [], 0.0, 0.0
    for text in lines:
        shapes, width = lettering(text, *SANS, 1.0, 0.06, curve=3)
        out += [shapely.affinity.translate(s, 0, y) for s in shapes]
        wide = max(wide, width)
        y -= 1.7
    top, low = 1.0, y + 1.7
    w, h = int(np.ceil(wide * px)) + 2 * PAD, int(np.ceil((top - low) * px)) + 2 * PAD
    a, b = draw([shapely.affinity.translate(s, 0, -low) for s in out], w, h, px, PAD, PAD)
    return a, b, dict(size=(w / px, h / px), middle=(wide / 2, (top - low) / 2), width=wide)


def digits(face, px=40):
    """Ten figures in cells of one width."""
    font, weight = face
    drawn = [lettering(str(k), font, weight, 1.0, 0.0, curve=6) for k in range(10)]
    pitch = max(w for _, w in drawn) + 0.04
    cw, h = int(np.ceil(pitch * px)) + 2, px + 2 * PAD
    a, b = np.zeros((h, cw * 10)), np.zeros((h, cw * 10))
    for k, (shapes, width) in enumerate(drawn):
        x = (cw - width * px) / 2
        a[:, k * cw : (k + 1) * cw], b[:, k * cw : (k + 1) * cw] = draw(shapes, cw, h, px, x, PAD)
    return a, b, dict(size=(cw / px, h / px), middle=(cw / px / 2, 0.5), width=cw / px)


def atlas():
    """The picture, and for each word its place in it (fractions) and its measures in heights of a capital."""
    items = [(name, *word(name, *how)) for name, how in WORDS.items()]
    items += [(name, *block(lines)) for name, lines in BLOCKS.items()]
    items += [(f"digits.{name}", *digits(face)) for name, face in DIGITS.items()]
    items.sort(key=lambda i: -i[1].shape[0])
    x = y = row = 0
    spots = []
    for name, a, b, about in items:
        h, w = a.shape
        if x + w > WIDE:
            x, y, row = 0, y + row, 0
        spots.append((x, y))
        x, row = x + w, max(row, h)
    high = int(np.ceil((y + row) / 64)) * 64
    img = np.zeros((high, WIDE, 3), np.uint8)
    img[..., 0] = 0
    cells = {}
    for (name, a, b, about), (x, y) in zip(items, spots):
        h, w = a.shape
        img[y : y + h, x : x + w, 0] = np.round(a * 255)
        img[y : y + h, x : x + w, 1] = np.round(b * 255)
        cells[name] = dict(at=(x / WIDE, y / high, w / WIDE, h / high), **about)
    return Image.fromarray(img), cells


# Graffiti ---------------------------------------------------------------------------------------------------------------

PAINTS = [
    ((236, 236, 230), (30, 118, 190), (18, 20, 30)), ((250, 206, 60), (230, 92, 30), (26, 20, 20)), ((126, 214, 212), (28, 96, 150), (16, 22, 40)),
    ((238, 130, 176), (150, 40, 120), (30, 14, 34)), ((176, 214, 80), (40, 128, 76), (16, 30, 22)), ((222, 222, 220), (140, 146, 150), (20, 20, 22)),
    ((246, 160, 60), (190, 40, 40), (250, 244, 230)), ((150, 120, 210), (70, 50, 150), (240, 236, 246)), ((90, 180, 236), (240, 240, 236), (180, 30, 50)),
    ((240, 226, 170), (120, 60, 40), (30, 24, 20)), ((60, 190, 150), (20, 70, 110), (246, 240, 210)), ((230, 60, 60), (120, 16, 30), (240, 236, 230)),
    ((250, 236, 90), (50, 160, 90), (24, 34, 40)), ((200, 206, 214), (60, 90, 160), (250, 120, 60)), ((255, 150, 120), (200, 60, 110), (40, 20, 50)), ((180, 230, 240), (110, 80, 190), (22, 18, 40)),
]
GW, GH = 512, 128


def figure(rng, w):
    """One sign that looks like a letter and is none: a fat stroke through three to five points."""
    n = rng.integers(3, 6)
    y = np.linspace(0.06, 0.94, n) if rng.random() < 0.6 else rng.uniform(0.05, 0.95, n)
    pts = np.stack([rng.uniform(0.05, 0.95, n) * w, y if rng.random() < 0.5 else y[::-1]], 1)
    fat = rng.uniform(0.13, 0.19)
    style = dict(cap_style="round", join_style="round") if rng.random() < 0.55 else dict(cap_style="flat", join_style="mitre")
    shape = shapely.LineString(pts).buffer(fat, **style)
    if rng.random() < 0.5:
        c = pts[rng.integers(0, n)]
        shape = shape | shapely.Point(*c).buffer(fat * 1.5) - shapely.Point(*c).buffer(fat * 0.55)
    if rng.random() < 0.35:
        a = pts[-1]
        shape = shape | shapely.Polygon([(a[0] - 0.2, a[1] - 0.05), (a[0] + 0.42, a[1] + 0.05), (a[0] - 0.05, a[1] + 0.34)]).buffer(0.02)
    return shape & shapely.box(-0.6, -0.12, w + 0.6, 1.14)


def piece(k):
    """One painting: shadow, outline, fill that changes its colour from top to bottom, highlights, drips."""
    rng = np.random.default_rng(900 + k)
    light, deep, line = PAINTS[k % len(PAINTS)]
    n = int(rng.integers(4, 7))
    figures, x = [], 0.0
    for _ in range(n):
        w = rng.uniform(0.5, 0.78)
        g = shapely.affinity.rotate(figure(rng, w), rng.uniform(-9, 9))
        figures.append(shapely.affinity.translate(g, x, rng.uniform(-0.05, 0.05)))
        x += w * rng.uniform(0.86, 1.0)
    whole = shapely.union_all(figures)
    x0, y0, x1, y1 = whole.bounds
    s = min((GW - 44) / (x1 - x0), (GH - 34) / (y1 - y0))
    r = min((GW - 44) / (x1 - x0), s * rng.uniform(1.35, 1.75))  # pulled wide, as sides of cars ask for
    left = (GW - r * (x1 - x0)) / 2
    put = lambda g: shapely.affinity.affine_transform(g, [r, 0, 0, -s, left - r * x0, GH - 15 + s * y0 - (GH - 30 - s * (y1 - y0)) / 2])
    big = 3
    img = Image.new("RGBA", (GW * big, GH * big), (0, 0, 0, 0))

    def fill(g, color):
        layer = Image.new("L", img.size, 0)
        pen = ImageDraw.Draw(layer)
        for p in getattr(g, "geoms", [g]):
            if p.geom_type == "Polygon" and not p.is_empty:
                pen.polygon([(a * big, b * big) for a, b in p.exterior.coords], fill=255)
                for r in p.interiors:
                    pen.polygon([(a * big, b * big) for a, b in r.coords], fill=0)
        if not isinstance(color, Image.Image):
            color = Image.new("RGBA", img.size, (*color, 255))
        img.paste(color, (0, 0), layer)

    whole = put(whole)
    if k % 3 == 0:  # a cloud behind it
        c = put(shapely.box(x0, y0 + 0.1, x1, y1 - 0.1)).segmentize(26)
        fill(shapely.union_all([shapely.Point(q).buffer(rng.uniform(9, 15)) for q in c.exterior.coords] + [c]) & shapely.box(3, 3, GW - 3, GH - 3), tuple(int(v * 0.55 + 90) for v in deep))
    depth = shapely.union_all([shapely.affinity.translate(whole.buffer(3), -t, t * 0.8) for t in range(0, 10, 2)])
    fill(depth & shapely.box(2, 2, GW - 2, GH - 2), line)
    ramp = np.linspace(0, 1, GH * big)[:, None, None]
    noise = ndimage.gaussian_filter(rng.standard_normal((GH * big, GW * big)), 14) * 9
    mixed = np.clip(ramp * 1.3 - 0.15 + noise[..., None], 0, 1)
    body = np.concatenate([np.array(light) * (1 - mixed) + np.array(deep) * mixed, np.full((GH * big, GW * big, 1), 255)], 2).astype(np.uint8)
    body = Image.fromarray(body, "RGBA")
    for g in figures:
        g = put(g)
        fill(g.buffer(2.6), line)
        fill(g, body)
        shine = (g.buffer(-3.2) - shapely.affinity.translate(g.buffer(-3.2), 2.2, 2.6)).buffer(-0.35)
        fill(shine, tuple(int(v + (255 - v) * 0.75) for v in light))
    pen = ImageDraw.Draw(img)
    for _ in range(int(rng.integers(3, 9))):
        a = rng.uniform(left + 20, GW - left - 20) * big
        b = rng.uniform(0.6, 0.8) * GH * big
        pen.line([(a, b), (a, b + rng.uniform(0.08, 0.22) * GH * big)], fill=(*(line if rng.random() < 0.6 else deep), 255), width=int(rng.integers(3, 6)))
    img = img.filter(ImageFilter.GaussianBlur(1.1)).resize((GW, GH), Image.LANCZOS)
    a = np.asarray(img).astype(float)
    # Dirt and sun took some of the paint with them.
    worn = ndimage.gaussian_filter(rng.standard_normal((GH, GW)), 2.0)
    a[..., 3] *= np.clip(0.93 - np.clip(worn * 2.2 - 0.55, 0, 0.6), 0, 1)
    grey = a[..., :3].mean(2, keepdims=True)
    a[..., :3] = (a[..., :3] * 0.86 + grey * 0.14) * 0.95
    return np.clip(a, 0, 255).astype(np.uint8)


def graffiti():
    """Sixteen paintings, two beside each other, transparent around them."""
    out = np.zeros((GH * 8, GW * 2, 4), np.uint8)
    for k in range(16):
        out[(k // 2) * GH : (k // 2 + 1) * GH, (k % 2) * GW : (k % 2 + 1) * GW] = piece(k)
    # Colour runs on under the transparent parts, so that no dark rim appears when the picture is made smaller.
    solid = out[..., 3] > 60
    near = ndimage.distance_transform_edt(~solid, return_distances=False, return_indices=True)
    out[..., :3] = np.where(solid[..., None], out[..., :3], out[..., :3][near[0], near[1]])
    return Image.fromarray(out, "RGBA")


if __name__ == "__main__":
    import sys

    img, cells = atlas()
    img.save(sys.argv[1] + "_letters.png")
    print(img.size, len(cells))
    graffiti().save(sys.argv[1] + "_graffiti.png")
