"""Puts the riverfront buildings into shared meshes and publishes them with their places and the plans they replace."""
from .kit import *
from . import amphitheatre, artground, artmuseum, cannon, convention, cossitt, cottonrow, foot, gate, landing, lawschool, park, pyramid, riverline, riverwalk, terminal, welcome
from .skin import KEPT, Ground, keep, soil

PYRAMID = Frame(737.685, 1218.016, -18.2046)
PLAZA = 69.3 - NAVD
MUSEUM = Frame(425.0, -85.7, -18.3)
GALLERY = 82.2 - NAVD  # floor of the museum, level with the south corner of Front Street
SCENE = Frame(0, 0, 0)  # for parts drawn where they stand


def group(name, east, y, north, parts, near):
    """One main and one fine mesh around (east, north) at scene height y. parts: (main, fine, frame in the scene, scene height)."""
    main, fine = MeshBuilder(f"riverfront-{name}"), MeshBuilder(f"riverfront-{name}-fine")
    for b, f, frame, level in parts:
        here = Frame(frame.c[0], frame.c[1], -np.degrees(frame.heading), (east, north))
        for into, part in ((main, b), (fine, f)):
            if part is not None and part.count:
                place(into, part, here, level - y)
    at = (east, y, north)
    return [dict(mesh=main, at=at), dict(mesh=fine, at=at, fine=True, near=near)]


def place_of(key, name, detail, ring, base, top, basis="measured"):
    return {"id": key, "name": name, "basis": basis, "detail": detail, "ring": ring, "base": base, "top": top}


def tended():
    """Everything marked with keep() since the last call, as polygons for save_area."""
    whole = shapely.union_all([shapely.make_valid(g).buffer(0.4) for g in KEPT]).simplify(0.5)
    KEPT.clear()
    rings = lambda g: [np.asarray(r.coords)[:-1] for r in (g.exterior, *g.interiors) if Polygon(r).area > 12]
    return [rings(g) for g in shapely.get_parts(whole) if g.geom_type == "Polygon" and Polygon(g.exterior).area > 12]


def group_pyramid():
    keep(PYRAMID.rect(-46, -126, 46, -80))  # drive and pavement before the porch
    meshes = group("pyramid", 737.685, PLAZA, 1218.016, [(*pyramid.build(), PYRAMID, PLAZA), (*foot.build(), PYRAMID, PLAZA)], 420.0)
    places = [place_of(
        "pyramid", "The Pyramid",
        "Stainless steel arena of 1991 by Rosser Fabrap, 98 metres to the tip; since 2015 a Bass Pro Shops store with a hotel, a swamp and an observation deck.",
        PYRAMID.rect(-88, -103, 88, 88), PLAZA - 2, PLAZA + 97)]
    return meshes, places, [PYRAMID.rect(-88, -88, 88, 88), PYRAMID.rect(-31, -104, 31, -78)]


def group_bluff():
    """The edge of the bluff along Front Street: museum, library, law school, and the cotton houses across the street."""
    law, books, row = Frame(*lawschool.CENTER), Frame(*cossitt.CENTER), Frame(*cottonrow.CENTER)
    y_law, y_books, y_row = lawschool.GROUND - NAVD, cossitt.GROUND - NAVD, cottonrow.GROUND - NAVD
    parts = [(*artmuseum.build(), MUSEUM, GALLERY), (*artground.build(), SCENE, 0.0), (*lawschool.build(), law, y_law), (*lawschool.build_bridge(), SCENE, y_law), (*cossitt.build(), books, y_books), (*cottonrow.build(), row, y_row)]
    lots = [row.rect(cottonrow.WEST, v0, cottonrow.ENDS[k], v1) for k, (v0, v1) in cottonrow.LOTS.items()]
    v = [x for lot in cottonrow.LOTS.values() for x in lot]
    places = [
        place_of("memphis-art-museum", "Memphis Art Museum",
                 "Herzog & de Meuron with archimania, opened on 6 December 2026: a brick box around a court, with a garden on its roof.",
                 MUSEUM.rect(-43, -40.5, 43, 40.5), GALLERY - 9, GALLERY + 15, "reconstructed"),
        place_of("memphis-law-school", "University of Memphis Law School",
                 "Opened in 1885 as custom house, court house and post office, enlarged in 1903 and 1930, law school since 2010.",
                 law.rect(-23, -45, 24, 45), y_law - 1, y_law + 27),
        place_of("cossitt-library", "Cossitt Library",
                 "The city's first public library opened here in 1893, and a red block of it still stands. The hall behind white fins dates from 1959 and reopened in 2023.",
                 books.rect(-30, -21, 28, 16.5), y_books - 1, y_books + 19),
        place_of("cotton-row", "Cotton Row",
                 "Offices and classing rooms of cotton merchants, 1850s to 1936. Their skylights face north, because samples were graded in even light.",
                 row.rect(cottonrow.WEST, min(v), cottonrow.EAST, max(v)), y_row, y_row + 20)]
    plans = [MUSEUM.rect(-43, -40.5, 43, 40.5), [(396.4, -29.6), (481.5, -57.9), (453.1, -142.2), (368, -113.8)], law.rect(-23, -45, 24, 45), books.ring(*cossitt.HALL), books.ring(*cossitt.OLD), *lots]
    return group("bluff", 450.0, GALLERY, -60.0, parts, 320.0), places, plans


