"""The northern campus of Colossus 2: Macrohard, Macroharder, Minihard, batteries, dry coolers and the new substation."""
import numpy as np
import shapely

from . import letters, plan
from . import yardstuff as yard
from .halls import barrel_tent, dock, door, flat_hall, gabled, on_wall, ridged, roof_unit, shade, wallpack
from .heights import ground_at
from .kit import C, DARK, GALV, LOUVRE, MEMBRANE, PANEL, RIBBED, TILTUP, deck, pipe, stairs
from .site import Site
from .steel import (aframe, breaker, bus_duct, bus_run, cooler_frame, insulator, mast, pipe_rack, switch)
from arch import Frame, ccw, grow, up
from mesh_format import CONCRETE, PAINT, WINDOW

O = plan.objects()
E = Frame(0.0, 0.0, 0.0)  # u east, v north
N = Frame(0.0, 0.0, 90.0)  # u north, v west
EAST, NORTH, WEST, SOUTH = np.array([1.0, 0]), np.array([0, 1.0]), np.array([-1.0, 0]), np.array([0, -1.0])
# The paint of the roof letters, as the photographs show it: worn black that the sky brightens
LETTER_GREY = (56, 57, 60)
g = lambda p: plan.y(float(ground_at(p[0], p[1])))


def corner(m, near, p, ta, tb, L, base, eave, top, color, band=1.4, post=1.6, windows=None, wall=None):
    """Raised office corner of a warehouse: parapet on both faces, a coloured frame of one post and a top band each.

    p: the corner; ta and tb: unit vectors along the two walls away from it."""
    wall = wall or C["wall_tiltup_white"]
    for t, o in ((ta, -tb), (tb, -ta)):
        # Left to right from outside is the direction with the outside on the right-hand side turned back
        lr = t if np.dot(np.array([t[1], -t[0]]), o) > 0 else -t
        mid = p + t * L / 2
        yaw = float(np.arctan2(-lr[1], lr[0]))
        m.box(up(mid - o * 0.12, (eave + top) / 2 - 0.4), (L + 0.24, top - eave + 0.8, 0.34), yaw=yaw, color=wall, mat=TILTUP)
        on_wall(m, mid, lr, L + 0.1, top - band, top + 0.02, out=0.09, color=color, mat=PAINT)
        on_wall(m, p + t * (L - post / 2), lr, post, base - 0.4, top - band, out=0.09, color=color, mat=PAINT)
        if windows:
            for off, w, h, y0 in windows:
                q = p + t * off
                on_wall(m, q, lr, w, y0, y0 + h, out=0.05, color=(34, 42, 50), mat=WINDOW)
                for k in np.linspace(-w / 2, w / 2, 4):
                    on_wall(near, q + lr * k, lr, 0.09, y0, y0 + h, out=0.09, color=(214, 216, 216), mat=PAINT)
                for k in (0, h * 0.32, h):
                    on_wall(near, q, lr, w, y0 + k - 0.045, y0 + k + 0.045, out=0.09, color=(214, 216, 216), mat=PAINT)


def fan_hood(b, e, n, y, color=(178, 180, 176), dark=False):
    """Upright roof fan on its curb."""
    col = (40, 41, 43) if dark else color
    b.box(up((e, n), y + 0.35), (1.7, 0.7, 1.7), color=col, mat=PAINT, skip=("-y",))
    b.lathe([(0.72, 0.7), (0.72, 1.45), (0.98, 1.6), (0.9, 1.95), (0.01, 2.0)], center=up((e, n), y), sides=10, color=shade(col, 1.06), mat=PAINT)


def macrohard(s):
    m, near = s.main("c2_macrohard"), s.fine("macrohard", "c2_macrohard")
    o = O["c2_macrohard"]
    base = plan.y(o["base_elev_m"])
    z = plan.y
    e0, n0, e1, n1 = 2203.0, -16566.5, 2387.0, -16056.5
    roof = ridged(m, E, e0, n0, e1, n1, base, o["roofline"]["points"], wall=C["wall_tiltup_white"], wall_mat=TILTUP, roof=C["roof_white"], trim=(226, 226, 222))
    win = [(k, 3.3, h, y0) for k in (2.0, 6.1, 10.2) for y0, h in ((z(97.8), 2.9), (z(93.5), 3.0))]
    for p, a, c, w in (((e0, n1), EAST, SOUTH, None), ((e1, n1), WEST, SOUTH, None), ((e0, n0), EAST, NORTH, win), ((e1, n0), WEST, NORTH, win)):
        corner(m, near, np.array(p), a, c, 14.0, base, base + 13.4, base + 15.7, C["accent_navy"], windows=w)
    f = o["facade"]
    racks, gear = s.main("c2_works"), s.fine("macrohard", "c2_works")
    for side, e, t in ((0, e0, SOUTH), (1, e1, NORTH)):
        out = -1 if side == 0 else 1
        for k, n in enumerate(f["grey_panels"]["n"]):
            on_wall(m, (e, n), t, 4.1, base - 0.5, z(105.0), out=0.04, color=C["panel_grey"], mat=PANEL)
            on_wall(m, (e, n), t, 1.6, z(100.15), z(101.05), out=0.07, color=(30, 36, 42), mat=WINDOW)
            on_wall(near, (e, n + 12.4), t, 1.9, z(99.9), z(101.2), out=0.05, color=(182, 172, 146), mat=LOUVRE)
            if k % 2 == 0:
                door(near, (e, n + 5.2), t, base)
        for n in f["charcoal_boxes"]["n"] if side == 0 else f["charcoal_boxes"]["n"][::2]:
            w, d = 5.8, 1.5
            racks.box(up((e + out * d / 2, n), z((98.6 + 104.2) / 2)), (d, 5.6, w), color=C["louvre_charcoal"], mat=LOUVRE)
            racks.box(up((e + out * d / 2, n), z(104.32)), (d + 0.2, 0.2, w + 0.2), color=shade(C["louvre_charcoal"], 1.2), mat=PAINT)
            if side == 0:
                for i in (-1, 1):
                    gear.beam(up((e + out * 1.4, n + i * 2.5), z(98.6)), up((e + out * 0.1, n + i * 2.5), z(96.9)), 0.14, 0.14, color=DARK, mat=PAINT)
        # Groups of black pipes bend from the wall down to the rack
        for j, n in enumerate(f["grey_panels"]["n"] if side == 0 else f["grey_panels"]["n"][1::3]):
            for i in range(5 if j % 3 else 4):
                a = np.array([e, n - 6.2 - i * 1.15])
                tip = (4.6 + 0.35 * i) if side == 0 else 3.4
                pipe(racks if i % 2 == 0 else gear, [up(a, z(100.9)), up(a + [out * tip, 0], z(100.9)), up(a + [out * tip, 0], z(98.1))], 0.32, sides=7, steps=3)
    # Lettering, and the fans beside it
    mark = s.main("c2_letters_1")
    at = lambda x, y: (2277.9 + y, -16069.5 - (x - 9.5) * 1.0058)
    for ch, a, c in letters.MACROHARD:
        letters.on_roof(mark, letters.letter(ch, a, c, 0, 33.4), at, roof, 2290.0, 0, color=LETTER_GREY, mat=MEMBRANE)
    for grp in O["c2_roof_units_macrohard"]["groups"]:
        for e, n in grp["at"]:
            if grp["size_m"][0] < 2:
                fan_hood(near, e, n, roof(e))
            else:
                roof_unit(near, near, (e, n), (grp["size_m"][0], grp["size_m"][1], grp["size_m"][2]), 0.0, roof(e), color=(158, 162, 160))
    # South front: boarded dock openings and small lamps
    for k, e in enumerate(np.arange(2222, 2372, 7.6)):
        if k % 5 == 0:
            on_wall(m, (e, n0), EAST, 4.1, base - 0.5, z(105.0), out=0.04, color=C["panel_grey"], mat=PANEL)
        elif k < 9:
            on_wall(near, (e, n0), EAST, 3.0, base, base + 3.4, out=0.05, color=(186, 146, 98), mat=PAINT)
        else:
            on_wall(near, (e, n0), EAST, 2.8, base + 0.4, base + 3.6, out=0.05, color=(212, 214, 212), mat=RIBBED)
        if k % 2:
            wallpack(near, (e + 3.8, n0), EAST, base + 9.0)
    for e in np.arange(2222, 2372, 15.2):
        on_wall(near, (e, n1), WEST, 2.8, base + 0.4, base + 3.6, out=0.05, color=(212, 214, 212), mat=RIBBED)
        wallpack(near, (e + 5, n1), WEST, base + 9.0)
    # Rack along the west wall, 5 m wide, with four black mains
    pipe_rack(racks, gear, O["c2_pipe_rack_wall"]["path"], z(92.6), h=5.0, width=5.0, pipes=((-1.9, 0.5), (-0.6, 0.5), (0.7, 0.5), (1.9, 0.35)), step=8.5, base=g)


