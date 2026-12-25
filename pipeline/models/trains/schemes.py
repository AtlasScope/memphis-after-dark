"""Which words, figures and paintings a car carries, and where. One list per kind of car and owner.

Places are metres in the car's own axes: z along it (the front is at -z), y above the rail. Everything is painted on
both sides so that it can be read; `ends` puts it on the front and the rear instead (then the first number is x).
"""

WORD, NUMBER, NAME, PAINTING = range(4)
RIGHT, LEFT, SIDES, FRONT, REAR = 1, 2, 3, 4, 8
BIRDS = ["PELICAN", "HERON", "EGRET", "TERN", "KINGFISHER", "KESTREL", "BITTERN", "GREBE", "OSPREY", "SWIFT WATER"]
MARKS = ["BLUF", "DELT", "WOLF", "COTN", "RIVR", "HATC"]
# Words that single cars choose from: numbers below are places in this list.
NAMES = BIRDS + MARKS + ["PLCU", "HRNU", "MAIN STREET", "RIVERFRONT LOOP", "MEDICAL CENTER", "NOT IN SERVICE"]


def word(text, z, y, cap, faces=SIDES, color=None, long=None):
    """long: metres from the first letter to the last, for sign writing that is narrower or wider than the typeface."""
    return dict(kind=WORD, text=text, z=z, y=y, cap=cap, faces=faces, color=color, long=long)


def number(z, y, cap, count=4, faces=SIDES, face="sans", color=None, wide=1.0):
    return dict(kind=NUMBER, text=f"digits.{face}", z=z, y=y, cap=cap, count=count, faces=faces, color=color, wide=wide)


def name(which, z, y, cap, faces=SIDES, color=None, room=99.0):
    """A word of the single car's own: the first or the second it was given. room: longest it may be."""
    return dict(kind=NAME, text=None, z=z, y=y, cap=cap, count=which, faces=faces, color=color, wide=room)


def painting(z, y, wide, high, chance):
    return dict(kind=PAINTING, text=None, z=z, y=y, cap=high, count=0, faces=SIDES, color=None, wide=wide, chance=chance)


def freight(z, y, cap, stencil, back, y2, *more):
    """Mark and number near the left end as one reads, small print below, notes near the other end."""
    return [name(1, z, y, cap), number(z, y - cap * 1.45, cap, 6), word("stencil1", z, stencil, 0.075), word("stencil2", back, y2, 0.07), *more]


