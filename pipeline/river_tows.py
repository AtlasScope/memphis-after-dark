"""What a recorded vessel is and what she pushes.

About a third of the towboats send the size of the whole tow. For those the number of barges follows from the length
and width ('sent'). For the others it is drawn from the sizes seen at the same direction and river stage ('rule'), by a
generator seeded with the name, so the same boat always has the same tow.
"""

import re
import zlib

import numpy as np

# Hull length and width in metres, and how far the antenna on the pilothouse stands behind the bow.
MODELS = {
    "line_a": {"length": 61.0, "width": 15.2, "antenna": 21.0},
    "line_b": {"length": 48.8, "width": 15.2, "antenna": 15.5},
    "line_c": {"length": 42.7, "width": 12.8, "antenna": 13.0},
    "push_d": {"length": 32.0, "width": 10.4, "antenna": 9.5},
    "tug_e": {"length": 20.0, "width": 8.0, "antenna": 6.0},
    "tender": {"length": 22.9, "width": 6.7, "antenna": 9.0},
    "island": {"length": 31.0, "width": 9.5, "antenna": 8.9},
    "queen": {"length": 31.0, "width": 9.1, "antenna": 12.0},
    "viking": {"length": 137.0, "width": 23.0, "antenna": 24.0},
    "dredge": {"length": 107.0, "width": 21.0, "antenna": 30.0},
    "cruiser": {"length": 9.5, "width": 3.1, "antenna": 4.5},
    "jon": {"length": 5.2, "width": 1.7, "antenna": 4.0},
    "pontoon": {"length": 15.0, "width": 4.0, "antenna": 7.5},
}
HOPPER = (59.6, 10.67)
TANK = (90.8, 16.46)
DECK = (59.4, 10.67)

# Boats whose size was looked up, because the broadcast one is the whole tow.
# Sources: Dick's Towboat Gallery (Sally Archer, official no. 555147), The Waterways Journal, 2021 (Bowling Green, H. E. Bowles).
KNOWN = {"SALLY ARCHER": 61.0, "BOWLING GREEN": 51.8, "H. E. BOWLES": 48.8}
# Family names that companies give to whole fleets of tank barge boats.
TANKERS = re.compile(r"GOLDING|BLESSEY|BOWLING GREEN|VOSS|STAN HUMPHREYS")
ROCK = re.compile(r"LUHR|LEAVELL|WORK|MCGEORGE|GRUGETT")

# Barges abreast and long, by direction and stage, as sent by towboats at Memphis (314 passages, 2018 to 2026).
SIZES = {
    ("up", "low"): [(3, 5), (5, 5), (4, 6), (5, 7), (2, 4), (3, 5)],
    ("down", "low"): [(5, 7), (2, 3), (4, 7), (5, 5), (3, 3), (2, 4)],
    ("up", "normal"): [(5, 5), (5, 5), (3, 3), (3, 5), (4, 6), (4, 7), (5, 7), (3, 5)],
    ("down", "normal"): [(3, 5), (3, 5), (5, 7), (5, 7), (4, 6), (2, 3), (4, 5), (4, 7)],
    ("up", "high"): [(5, 7), (4, 6), (4, 5), (3, 5)],
    ("down", "high"): [(5, 7), (4, 6), (2, 4), (3, 5), (5, 5)],
}


# Length over all of the excursion boats of Memphis, measured in NAIP photographs, metres.
RIVERBOATS = {"ISLAND QUEEN": 31.0, "BELLE OF MEMPHIS": 25.8, "MEMPHIS QUEEN III": 32.5}
# AIS names end after twenty letters. The first is known from the accident report NTSB MIR-26-14, of the other only what is certain is kept.
CUT = {"LCPL PHILLIP C GEORG": "LCPL PHILLIP C GEORGE", "CAPT GEORGE B. CUMMI": "CAPT GEORGE B."}


def name_case(name):
    """AIS names come in capitals."""
    name = re.sub(r"^(M/?V|CG)\s+", "", name.strip(), flags=re.I)
    name = CUT.get(name, name)
    small = lambda w: w if re.fullmatch(r"(II|III|IV|SCF|[A-Z]{1,3}\d+|[A-Z]\.?|LCPL|USCG|ACBL|JB)", w) else w.title()  # noqa: E731
    out = " ".join(small(w) for w in name.split())
    out = re.sub(r"(?<= )(Of|The|And)\b", lambda m: m[0].lower(), out)
    return re.sub(r"\bMc([a-z])", lambda m: "Mc" + m[1].upper(), out)