def macroharder(s):
    m, near = s.main("c2_macroharder"), s.fine("macroharder", "c2_macroharder")
    o = O["c2_macroharder"]
    base, z, f = plan.y(o["base_elev_m"]), plan.y, o["facade"]
    e0, n0, e1, n1 = 2146.5, -16897.5, 2569.0, -16720.0
    white, amber = (232, 231, 226), C["accent_amber"]
    roof = ridged(m, N, n0, -e1, n1, -e0, base, o["roofline"]["points"], wall=white, wall_mat=TILTUP, roof=C["roof_white"], trim=(226, 226, 222))
    # Parapets: the whole west and east walls and the four corners
    for e, sgn in ((e0, 1), (e1, -1)):
        m.box(up((e + sgn * 0.13, (n0 + n1) / 2), base + 13.0), (0.34, 3.4, n1 - n0), color=white, mat=TILTUP)
    cw, w = f["corner_windows"], []
    for zz in cw["z_navd88"]:
        w += [(k, 2.9, zz[1] - zz[0], z(zz[0])) for k in (3.6, 7.8, 11.9)]
    for p, a, c in (((e0, n0), EAST, NORTH), ((e1, n0), WEST, NORTH), ((e0, n1), EAST, SOUTH), ((e1, n1), WEST, SOUTH)):
        corner(m, near, np.array(p, float), a, c, 15.5, base, base + 12.1, base + 14.5, amber, band=1.7, post=1.9, windows=w if p[1] == n0 else None, wall=white)
    taupe = f["taupe_strips"]
    for n in taupe["west_wall_n"]:
        for e, t in ((e0, SOUTH), (e1, NORTH)):
            on_wall(m, (e, n), t, 3.7, base - 0.5, base + 14.4, out=0.05, color=C["wall_taupe"], mat=TILTUP)
            on_wall(m, (e, n), t, 1.8, z(99.4), z(100.6), out=0.08, color=(30, 36, 42), mat=WINDOW)
    for e in taupe["south_wall_e"]:
        for n, t in ((n0, EAST), (n1, WEST)):
            on_wall(m, (e, n), t, 3.7, base - 0.5, base + 12.0, out=0.05, color=C["wall_taupe"], mat=TILTUP)
            on_wall(m, (e, n), t, 1.8, z(99.4), z(100.6), out=0.08, color=(30, 36, 42), mat=WINDOW)
    # Docks in the south wall as photographed; the north wall is assumed to be its mirror image
    for e in f["dock_doors_black"]["south_wall_e"]:
        dock(near, near, (e, n0), EAST, z(91.5), door=(2.6, 3.0), shelter=(3.3, 3.7), color=(222, 224, 222))
    for e in f["dock_doors_white"]["south_wall_e"]:
        on_wall(near, (e, n0), EAST, 2.8, z(91.4), z(94.4), out=0.05, color=(214, 216, 214), mat=RIBBED)
    on_wall(near, (f["dock_doors_white"]["drive_in_door"]["e"], n0), EAST, 3.6, z(91.4), z(96.2), out=0.05, color=(214, 216, 214), mat=RIBBED)
    for e in np.arange(2184, 2540, 8.2):
        on_wall(near, (e, n1), WEST, 2.8, z(91.4), z(94.4), out=0.05, color=(214, 216, 214), mat=RIBBED)
    for k, e in enumerate(f["louvres"]["south_wall_e"]):
        on_wall(near, (e, n0), EAST, 2.4, z(98.95), z(101.05), out=0.05, color=C["panel_grey"], mat=LOUVRE)
        if k % 2 == 0:
            wallpack(near, (e + 4.2, n0), EAST, base + 8.2)
    # House number, entrance with its canopy
    near.text("2400", up((2150.4, n0 - 0.11), z(104.7)), right=(1, 0, 0), cap=0.75, font="inter", weight=700, depth=0.02, color=(44, 46, 48), mat=PAINT)
    q = np.array([e0, -16894.4])
    on_wall(m, q, SOUTH, 2.6, base, base + 2.7, out=0.06, color=(34, 42, 50), mat=WINDOW)
    m.box(up(q + [-1.0, 0], base + 3.1), (2.2, 0.25, 4.2), color=(60, 62, 64), mat=PAINT)
    # What stands on the roof
    for grp in O["c2_roof_units_macroharder"]["groups"]:
        for e, n in grp["at"]:
            sx, sz, h = grp["size_m"]
            if sx < 2:
                fan_hood(near, e, n, roof(n), dark=True)
            else:
                roof_unit(near if sx < 4 else m, near, (e, n), (sx, sz, h), 0.0, roof(n), color=(168, 158, 136))
    at = lambda x, y: (2146.0 + x, -16821.0 + y)
    kw = dict(color=LETTER_GREY, mat=MEMBRANE)
    for ch, a, c in letters.MACROHARDER:
        when = "c2_letters_2e" if ch == "E" else "c2_letters_2"
        letters.on_roof(s.main(when), letters.letter(ch, a, c, 0, 24.0), at, roof, -16808.7, 1, **kw)
        if ch == "E":
            # In the preview of 6 April 2026 the word still ended in two Rs.
            letters.on_roof(s.main("c2_letters_2r"), letters.letter("R", a, c, 0, 24.0), at, roof, -16808.7, 1, **kw)
    a = O["c2_macroharder_annex"]
    flat_hall(s.main("c2_annex"), a["polygon"], plan.y(a["base_elev_m"]), a["height_m"], wall=C["wall_tiltup_white"], wall_mat=PANEL, roof=C["roof_white"], roof_mat=MEMBRANE)
    r = O["c2_pipe_rack_s"]
    b, fine = s.main("c2_works"), s.fine("macroharder", "c2_works")
    pipe_rack(b, fine, r["path"], z(91.4), h=5.0, width=4.0, pipes=((-1.4, 0.45), (-0.3, 0.45), (0.8, 0.45), (1.6, 0.3)), step=8.2, base=g)
    pipe_rack(b, fine, [(2138.5, -16740.0), (2138.5, -16905.0), (2180.0, -16906.0)], z(91.4), h=0.9, width=2.4, pipes=((-0.6, 0.45), (0.5, 0.45)), step=9.0, base=g)
    # Upright black pumps and white cabinets between the wall and the chillers
    for k, e in enumerate(np.arange(2186, 2560, 9.0)):
        if k % 3 == 2:
            fine.box(up((e, -16903.6), base + 1.2), (2.4, 2.4, 1.8), color=(224, 226, 222), mat=PAINT, skip=("-y",))
        else:
            fine.box(up((e, -16903.4), base + 1.0), (1.7, 2.0, 1.7), color=(32, 34, 36), mat=PAINT, skip=("-y",))