def group_island_north():
    """Terminal, amphitheatre and the river from Cairo to Greenville."""
    y = 71.0 - NAVD
    bowl = [(92, 340), (104, 372), (128, 384), (158, 340), (168, 313), (124, 268), (98, 279), (84, 308)]
    keep(bowl)
    parts = [terminal.build(), amphitheatre.build(soil((70, 230, 180, 395))), riverwalk.build(riverwalk.NORTH, (5, 300, 185, 545))[:2]]
    marina = MeshBuilder("landing"), MeshBuilder("landing-fine")
    marina[0].ground = marina[1].ground = 71.0 - NAVD
    landing.build(*marina)
    river = [list(p) for p in riverwalk.MODEL.buffer(2.0).simplify(1.5).exterior.coords[:-1]]
    places = [
        place_of("mud-island-terminal", "Mud Island terminal", "Terraces of 1982 by Roy P. Harrover at the island end of the footbridge. Since 1 May 2026 the old river museum holds the exhibition Baron Von Opperbean and the River of Time.",
                 terminal.T.ring(*terminal.BODY), y, 94 - NAVD),
        place_of("mississippi-river-model", "Riverwalk", "The lower Mississippi from Cairo, Illinois, to the Gulf in concrete, 1982: 2,000 feet long, thirty inches to the mile. The bed is dry.",
                 river, y - 2, y + 2.5, "reconstructed"),
        place_of("mud-island-amphitheatre", "Mud Island Amphitheatre", "Concert bowl of 1982 by Roy P. Harrover facing the skyline. No season has been held here since 2018.",
                 bowl, y - 2, 89 - NAVD)]
    plans = [terminal.T.ring(*terminal.BODY), terminal.NORTH_WING, terminal.SOUTH_WING, terminal.NORTH_ROOF, terminal.SOUTH_ROOF, amphitheatre.HOUSE, amphitheatre.ROOF, landing.OUTLINE]
    return group("island-north", 130.0, y, 430.0, [(*p, SCENE, 0.0) for p in (*parts, marina)], 300.0), places, plans


def group_island_south():
    """The river from Greenville to the Gulf, the letters, the lawn and the flags."""
    y = 71.0 - NAVD
    walk = riverwalk.build(riverwalk.SOUTH, (5, 35, 185, 325))
    b, fine = MeshBuilder("park"), MeshBuilder("park-fine")
    b.ground = fine.ground = 71.0 - NAVD
    over = Ground((60, -145, 170, 60))
    park.letters(b)
    park.kiosk(b, fine)
    park.lawn(fine, over)
    park.frame_bed(b, over)
    park.flags(b, fine)
    keep([(48.5, -85.5), (67.5, -85.5), (67.5, -64.5), (48.5, -64.5)])
    places = [
        place_of("memphis-letters", "MEMPHIS letters", "Set up in 2019 on the lawn of Mud Island, three metres high, with the towers of downtown behind them.", park.SIGN, y - 1, y + 4),
        place_of("river-model-gulf", "Gulf of Mexico", "The model river ends in this painted pool, one acre of shallow water south of New Orleans at the scale of the Riverwalk.",
                 riverwalk.BASIN[:10], y - 3, y + 1, "reconstructed"),
        place_of("mud-island-flags", "Flag plaza", "Seven poles at the southern field of Mud Island River Park.", [(50, -84), (66, -84), (66, -66), (50, -66)], y, y + 28)]
    return group("island-south", 100.0, y, 100.0, [(*walk[:2], SCENE, 0.0), (b, fine, SCENE, 0.0)], 300.0), places, [park.KIOSK]