def fit_tow(length, width, name, kind):
    """Rows and strings from the broadcast size of the whole tow."""
    single = 15 <= width <= 20
    if single or (TANKERS.search(name) or kind in (52, 57, 80)) and 30 <= width <= 36:
        rows = max(1, round((length - 36) / TANK[0]))
        if abs(length - 36 - rows * TANK[0]) < 30:
            return {"rows": rows, "abreast": 1 if single else 2, "barge": "tank", "basis": "sent"}
    abreast = max(1, round(width / HOPPER[1])) if width >= 9 else 0
    for boat in (30, 43, 49, 61):
        rows = max(1, round((length - boat) / HOPPER[0]))
        if rows * max(abreast, 3) <= {30: 6, 43: 16, 49: 25, 61: 99}[boat]:
            break
    return {"rows": rows, "abreast": abreast or 4 + (zlib.crc32(name.encode()) & 1), "barge": "deck" if ROCK.search(name) else "hopper", "basis": "sent"}


def drawn_tow(name, boat, way, stage, rng):
    """A size seen at this stage and direction, no larger than such a boat pushes."""
    if TANKERS.search(name):
        return {"rows": 1 + int(rng.random() < 0.6), "abreast": 1 if boat < 28 else 2, "barge": "tank", "basis": "rule"}
    if ROCK.search(name):
        return {"rows": int(rng.integers(2, 5)), "abreast": 3, "barge": "deck", "basis": "rule"}
    most = 40 if boat > 50 else 35 if boat >= 46 else 24 if boat >= 40 else 12 if boat >= 32 else 6 if boat > 25 else 2
    level = "low" if stage < -3 else "high" if stage > 25 else "normal"
    fit = [s for s in SIZES["up" if way > 0 else "down", level] if s[0] * s[1] <= most] or [(2, max(1, most // 2))]
    if boat >= 46:
        fit = [s for s in fit if s[0] * s[1] >= 15] or fit
    abreast, rows = fit[int(rng.integers(len(fit)))]
    return {"rows": rows, "abreast": abreast, "barge": "hopper", "basis": "rule"}


def compose(v, way, pace, stage, roam, closed):
    """The vessel as the page knows her: name, kind, model, scale, tow, and how far her outline reaches from the antenna."""
    name, kind, length, width = v["name"].upper(), v["kind"], v["length"], v["width"]
    rng = np.random.default_rng(zlib.crc32(name.encode()) or 7)
    craft = {}
    small = length < 25 and kind in (35, 51, 55, 58)
    # Nothing that pushes barges makes forty kilometres an hour, whatever kind of boat she sends.
    fast = length < 30 and np.sum(v["sog"] > 11) > 5
    if fast and 31 <= kind < 60 and kind not in (36, 37) and not small:
        craft.update(name=name_case(name), model="cruiser", kind="harbour")
        length = 14.0
    elif kind in (36, 37) or small or fast:
        craft["model"], craft["kind"] = "cruiser", "patrol" if small else "pleasure"
        length = 9.5
    elif "KANKAKEE" in name:
        craft.update(name=name_case(name), model="tender", kind="tender")
        length = 22.9
    elif name == "HURLEY":  # the Corps' dustpan dredge; on some days she sends no size
        craft.update(name=name_case(name), model="dredge", kind="dredge")
        length = 107.0
    elif name == "HURLEY PIPELINE":  # the float at the far end of her discharge line has a transponder of its own
        craft.update(name=name_case(name), model="pontoon", kind="dredge")
        length = 15.0
    elif "CREWBOAT" in name:
        craft.update(name=name_case(name), model="cruiser", kind="harbour")
    elif name == "MISSISSIPPI":  # the Corps of Engineers' own towboat, sent as a passenger ship
        craft.update(name=name_case(name), model="line_a", kind="towboat")
        length = 73.5
    elif 60 <= kind < 70:
        big = length >= 80
        craft.update(name=name_case(name), model="viking" if big else "island" if name == "ISLAND QUEEN" else "queen", kind="cruise" if big else "excursion")
        if name in RIVERBOATS:  # the size that is sent leaves out the wheel
            length = RIVERBOATS[name]
    elif kind == 33 and length > 60:
        craft.update(name=name_case(name), model="dredge", kind="dredge")
    else:
        craft["name"] = name_case(name)
        tow = None
        sent = length > 75
        boat = KNOWN.get(name) or (0 if sent else length) or 24.0
        if sent:
            tow = fit_tow(length, width, name, kind)
            count = tow["rows"] * tow["abreast"]
            boat = KNOWN.get(name) or ({"tank": 26, "deck": 30, "hopper": 34}[tow["barge"]] if count < 5 else 43 if count < 16 else 48.8 if count < 30 else 52)
        elif boat >= 24 and roam > 8000 and pace * 3.6 < 14.5 or closed and boat > 28:
            tow = drawn_tow(name, boat, way, stage, rng)
        elif boat < 32 and rng.random() < 0.4:
            tow = {"rows": 1, "abreast": 1 + int(rng.random() < 0.3), "barge": "hopper" if rng.random() < 0.8 else "deck", "basis": "rule"}
        craft["model"] = "line_a" if boat > 56 else "line_b" if boat > 46 else "line_c" if boat > 37 else "push_d" if boat > 25 else "tug_e"
        craft["kind"] = "towboat" if boat > 25 else "harbour"
        length = boat
        if tow and not v.get("light"):
            craft["tow"] = tow
    model = MODELS[craft["model"]]
    most = {"cruiser": 1.8, "line_a": 1.21}.get(craft["model"], 1.12)
    least = 0.8 if craft["model"] == "queen" else 0.85
    scale = min(most, max(least, length / model["length"])) if length else 1.0
    craft["scale"] = round(scale, 3)
    craft["draft"] = v["draft"] if 0.5 < v["draft"] < 6 else 0
    craft["reach"] = outline_of(craft)
    return craft


def outline_of(craft):
    """How far boat and barges reach ahead of the antenna, astern of it and to either side, metres."""
    model, scale, tow = MODELS[craft["model"]], craft["scale"], craft.get("tow")
    ahead, astern, half = model["antenna"] * scale, (model["length"] - model["antenna"]) * scale, model["width"] * scale / 2
    if not tow:
        return ahead, astern, half
    size = {"hopper": HOPPER, "tank": TANK, "deck": DECK}[tow["barge"]]
    return ahead + tow["rows"] * (size[0] + 0.5), astern, max(half, tow["abreast"] * (size[1] + 0.15) / 2)


def smaller(craft):
    """The next smaller tow, for barges that nobody sent; at the end the boat runs alone."""
    tow = craft["tow"]
    tow["basis"] = "rule"
    if tow["rows"] > 1 and tow["rows"] >= tow["abreast"]:
        tow["rows"] -= 1
    elif tow["abreast"] > 1:
        tow["abreast"] -= 1
    else:
        del craft["tow"]


def pare(craft, ahead, side):
    """Cuts a tow whose size nobody sent down to what the records of other boats leave room for: they cannot have sailed through
    its barges. `ahead` and `side`: where they were, every five seconds, metres from the antenna. Returns the barges taken off;
    where no tow of a usual shape fits, she runs without."""
    tow = craft["tow"]
    size = {"hopper": HOPPER, "tank": TANK, "deck": DECK}[tow["barge"]]
    model = MODELS[craft["model"]]
    start = model["antenna"] * craft["scale"]
    least = 2 if model["length"] > 40 and tow["barge"] != "tank" else 1
    count = tow["rows"] * tow["abreast"]
    best = (0.3 * count + 3, 0, 0)
    for rows in range(tow["rows"], 0, -1):
        for abreast in range(tow["abreast"], least - 1, -1):
            if rows > 2 * abreast + 1:
                continue
            # Four metres are within the scatter of two positions. Each moment deeper than that weighs against a third of a barge.
            deep = np.minimum(np.minimum(start + rows * (size[0] + 0.5) - ahead, abreast * (size[1] + 0.15) / 2 - side), ahead - start)
            cost = np.maximum(deep - 4, 0).sum() / 10 + 0.3 * (count - rows * abreast)
            if cost < best[0]:
                best = cost, rows, abreast
    if best[1]:
        tow["rows"], tow["abreast"] = best[1:]
    else:
        del craft["tow"]
    return count - best[1] * best[2]