def minihard(s):
    o = O["c2_minihard"]
    base = plan.y(o["base_elev_m"])
    (e0, n0), (e1, n1) = np.min(o["polygon"], 0), np.max(o["polygon"], 0)
    half = -16290.0
    top = base + o["height_m"]
    for when, a, c in (("c2_minihard_n", half, n1), ("c2_minihard_s", n0, half)):
        m, near = s.main(when), s.fine("minihard", when)
        flat_hall(m, [(e0, a), (e1, a), (e1, c), (e0, c)], base, o["height_m"], wall=C["wall_dark"], wall_mat=RIBBED, roof=(226, 222, 210), trim=(196, 198, 196))
        for n in np.arange(a + 14, c - 8, 26):
            for e, t in ((e0, SOUTH), (e1, NORTH)):
                on_wall(near, (e, n), t, 4.6, base, base + 4.8, out=0.05, color=(150, 154, 154), mat=RIBBED)
                on_wall(near, (e, n + 11), t, 5.0, base + 6.5, base + 10.2, out=0.4, color=(64, 68, 70), mat=LOUVRE)
                door(near, (e, n + 5), t, base)
    # While it was going up: columns, beams and part of the deck
    m = s.main("c2_minihard_frame")
    rust = (112, 74, 62)
    es, ns = np.linspace(e0 + 0.3, e1 - 0.3, 6), np.linspace(n0 + 0.3, n1 - 0.3, 40)
    for e in es:
        for n in ns[::1]:
            m.beam(up((e, n), base), up((e, n), top - 0.5), 0.34, 0.34, up=(1, 0, 0.01), color=rust, mat=PAINT, caps=False)
        m.beam(up((e, n0), top - 0.3), up((e, n1), top - 0.3), 0.3, 0.6, color=rust, mat=PAINT)
    for n in ns:
        m.beam(up((e0, n), top - 0.3), up((e1, n), top - 0.3), 0.3, 0.6, color=rust, mat=PAINT)
    deck(m, [(e0, -16420.0), (e1, -16420.0), (e1, -16120.0), (e0, -16120.0)], top, color=(150, 156, 160), mat=RIBBED)
    # Racks across the finished roof, running down its west side
    b, near = s.main("c2_roof_racks"), s.fine("minihard", "c2_roof_racks")
    for path in O["c2_roof_racks"]["paths"]:
        n = path[0][1]
        y = top
        for k in np.linspace(-1.35, 1.35, 5):
            pipe(b, [up((1801, n + k), base + 3.0), up((e0 - 1.6, n + k), base + 3.0), up((e0 - 1.6, n + k), y + 0.75), up((e1 + 4, n + k), y + 0.75), up((e1 + 4, n + k), base + 3.0)], 0.27, sides=7)
        for e in np.arange(e0 + 2, e1, 6.2):
            near.box(up((e, n), y + 0.25), (0.3, 0.5, 3.4), color=C["steel_painted_bluegrey"], mat=PAINT)
        for e in np.arange(1803, e0 - 2, 6.0):
            for d in (-1.7, 1.7):
                b.beam(up((e, n + d), base - 0.4), up((e, n + d), base + 2.8), 0.22, 0.22, up=(1, 0, 0.01), color=C["steel_painted_bluegrey"], mat=PAINT)
            b.beam(up((e, n - 1.9), base + 2.7), up((e, n + 1.9), base + 2.7), 0.2, 0.24, color=C["steel_painted_bluegrey"], mat=PAINT)