def group_entrance():
    """What stands at both ends of the footbridge's city side: the entrance on Front Street, the garage, the welcome centre."""
    y = 78.6 - NAVD
    parts = [gate.build(soil((600, 430, 715, 650))), welcome.build()]
    places = [
        place_of("mud-island-entrance", "Mud Island entrance", "Bridge house of 1982 by Roy P. Harrover on Front Street. The footbridge is open, the monorail below it has stood still since July 2018.",
                 gate.E.ring(*gate.BODY), y - 3, 94.3 - NAVD),
        place_of("mud-island-garage", "Mud Island garage", "Two crossing decks on the bluff north of the footbridge.", gate.YARD, y - 4, 83.5 - NAVD),
        place_of("tennessee-welcome-center", "Tennessee Welcome Center", "State visitor centre where the bridge from Arkansas lands, with a tower of 28 metres.", welcome.W.rect(-17, -11, 17, 11), 73.8 - NAVD, 102 - NAVD)]
    plans = [gate.E.ring(*gate.BODY), gate.YARD, welcome.W.rect(-17, -11, 17, 11)]
    return group("entrance", 580.0, y, 500.0, [(*p, SCENE, 0.0) for p in parts], 320.0), places, plans


def group_convention():
    """The convention block at the north end of Main Street with the hotel beside it."""
    y = 80.0 - NAVD
    hall, hotel = Frame(*convention.CENTER), Frame(*riverline.CENTER)
    keep(hall.ring((-32, -197), (8, -197), (8, -140), (-20, -140)))  # the paved corner with the sculpture
    parts = [(*convention.build(), hall, y), (*cannon.build(), hall, y), (*riverline.build(), hotel, y)]
    places = [
        place_of("renasant-convention-center", "Renasant Convention Center", "Exhibition hall designed in 1967 by Haglund & Venable, rebuilt and clad in copper-coloured metal from 2018 to 2021. Front Street runs through beneath it.",
                 hall.ring(*convention.BODY), y - 8, y + 31),
        place_of("cannon-center", "Cannon Center for the Performing Arts", "Concert hall of 2003 by LMN Architects with Williamson Pounders and Pickering, its roof one tilted white plane.",
                 hall.ring((-21, -187), (61, -193), (61, -114), (73, -92), (70, -71), (-21, -73)), y, y + 35),
        place_of("memphis-riverline-hotel", "Memphis Riverline Hotel", "Hotel tower of 1985, bought by the city in November 2025 and renamed in February 2026.", hotel.ring(*riverline.TOWER), y, y + 64)]
    plans = [hall.ring(*convention.BODY), hall.rect(-85, -73, 78, -57), hall.rect(-22, -193, 74, -62), hall.ring(*convention.BODY[2:5], (60, 88), (72, 80)), hotel.ring(*riverline.TOWER), hotel.ring(*riverline.DECK), hotel.ring(*riverline.TERRACE), hotel.rect(-36.5, 26.3, -18, 61.5), hotel.ring((-15, 22.6), (29, 22.6), (8, 43.4))]
    return group("convention", 850.0, y, 750.0, parts, 340.0), places, plans


GROUPS = {"pyramid": group_pyramid, "bluff": group_bluff, "island-north": group_island_north, "island-south": group_island_south, "entrance": group_entrance, "convention": group_convention}


def make(name):
    """One group: its meshes, places, the plans of what it replaces, the ground it looks after."""
    KEPT.clear()
    return *GROUPS[name](), tended()


def save(meshes, places, plans, kept):
    save_area("riverfront", meshes, places, kept=kept)
    if plans:
        save_replaced("riverfront", plans)


def publish(only=()):
    """Builds and writes all groups, or only some for a quick look; then the list of replaced plans stays as it is."""
    parts = [make(name) for name in GROUPS if not only or name in only]
    meshes, places, plans, kept = [[x for p in parts for x in p[k]] for k in range(4)]
    save(meshes, places, [] if only else plans, kept)