ROAD = {
    "UP": [word("UNION PACIFIC", 1.7, 3.02, 0.58), number(-7.3, 2.52, 0.40), number(-10.02, 2.35, 0.26, faces=FRONT)],
    "BNSF": [word("BNSF", 2.2, 3.10, 0.86), number(-7.3, 2.62, 0.36), number(10.4, 2.3, 0.24, faces=REAR)],
    "CN": [word("CN", 2.0, 2.95, 1.45), number(-7.3, 2.45, 0.40, color=(236, 236, 230))],
    "NS": [word("NORFOLK SOUTHERN", 1.8, 3.05, 0.50), number(-7.3, 2.48, 0.36)],
    "CSX": [word("CSX", 2.0, 3.0, 1.10), number(-7.3, 2.48, 0.40)],
}
SCHEMES = {
    "none": [],
    **{f"{kind}:{who}": marks for who, marks in ROAD.items() for kind in ("gevo", "sd70")},
    "gp38:CN": [word("CN", 2.0, 2.66, 1.15), number(-4.9, 2.25, 0.34, color=(236, 236, 230))],
    "gp38:BNSF": [word("BNSF", 1.6, 2.7, 0.70), number(-4.9, 2.25, 0.34)],
    "gp38:UP": [word("UNION PACIFIC", 1.4, 2.7, 0.50), number(-4.9, 2.25, 0.34)],
    "gp38:NS": [word("NORFOLK SOUTHERN", 1.6, 2.75, 0.40), number(-4.9, 2.25, 0.34)],
    "gp38:CSX": [word("CSX", 1.8, 2.7, 0.90), number(-4.9, 2.25, 0.34)],
    "charger": [word("AMTRAK", -5.15, 2.05, 0.30), number(9.65, 3.55, 0.42, 3)],
    "coach": [word("Amtrak", -10.6, 2.62, 0.34), number(10.9, 2.62, 0.17, 5)],
    "hopper": freight(-6.6, 3.62, 0.30, 2.56, 6.9, 3.4, painting(1.4, 2.42, 9.2, 2.1, 0.42), painting(-5.4, 3.0, 4.6, 1.3, 0.16)),
    "hopper2": freight(-6.4, 3.45, 0.32, 2.34, 6.6, 3.3, painting(0.8, 2.35, 8.6, 1.9, 0.36)),
    "tank": [name(1, -5.9, 2.95, 0.28), number(-5.9, 2.55, 0.28, 6), word("stencil1", -3.2, 2.62, 0.075), word("stencil2", 5.4, 2.6, 0.07), painting(1.8, 2.2, 5.6, 1.35, 0.14)],
    "gondola": [name(1, -6.2, 2.12, 0.28), number(-6.2, 1.70, 0.28, 6), word("stencil1", -3.9, 1.7, 0.07), painting(1.7, 1.78, 6.6, 1.35, 0.42)],
    "coal": [name(1, -5.6, 3.02, 0.28), number(-5.6, 2.60, 0.28, 6), word("stencil1", -5.6, 2.0, 0.07), painting(1.4, 2.2, 7.6, 1.8, 0.10)],
    "boxcar": freight(-5.6, 3.35, 0.34, 2.26, 5.9, 3.2, painting(-4.6, 2.05, 5.8, 1.75, 0.45), painting(4.8, 2.05, 5.6, 1.75, 0.5)),
    "hicube": freight(-6.9, 3.85, 0.36, 2.74, 7.2, 3.6, painting(-6.0, 2.2, 5.8, 1.9, 0.45), painting(6.0, 2.2, 6.0, 1.9, 0.5)),
    "autorack": [name(1, -12.95, 4.55, 0.24, room=1.3), number(-12.95, 4.15, 0.20, 6), painting(-4.2, 2.45, 9.6, 2.5, 0.24), painting(6.2, 2.45, 9.6, 2.5, 0.26)],
    "lumber": [name(1, 0.0, 4.36, 0.2), number(-10.9, 0.95, 0.12, 6)],
    "coil": [name(1, -5.6, 1.18, 0.24), number(5.2, 1.18, 0.24, 6), painting(2.6, 2.1, 4.6, 1.2, 0.2)],
    # Wells: the car's own mark low on its side, then a big name and a small code for each box. Boxes are 53 or 40 feet.
    "well": [name(1, -7.6, 0.86, 0.20), number(-6.2, 0.86, 0.20, 6), painting(1.8, 0.80, 5.4, 0.72, 0.16)],
    "box53": [name(0, 0.0, 2.28, 0.86, room=9.0), number(-6.9, 3.02, 0.17, 6)],
    "box40": [name(0, 0.0, 2.24, 0.92, room=8.0), number(-5.05, 2.92, 0.15, 6)],
    "top53": [name(2, 0.0, 5.05, 0.92, room=9.0), number(-6.9, 5.86, 0.17, 6)],
    "top40": [name(2, 0.0, 4.80, 0.92, room=8.0), number(-5.05, 5.72, 0.15, 6)],
    # Trolleys
    # Seen from outside both flanks of the W2 look alike, so what stands on the left lies the other way round on the right.
    "w2": [mark for side, k in ((RIGHT, 1), (LEFT, -1)) for mark in (word("MAIN STREET TROLLEY", k * -4.43, 1.318, 0.215, side, long=3.46), word("MEMPHIS, TENNESSEE", k * -4.43, 1.685, 0.085, side, long=1.50), number(k * -1.59, 1.278, 0.265, 3, side, "roman"))] + [number(0.0, 1.155, 0.13, 3, FRONT | REAR, "roman"), word("MATA", -0.54, 1.135, 0.095, FRONT | REAR, long=0.36), word("MATA", 0.54, 1.135, 0.095, FRONT | REAR, long=0.36)],
    "gomaco": [number(-4.85, 1.42, 0.17, 3, face="roman", wide=1.35), number(4.85, 1.42, 0.17, 3, face="roman", wide=1.35), number(-0.27, 1.42, 0.18, 3, FRONT, "roman", wide=1.5), number(0.27, 1.42, 0.18, 3, REAR, "roman", wide=1.5)],
    "birney": [word("MAIN STREET TROLLEY", 0.0, 1.30, 0.17), word("MEMPHIS, TENNESSEE", 0.0, 2.635, 0.105), number(-2.3, 2.635, 0.13, 4, face="roman"), number(2.3, 2.635, 0.13, 4, face="roman"), word("MATA", -0.38, 0.84, 0.085, FRONT), word("MATA", 0.38, 0.84, 0.085, REAR)],
}
for low in (53, 40):
    SCHEMES[f"well_{low}"] = SCHEMES["well"] + SCHEMES[f"box{low}"]
for low, high in ((53, 53), (40, 40), (40, 53)):
    SCHEMES[f"well_{low}_{high}"] = SCHEMES["well"] + SCHEMES[f"box{low}"] + SCHEMES[f"top{high}"]


def tables(cells):
    """The lists as numbers for the shader: for each scheme up to ten entries of three texels, and the names' own places."""
    names = []
    for text in NAMES:
        c = cells[text]
        names.append([*c["at"], c["size"][0], c["size"][1], c["middle"][1] - 0.5, 0.0])
    lists = []
    for key, marks in SCHEMES.items():
        row = []
        for m in marks:
            rgb = -1 if m["color"] is None else m["color"][0] * 65536 + m["color"][1] * 256 + m["color"][2]
            cap = m["cap"]
            if m["kind"] == PAINTING:
                row += [m["z"], m["y"], m["wide"] / 2, cap / 2, m["kind"], m["faces"], rgb, m["chance"], 0, 0, 0, 0]
            elif m["kind"] == NAME:
                row += [m["z"], m["y"], m["wide"] / 2, cap, m["kind"], m["faces"], rgb, m["count"], 0, 0, 0, 0]
            else:
                c = cells[m["text"]]
                n = m.get("count", 1) if m["kind"] == NUMBER else 1
                wide = m["long"] / (c["width"] * cap) if m.get("long") else m.get("wide", 1.0)
                row += [m["z"], m["y"] + (c["middle"][1] - 0.5) * cap, c["size"][0] * cap * n * wide / 2, c["size"][1] * cap / 2, m["kind"], m["faces"], rgb, n, *c["at"]]
        assert len(row) <= 10 * 12, key
        lists.append([key, [round(float(v), 5) for v in row]])
    return names, lists