def sheds(s):
    z = plan.y
    for k, when in ((1, "c2_long_1"), (2, "c2_long_2"), (3, "c2_long_3")):
        o = O[f"c2_longbuilding_{k}"]
        m, near = s.main(when), s.fine("macrohard", when)
        (e0, n0), (e1, n1) = np.min(o["polygon"], 0), np.max(o["polygon"], 0)
        base = z(o["base_elev_m"])
        ridged(m, E, e0, n0, e1, n1, base, o["roofline"]["points"], wall=C["wall_taupe"], wall_mat=PANEL, roof=(222, 226, 228), roof_mat=RIBBED, trim=(214, 216, 214))
        for n in np.arange(n0 + 9, n1 - 4, 21):
            door(near, (e0, n), SOUTH, base)
            on_wall(near, (e0, n + 10), SOUTH, 4.4, base, base + 4.6, color=(176, 172, 164), mat=RIBBED)
            wallpack(near, (e0, n + 5), SOUTH, base + 7.0)
        door(near, (e0 + 9, n0), EAST, base)
        on_wall(near, (e0 + 22, n0), EAST, 5.0, base, base + 5.2, color=(40, 42, 44), mat=RIBBED)
    m, near = s.main("c2_ebuildings"), s.fine("strip", "c2_ebuildings")
    for k in (1, 2, 3):
        o = O[f"c2_ebuilding_{k}"]
        base = z(o["base_elev_m"])
        gabled(m, o["polygon"], base, o["eave_m"], o["height_m"], wall=(226, 228, 228), roof=(224, 227, 229), along=0)
        (e0, n0), (e1, n1) = np.min(o["polygon"], 0), np.max(o["polygon"], 0)
        for e in np.arange(e0 + 6, e1 - 3, 9):
            on_wall(near, (e, n0), EAST, 2.4, base + 0.2, base + 3.1, color=(170, 174, 174), mat=LOUVRE)
            on_wall(near, (e, n1), WEST, 2.4, base + 0.2, base + 3.1, color=(170, 174, 174), mat=LOUVRE)
        door(near, (e1, n0 + 6), NORTH, base)
        door(near, (e0, n1 - 6), SOUTH, base)
        # Switchgear on a slab at the side of the batteries
        side = -1 if k != 2 else 1
        for i in range(3):
            q = np.array([(e0 - 9.0) if side < 0 else (e1 + 12.0), n0 + 6 + i * 10.0])
            near.box(up(q, base + 1.5), (3.0, 3.0, 7.5), color=(206, 210, 208), mat=PANEL, skip=("-y",))
    m, near = s.main("c2_works"), s.fine("strip", "c2_works")
    o = O["c2_site_office"]
    gabled(m, o["polygon"], g((2002, -16294)), 3.0, 3.8, wall=(214, 206, 180), roof=(206, 196, 168), along=0)
    o = O["c2_shed_west"]
    gabled(m, o["polygon"], g((1811, -16240)), 3.8, 5.0, wall=(222, 224, 222))
    for e, n, _ in O["c2_equipment_boxes"]["instances"]:
        y = g((e, n))
        m.box(up((e, n), y + 1.95), (12, 3.3, 3.3), color=(226, 228, 226), mat=PANEL, skip=("-y",))
        m.box(up((e + 5.0, n), y + 3.64), (1.9, 0.1, 2.9), color=(40, 42, 44), mat=COIL_DARK)
        near.box(up((e, n), y + 0.15), (12.2, 0.3, 3.5), color=(160, 158, 150), skip=("-y",))


COIL_DARK = LOUVRE


def tents(s):
    for k in (1, 2, 3, 4):
        o = O[f"c2_tent_{k}"]
        when = "c2_tents_n" if k < 3 else "c2_tents_s"
        y = g(np.mean(o["polygon"], 0))
        barrel_tent(s.main(when), o["polygon"], y, o["height_m"], color=C["tent_white"], open_end=0, fine=s.fine("yard", when), long=0 if k != 2 else 1)


def coolers(s):
    """Steel under the dry coolers; the fan cells on top are drawn as instances."""
    small = dict(bay=(10.0, 8.6), leg=0.36)
    grey = C["steel_painted_bluegrey"]
    jobs = (("c2_fans_minihard_n", "c2_cool_mini_n", "minihard", 0, grey, 88.0, 1.0), ("c2_fans_minihard_s", "c2_cool_mini_s", "minihard", 0, grey, 88.0, 1.0),
            ("c2_fans_macrohard_small", "c2_cool_small", "yard", 0, grey, 91.5, 1.0), ("c2_fans_macroharder_ne", "c2_cool_ne", "macroharder", 0, C["steel_painted_taupe"], 91.9, 1.0))
    for name, when, zone, turn, col, elev, k in jobs:
        m, near = s.main(when), s.fine(zone, when)
        p = plan.instances(name)[:, :2]
        lo, hi = p.min(0) - 2.5, p.max(0) + 2.5
        y = plan.y(elev)
        ring = [(lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1])]
        f, ext = cooler_frame(m, near, ring, y, y + 12.7, y + 14.9, turn, color=col, headers=3, ground=g, **small)
        # The two banks stand a little apart: a railed pipe gallery runs between them
        long_e = hi[0] - lo[0] > hi[1] - lo[1]
        mid = (lo + hi) / 2
        a, c = ((lo[0], mid[1]), (hi[0], mid[1])) if long_e else ((mid[0], lo[1]), (mid[0], hi[1]))
        for d in (-1.0, 0.0, 1.0):
            o = np.array([0, d]) if long_e else np.array([d, 0])
            m.tube([up(a + o, y + 14.3), up(c + o, y + 14.3)], 0.36, sides=7, color=C["pipe_black"] if d else grey, mat=PAINT)
        # Along the front edge: elbows, junction boxes, black mains on hangers
        L = np.linalg.norm(np.subtract(c, a))
        for e in np.arange(3, L - 2, 5.0):
            for side in (-1, 1):
                q = np.array([lo[0] + e, lo[1] - 0.9 if side < 0 else hi[1] + 0.9]) if long_e else np.array([lo[0] - 0.9 if side < 0 else hi[0] + 0.9, lo[1] + e])
                near.box(up(q, y + 15.3), (0.6, 0.8, 0.5), color=(226, 228, 228), mat=PAINT)
                near.tube([up(q, y + 14.9), up(q, y + 12.3)], 0.16, sides=5, color=C["pipe_black"], mat=PAINT)
        # Cabinets at the feet
        for e in np.arange(6, L - 3, 10.0):
            q = np.array([lo[0] + e, lo[1] + 1.4]) if long_e else np.array([lo[0] + 1.4, lo[1] + e])
            near.box(up(q, g(q) + 1.2), (2.2, 2.0, 1.4) if long_e else (1.4, 2.0, 2.2), color=(224, 227, 228), mat=PAINT, skip=("-y",))
        end = np.array([hi[0] - 4, lo[1] - 3.4]) if not long_e else np.array([lo[0] - 3.4, lo[1] + 6])
        stairs(near, end, 0 if not long_e else 90, g(end), y + 14.9, color=grey, run=4.0)
    o = O["c2_fans_macrohard_large"]
    m, near = s.main("c2_cool_large"), s.fine("yard", "c2_cool_large")
    y = plan.y(o["base_elev_m"])
    r = np.array(o["polygon"])
    lo, hi = r.min(0) + 0.2, r.max(0) - 0.2
    cooler_frame(m, near, [(lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1])], y, y + 12.5, y + 14.8, 0, bay=(9.7, 9.1), leg=0.42, color=C["steel_galv"], headers=3, ground=g, brace_every=1)
    for e, n in o["stair_towers"]["at"]:
        stairs(near, (e - 2.4, n), 90, g((e, n)), y + 14.8, color=C["stair_yellow"], run=3.4)
    # Second cooler for Macroharder: steel in stacks in October, a frame in December
    base = plan.y(91.4)
    es, ns = np.arange(2150, 2268, 12.0), (-16665.0, -16677.0, -16689.0, -16699.0)
    m, near = s.main("c2_cool_nw"), s.fine("macroharder", "c2_cool_nw")
    kw = dict(color=(104, 78, 88), mat=PAINT)
    for e in es:
        for n in ns:
            m.beam(up((e, n), base), up((e, n), base + 10.0), 0.36, 0.36, up=(1, 0, 0.01), **kw)
        m.beam(up((e, ns[0]), base + 9.8), up((e, ns[-1]), base + 9.8), 0.26, 0.5, **kw)
    for n in ns:
        m.beam(up((es[0], n), base + 9.8), up((es[-1], n), base + 9.8), 0.26, 0.5, **kw)
    for i in range(0, len(es) - 1, 3):
        for n in (ns[0], ns[-1]):
            near.beam(up((es[i], n), base + 0.4), up((es[i + 1], n), base + 9.5), 0.15, 0.15, **kw)
            near.beam(up((es[i], n), base + 9.5), up((es[i + 1], n), base + 0.4), 0.15, 0.15, **kw)
    b = s.fine("macroharder", "c2_cool_nw_steel")
    for k, e in enumerate(np.arange(2156, 2262, 9.0)):
        yard.steel(b, e, -16672 - 9 * (k % 3), 90 if k % 2 else 0, L=8, w=4.6, h=1.4, color=(92, 66, 82), seed=k)


def pipes_and_buses(s):
    z = plan.y
    m, near = s.main("c2_buses"), s.fine("yard", "c2_buses")
    for k in (1, 2, 3):
        o = O[f"c2_bus_{k}"]
        p = [tuple(q) for q in o["path"]]
        if k < 3:
            # The run steps sideways twice before it enters the electrical building
            e, n = p[0]
            p = [p[0], (e + 9.0, n), (e + 11.5, n - 2.4), (e + 19.0, n - 2.4), (e + 23.5, n + 2.4), (e + 31.0, n + 2.4), (e + 34.0, n), p[1]]
        bus_duct(m, near, p, z(92.4), h=o["height_m"], width=4.5, tubes=8, tray=True, frame=(38, 40, 42), color=C["bus_red_c2"], step=9.0, tube=0.17, base=g)
    m, near = s.main("c2_works"), s.fine("yard", "c2_works")
    o = O["c2_pipe_rack_w"]
    pipe_rack(m, near, o["path"], z(91.5), h=10.6, width=4.0, pipes=((-1.4, 0.5), (-0.2, 0.5), (1.0, 0.5)), step=10.0, tiers=2, base=g)
    # The bridge from Macrohard to Macroharder, five black mains
    o = O["c2_pipe_bridge"]
    pipe_rack(s.main("c2_bridge"), s.fine("yard", "c2_bridge"), o["path"], z(92.0), h=o["height_m"] - 1.2, width=o["width_m"] - 1.0, pipes=((-2.8, 0.5), (-1.4, 0.5), (0.0, 0.5), (1.4, 0.5), (2.8, 0.5)), step=9.5, tiers=2, base=g)
    # Rack between long building 2 and the coolers, and along bus 2
    pipe_rack(m, near, [(2120.0, -16255.5), (2196.0, -16255.5)], z(92.4), h=6.0, width=6.0, pipes=((-2.2, 0.5), (-0.9, 0.5), (0.4, 0.5), (1.7, 0.5)), step=9.0, base=g)
    pipe_rack(m, near, [(2020.0, -16255.0), (2122.0, -16255.0)], z(92.0), h=2.2, width=5.0, pipes=((-1.6, 0.5), (-0.4, 0.5), (0.8, 0.5)), step=9.0, base=g)
    pipe_rack(m, near, [(2191.0, -16202.0), (2191.0, -16275.0)], z(92.4), h=7.0, width=7.0, pipes=((-2.6, 0.45), (-1.3, 0.45), (0.0, 0.45), (1.3, 0.45), (2.6, 0.45)), step=8.0, tiers=2, base=g)
    # White insulated mains with black bands
    m, near = s.main("c2_mains"), s.fine("yard", "c2_mains")
    for k in (1, 2, 3, 4):
        path = np.asarray(O[f"c2_mains_{k}"]["path"], float)
        for d in (-1.5, 1.5):
            q = plan.offset(path, d)
            m.tube([up(a, g(a) + 1.5) for a in q], 0.5, sides=10, color=C["pipe_white"], mat=PAINT)
            pts, dirs = plan.along(q, 6.0, 1.5, 1.5)
            for a, t in zip(pts, dirs):
                near.tube([up(a - t * 0.22, g(a) + 1.5), up(a + t * 0.22, g(a) + 1.5)], 0.52, sides=10, caps=False, color=(26, 27, 29), mat=PAINT)
                near.box(up(a, g(a) + 0.5), (0.35, 1.0, 1.0) if abs(t[0]) > 0.5 else (1.0, 1.0, 0.35), color=(150, 154, 154), mat=PAINT, skip=("-y",))
    for a, c in (((2417.6, -16123.2), (2399.0, -16123.2)), ((2417.6, -16530.0), (2389.0, -16530.0))):
        for d in (-1.5, 1.5):
            m.tube([up((a[0], a[1] + d), g(a) + 1.5), up((c[0], c[1] + d), g(c) + 1.5)], 0.5, sides=10, color=C["pipe_white"], mat=PAINT)
    # Black hoses and mains that tie the chiller trailers together
    b = s.main("c2_chill_e")
    for e in (2414.2, 2399.4):
        b.tube([up((e, -16118.0), g((e, -16130)) + 0.7), up((e, -16534.0), g((e, -16520)) + 0.7)], 0.42, sides=8, color=C["pipe_black"], mat=PAINT)
    b = s.main("c2_chill_s")
    for n in (-16911.8, -16930.0):
        b.tube([up((2180.0, n), g((2200, n)) + 0.7), up((2574.0, n), g((2560, n)) + 0.7)], 0.42, sides=8, color=C["pipe_black"], mat=PAINT)


# Transformer bays of the campus substation, read off the preview of 28 October 2026: eastern row, western row, empty pits
BAYS_E, BAYS_W = (-16188.0, -16202.0, -16215.8, -16229.0, -16257.0, -16271.0, -16284.5, -16298.0), (-16227.0, -16243.7, -16260.2, -16276.7)
PITS_E, PITS_W = (-16327.0, -16340.0, -16353.5, -16367.5), (-16307.5, -16324.0, -16341.5)


def substation(s):
    m, near = s.main("c2_substation"), s.fine("substation", "c2_substation")
    y = plan.y(O["c2_substation"]["base_elev_m"])
    # Hall: the tall northern part for gas-insulated switchgear, a low control building at its south end
    ridged(m, E, 1650.6, -16333.0, 1666.1, -16252.5, y, [(1650.6, 13.6), (1658.3, 14.0), (1666.1, 13.6)], wall=(222, 224, 222), wall_mat=PANEL, roof=(176, 198, 222), roof_mat=RIBBED, trim=(214, 218, 220))
    ridged(m, E, 1650.6, -16352.5, 1666.1, -16333.0, y, [(1650.6, 6.3), (1658.3, 6.6), (1666.1, 6.3)], wall=(222, 224, 222), wall_mat=PANEL, roof=(176, 198, 222), roof_mat=RIBBED, trim=(214, 218, 220))
    for n in np.arange(-16328, -16255, 12.0):
        door(near, (1650.6, n), SOUTH, y)
        on_wall(near, (1650.6, n + 6), SOUTH, 3.0, y + 8.0, y + 10.0, color=(150, 156, 160), mat=LOUVRE)
    on_wall(near, (1658.4, -16352.5), EAST, 4.0, y, y + 4.4, color=(170, 174, 172), mat=RIBBED)
    wall_col = (196, 194, 184)
    grey = (178, 184, 186)
    # Fire walls between the transformers, 9 m high by the length of their shadows
    for n in (-16195.0, -16209.0, -16222.4, -16236.0, -16250.0, -16264.0, -16278.0, -16291.2, -16305.0, -16320.5, -16333.3, -16346.7, -16360.4, -16375.0):
        m.box(up((1696.0, n), y + 4.2), (10.2, 9.4, 0.6), color=wall_col, mat=CONCRETE, skip=("-y",))
    for n in (-16219.0, -16235.4, -16252.0, -16268.5, -16285.0):
        m.box(up((1637.2, n), y + 4.2), (14.2, 9.4, 0.6), color=wall_col, mat=CONCRETE, skip=("-y",))
    m.box(up((1644.6, -16252.0), y + 4.2), (0.6, 9.4, 66.0), color=wall_col, mat=CONCRETE, skip=("-y",))
    # Pits still waiting for a transformer
    for e, w, rows in ((1696.0, 9.6, PITS_E), (1637.2, 13.0, PITS_W)):
        for n in rows:
            d = 11.0 if e > 1660 else 13.4
            ring = [(e - w / 2, n - d / 2), (e + w / 2, n - d / 2), (e + w / 2, n + d / 2), (e - w / 2, n + d / 2)]
            m.prism(shapely.Polygon(ring, [grow(ccw(ring), -0.9)[::-1]]), y - 0.2, y + 0.9, color=(186, 182, 168), mat=CONCRETE)
            m.box(up((e, n), y + 0.35), (w * 0.4, 0.7, d * 0.45), color=(178, 174, 160), mat=CONCRETE, skip=("-y",))
    # Along the row: rigid bus on posts, tall steel poles with a lightning rod
    bus_run(m, near, (1687.5, -16182.0), (1687.5, -16312.0), y, 9.0, gap=1.9, supports=10)
    bus_run(m, near, (1687.5, -16320.0), (1687.5, -16388.0), y, 9.0, gap=1.9, supports=5)
    for k, n in enumerate(BAYS_E + BAYS_W):
        east = k < len(BAYS_E)
        e = 1703.6 if east else 1628.6
        for d in (-5.2, 4.6):
            mast(m, (e + (1.4 if d > 0 else 0), n + d), y, 34.0, r=0.3)
        o = 1 if east else -1
        aframe(m, (e, n - 4.6), (e, n + 4.6), y, 15.0, legs=2.2)
        for i in (-3.0, 0.0, 3.0):
            insulator(near, up((e + o * 4.0, n + i), y + 2.6), 3.6, 0.2)
            near.beam(up((e + o * 4.0, n + i), y), up((e + o * 4.0, n + i), y + 2.6), 0.2, 0.2, up=(1, 0, 0.01), color=grey, mat=GALV)
            near.beam(up((e + o * 4.0, n + i), y + 6.2), up((e, n + i), y + 14.0), 0.05, 0.05, color=(196, 198, 200), mat=GALV)
            near.beam(up((e, n + i), y + 14.0), up((e - o * 6.0, n + i), y + 8.0), 0.05, 0.05, color=(196, 198, 200), mat=GALV)
    # Outlets of the switchgear: gas-filled tubes from the hall to groups of three white bushings
    for n in (-16257.0, -16271.0, -16284.5, -16298.0):
        for i, d in enumerate((-2.6, 0.0, 2.6)):
            m.tube([up((1666.0, n + d), y + 6.0), up((1682.4, n + d), y + 6.0)], 0.32, sides=8, color=(186, 192, 194), mat=PAINT)
            q = up((1682.6, n + d), y + 6.0)
            r = [0.34 if k % 2 else 0.2 for k in range(12)]
            near.tube([(q[0] + 0.14 * k, q[1] + 0.36 * k, q[2] + (i - 1) * -0.1 * k) for k in range(12)], r, sides=7, caps=False, color=(232, 234, 234), mat=PAINT)
        for e in (1670.0, 1676.0, 1682.0):
            m.beam(up((e, n - 3.2), y), up((e, n - 3.2), y + 5.7), 0.24, 0.24, up=(1, 0, 0.01), color=grey, mat=GALV)
            m.beam(up((e, n + 3.2), y), up((e, n + 3.2), y + 5.7), 0.24, 0.24, up=(1, 0, 0.01), color=grey, mat=GALV)
            m.beam(up((e, n - 3.4), y + 5.6), up((e, n + 3.4), y + 5.6), 0.22, 0.22, color=grey, mat=GALV)
    # Open bays north of the hall: breakers and switches in rows
    for n in (-16187.0, -16200.5, -16214.0, -16228.0):
        breaker(near, (1671.0, n), 0, y)
        switch(near, (1681.5, n), 0, y, 6.2)
        aframe(m, (1665.0, n - 4.4), (1665.0, n + 4.4), y, 15.0, legs=2.2)
    for n in np.arange(-16326, -16376, -8.0):
        near.box(up((1676.6, n), y + 1.1), (1.6, 2.2, 1.6), color=(196, 200, 198), mat=PAINT, skip=("-y",))
        near.box(up((1683.2, n), y + 1.4), (1.8, 2.8, 4.6), color=(206, 208, 204), mat=PAINT, skip=("-y",))
    for e, n in ((1658, -16365), (1636, -16360), (1650, -16362)):
        near.box(up((e, n), y + 1.4), (6.0, 2.8, 3.0), color=(150, 152, 148), mat=PAINT, skip=("-y",))


def yards(s):
    """Laydown, trailers, fences, barriers and the clutter of a site at work, as in autumn 2026."""
    m, near = s.main("c2_works"), s.fine("yard", "c2_works")
    W, K, G, B = yard.WHITE, yard.CREAM, yard.GREEN, yard.BLUE
    grey = (150, 154, 156)
    # North yard: containers, office trailers, pipe
    yard.boxes(m, [(2110, -15993, 14, 4, K, 3.0, 2.9), (2112, -16006, 17, 2, W, 3.2, 3.0), (2113, -16017, 14, 3, K), (2146, -15988, 15, -12, grey), (2146, -15996, 15, -12, K), (2150, -16010, 17, -4, W, 3.2, 3.0), (2150, -16022, 16, 0, K, 3.0, 3.0), (2152, -16029, 14, 0, K),
                   (2070, -16060, 12, 90, W), (2075, -16062, 12, 90, W), (2082, -16063, 22, 0, grey), (2095, -16062, 14, 90, K), (2101, -16062, 14, 90, W), (2108, -16061, 15, 90, W, 3.0, 3.0), (2119, -16060, 16, 90, K, 3.0, 3.0),
                   (2041, -16058, 12, 90, W), (2046, -16060, 12, 90, B), (2057, -16063, 12, 90, W), (2062, -16063, 12, 90, W),
                   (2145, -16051, 12, 0, W), (2160, -16054, 9, 0, K), (2183, -16063, 9, 85, W)])
    for n in (-16117.0, -16136.0, -16154.0, -16171.0, -16186.0):
        yard.pipes(m, 2066, n, 90, L=14, r=0.42, rows=2, base=6)
    yard.boxes(m, [(2046, -16105, 10, 88, grey), (2047, -16124, 10, 92, (74, 78, 82)), (2046, -16150, 11, 90, (74, 78, 82)), (2047, -16176, 12, 90, W), (2046, -16201, 12, 88, K), (2015, -16232, 14, 88, W, 3.0, 3.0)])
    yard.trailers(near, [(2206, -15985, -8, W), (2246, -15990, -8, W), (2276, -15993, -6, (74, 78, 84)), (2318, -16002, -6, W), (2348, -16006, -8, grey), (2272, -16004, -8, K),
                         (2453, -16196, 90, W), (2453, -16228, 91, W), (2453, -16244, 90, (52, 56, 60)), (2453, -16270, 90, (52, 56, 60)), (2453, -16312, 90, W), (2453, -16346, 90, (52, 56, 60)), (2454, -16432, 88, (52, 56, 60)), (2454, -16486, 90, (52, 56, 60)), (2110, -16546, 88, (160, 164, 166))])
    # Between the cooler banks: excavators park here, steel and boxes wait
    for e, n, t in ((2070, -16226, 80), (2082, -16232, 60), (2094, -16226, 75), (2110, -16236, 10), (2112, -16244, 5), (2060, -16212, 88)):
        yard.steel(near, e, n, t, L=9, w=4, h=1.3, seed=int(e))
    yard.crates(near, 2136, -16158, 90, 9, 4, colors=(W, W, (206, 210, 210)), size=(2.2, 1.6, 1.6), seed=5)
    yard.crates(near, 2135, -16186, 90, 5, 3, seed=6)
    yard.crates(near, 2140, -16300, 90, 8, 2, colors=(B, grey, W), size=(2.6, 1.6, 1.4), seed=7)
    yard.crates(near, 2141, -16345, 90, 8, 2, colors=(W, grey), size=(2.4, 1.6, 1.6), seed=8)
    for e, n, t in ((2063, -16384, 5), (2076, -16388, 20), (2090, -16386, 0), (2103, -16383, 35)):
        yard.steel(near, e, n, t, L=9, w=5, h=1.5, color=(58, 82, 108) if e > 2080 else None, seed=int(e))
    yard.reels(near, 2041, -16238, 90, 6)
    yard.toilets(near, 2024.0, -16336.0, 90)
    yard.toilets(near, 2036.0, -16232.0, 90)
    yard.reels(near, 2028, -16283, 90, 4)
    # Middle yard and the open space south of the coolers
    yard.boxes(m, [(2066, -16428, 12, -20, grey), (2071, -16435, 10, -15, W), (2093, -16431, 10, 95, K), (2094, -16440, 10, 85, (120, 124, 126)), (2140, -16432, 12, 90, (58, 62, 66)), (2138, -16474, 9, 3, W),
                   (2062, -16458, 10, 90, B), (2067, -16458, 10, 90, B), (2072, -16457, 10, 90, (70, 74, 78)), (2077, -16457, 10, 90, B), (2085, -16457, 12, 90, W), (2092, -16457, 12, 90, W),
                   (2064, -16494, 12, 0, (90, 94, 98)), (2080, -16498, 12, 0, W), (2082, -16559, 12, 0, W), (2081, -16590, 17, -3, K, 5.0, 3.0), (2066, -16512, 16, 5, W, 3.2, 3.0)])
    yard.steel(near, 2072, -16626, 0, L=12, w=8, h=1.6, seed=3)
    yard.steel(near, 2086, -16628, 5, L=12, w=8, h=1.6, seed=4)
    yard.boxes(m, [(2164, -16905, 12, 0, W), (2198, -16636, 9, 5, W), (2142, -16622, 9, 0, W), (2152, -16622, 9, 0, W), (2144, -16599, 8, 5, W), (2132, -16600, 8, -15, (110, 150, 110))])
    # Pipe spools and steel along the road between the two halls
    for k, e in enumerate(np.arange(2306, 2352, 7.5)):
        yard.steel(near, e, -16637 - 4 * (k % 2), -8 if k % 2 else 4, L=11, w=3.5, h=1.0, color=(186, 190, 192), seed=k + 20)
    yard.boxes(m, [(2374, -16633, 13, -4, W), (2390, -16633, 13, -2, W), (2312, -16627, 12, 0, W), (2320, -16628, 12, 0, W), (2424, -16633, 11, 5, (186, 188, 186)), (2380, -16658, 9, 0, grey)])
    yard.pipes(m, 2263, -16603, 0, L=16, rows=2, base=7)
    # Concrete barriers along the haul roads
    yard.barrier(near, [(2036, -16612), (2110, -16612)])
    yard.barrier(near, [(2126, -16640), (2126, -16716)])
    yard.barrier(near, [(2119, -16270), (2119, -16372)])
    # Substation: green crates and containers along the western fence
    b, bn = s.main("c2_substation"), s.fine("substation", "c2_substation")
    rng = np.random.default_rng(12)
    for k in range(26):
        e, n = (1589 + rng.uniform(-2, 2), -16288 - k * 5.0) if k % 2 else (1569 + rng.uniform(-3, 3), -16283 - k * 3.4)
        if -16412 < n:
            yard.boxes(b, [(e, n, rng.uniform(5, 9), 88 + rng.normal(0, 4), shade(G, rng.uniform(0.85, 1.15)), 2.5, 2.7)])
    yard.boxes(b, [(1607, -16206, 12, 3, W, 3.2, 3.0), (1621, -16205, 12, 0, W, 3.2, 3.0), (1637, -16206, 12, -3, W, 3.2, 3.0), (1605, -16157, 14, 0, W), (1622, -16157, 16, 0, W), (1628, -16168, 16, 0, (60, 62, 60)), (1595, -16173, 12, -8, G),
                   (1658, -16418, 10, 88, G), (1648, -16410, 9, 85, G), (1664, -16422, 10, 88, G)])
    for k, (e, n) in enumerate(((1622, -16395), (1610, -16408), (1676, -16388), (1690, -16386), (1668, -16402), (1684, -16420), (1606, -16430), (1622, -16428))):
        yard.steel(bn, e, n, 40 * k, L=10, w=5, h=1.5, seed=k + 40)
    d = np.asarray(O["c2_ditch"]["path"], float)
    f = s.fine("substation", "c2_ditch")
    for off, sd in ((-6.5, 1), (-2.0, 2), (3.5, 3), (8.0, 4)):
        yard.silt_fence(f, d, off, sd)
    # South-west gate: light tower, a barrier arm, the guard's hut
    lt = O["c2_gate_sw"]["light"]
    yard.light_tower(near, *lt["at"], h=lt["height_m"])
    y = g((2118, -16958))
    near.box(up((2119.5, -16962.0), y + 1.3), (2.2, 2.6, 2.2), color=(226, 228, 226), mat=PAINT, skip=("-y",))
    near.box(up((2119.5, -16962.0), y + 1.65), (2.24, 1.0, 2.24), color=(40, 48, 56), mat=WINDOW)


def neighbor_wall(s):
    """Wall of brown panels along the eastern and southern edge of the TVA power station, as seen in the picture of 2025."""
    m = s.main()
    path = [(2066.7, -16650.8), (2066.7, -16891.6), (2040.0, -16891.6)]
    for a, c in zip(path, path[1:]):
        a, c = np.array(a), np.array(c)
        n = int(np.linalg.norm(c - a) / 6)
        pts = [a + (c - a) * i / n for i in range(n + 1)]
        for e, q in zip(pts, pts[1:]):
            lo = min(g(tuple(e)), g(tuple(q)))
            m.wall((q[0], -q[1]), (e[0], -e[1]), lo - 0.4, lo + 3.6, color=(166, 146, 112), mat=PANEL)
            m.wall((e[0], -e[1]), (q[0], -q[1]), lo - 0.4, lo + 3.6, color=(166, 146, 112), mat=PANEL)
            m.box(up(e, lo + 1.8), (0.5, 4.2, 0.5), color=(148, 128, 96), mat=PAINT, skip=("-y",))


def build():
    s = Site("colossus.two", (2080.0, -16430.0))
    for part in (macrohard, macroharder, minihard, sheds, tents, coolers, pipes_and_buses, substation, yards, neighbor_wall):
        part(s)
    return s
