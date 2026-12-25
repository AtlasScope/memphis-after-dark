"""Puts the park models into shared meshes and publishes them with their places."""
import json

from . import batture, bluff, canopy, cobbles, edges, footbridge, heritage, landing, moving, north, pavilions, play, street_side, terrace
from .kit import *
import flyway  # noqa: E402
import hall  # noqa: E402


def group(name, site, parts, near):
    """One main and one fine mesh with the origin of the site. parts: (main, fine) builders in the coordinates of the site.

    The fine mesh casts shadows here, because benches, lamps and stones that stand on open ground float without them."""
    main, fine = MeshBuilder(f"parks-{name}"), MeshBuilder(f"parks-{name}-fine")
    for b, f in parts:
        for into, part in ((main, b), (fine, f)):
            if part is not None and part.count:
                into.merge(part)
    for b in (main, fine):
        weather(b)
        grounded(b, site)
        lamplight(b, site)
    out = [dict(mesh=main, at=site.at)]
    return out + ([dict(mesh=fine, at=site.at, fine=True, near=near, shadow=True)] if fine.count else [])


def place_of(key, name, detail, ring, base, top, basis="reconstructed"):
    """Something to point at. The browser takes these prisms for solid when somebody walks, about 1.15 m above the feet, so
    whatever is open to people ends below that height or starts above their heads."""
    return {"id": key, "name": name, "basis": basis, "detail": detail, "ring": ring, "base": float(base), "top": float(top)}


def stand(site, parts, east, north, y, turn):
    """Moves a pair of builders drawn in their own axes to where they stand."""
    out = []
    for part in parts:
        b = MeshBuilder(part.name)
        place(b, part, east, north, y, turn, site)
        out.append(b)
    return tuple(out)


def between(low, high):
    """Which of the things along the street belong to a group: those with a northing in this range."""
    return lambda p: low <= p[1] < high


def core():
    site = Site(-290.0, -900.0, 14.8)
    e, n, turn = canopy.FRAME
    parts = [sift(*stand(site, canopy.build(), e, n, 14.80, turn), 1.4), pavilions.build(site), sift(*play.build(site), 2.0), sift(*edges.build(site), 3.0), sift(*street_side.build(site, between(-1000, 0)), 1.0), terrace.build(site, between(-1000, 0))]
    f = Frame(e, n, -23.0)
    places = [
        place_of("sunset-canopy", "Sunset Canopy", "Tom Lee Park's open-air hall of 2023 by Studio Gang: 85 timber coffers on six bundles of steel pipes, 54 metres long, over courts anyone can use. Dedicated to Tyre Nichols; the painted floor is a stand-in for James Little's.", f.rect(-18.8, -27.2, 18.8, 27.2), 19.5, 29.0),
        place_of("river-pavilions", "Civic pavilions", "Two low pavilions of 2023 with roofs that shade the grills, tables and rest rooms of Tom Lee Park.", [(-233.0, -872.0), (-228.2, -878.0), (-211.0, -864.6), (-201.0, -863.0), (-195.6, -862.4), (-182.6, -866.4), (-178.6, -861.0), (-188.0, -855.6), (-201.6, -852.0), (-203.4, -859.6), (-213.0, -860.6), (-226.6, -866.0)], 14.0, 20.0),
        place_of("river-creatures", "River creature playground", "Sturgeon, salamander and otters of the Mississippi, large enough to climb. These are simplified stand-ins for the originals of 2023.", [(-252.0, -908.0), (-240.0, -908.0), (-240.0, -921.0), (-252.0, -921.0)], 14.0, 18.5),
    ]
    return group("core", site, parts, 330.0), places


def south():
    site = Site(-430.0, -1130.0, 14.6)
    places = [
        place_of("tom-lee-memorial", "Tom Lee Memorial", "On 8 May 1925 Tom Lee, who could not swim, pulled 32 people from the river into his skiff Zev after the steamer M. E. Norman turned over. Bronze of 2006 by David Alan Clark, shown here as a plain stand-in.", Frame(-426.8, -1074.8).ring(*[(3.0 * np.cos(a), 3.0 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 12, endpoint=False)]), 14.0, 18.0),
        place_of("monument-to-listening", "A Monument to Listening", "Thirty-odd seats of basalt in a ring of birches by Theaster Gates, 2023: a place to sit with one another.", Frame(-391.4, -1130.0).ring(*[(8.2 * np.cos(a), 8.2 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 14, endpoint=False)]), 14.0, 16.4),
    ]
    return group("south", site, [sift(*batture.build(site), 3.0), sift(*street_side.build(site, between(-1300, -1000)), 1.0), terrace.build(site, between(-1400, -1000))], 340.0), places


def quay():
    site = Site(60.0, -460.0, 15.758)
    text = "Boat landing of 2014 by RTN Architects under a lawn one can walk up. The ramp in the red drum meets a floating dock that rises and falls with the river, by more than 15 metres in a year of extremes."
    # The arch of the roof in short pieces: each ends less than a step above the one before, and starts above the hall it covers
    places = []
    cuts = np.arange(-72, 61, 5.5)
    for u0, u1 in zip(cuts, cuts[1:]):
        (r0, s0, h0), (r1, s1, h1) = hall.edges(u0), hall.edges(u1)
        top = min(h0, h1) - NAVD
        hollow = hall.RIVER_SIDE[0] < (u0 + u1) / 2 < hall.HALL[1]
        ring = [tuple(np.round(hall.at(u, v), 2)) for u, v in ((u0, r0), (u0, s0), (u1, s1), (u1, r1))]
        places.append(place_of("beale-street-landing", "Beale Street Landing", text, ring, top - 0.7 if hollow else 13.5, top))
    places.append(place_of("beale-street-landing-tower", "Beale Street Landing", text, [tuple(np.round(hall.at(u, v), 2)) for u, v in ((-3.4, -3.4), (-3.4, 3.4), (3.4, 3.4), (3.4, -3.4))], 24.0, 31.0))
    (e0, n0), R = cobbles.RIM
    places.append(place_of("union-overlook", "Union Avenue Overlook", "Part of the restoration of the Cobblestone Landing, reopened on 12 December 2025. The stones below were laid from 1859 on for steamboats; more than a hundred iron mooring rings are left.", [(e0 + R * np.sin(np.radians(a)), n0 + R * np.cos(np.radians(a))) for a in (240, 260, 280, 300, 320, 346)] + [(338.2, -105.4), (331.8, -120.6)], 12.5, cobbles.LEVEL - NAVD + 0.95))
    places.append(place_of("meander-sculpture", "Meander", "Kinetic steel sculpture by Evan Lewis over the north island of the landing; its arms turn with the wind. Shown as a plain stand-in.", Frame(168.0, -402.3).ring(*[(5.0 * np.cos(a), 5.0 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 8, endpoint=False)]), 17.0, 28.0))
    return group("quay", site, [landing.build(site), sift(*cobbles.build(site), 1.4)], 300.0), places


def cliff():
    site = Site(-630.0, -1490.0, 20.0)
    f = Frame(-638.4, -1508.0)
    places = [
        place_of("memphis-flyway", "Memphis Flyway", "Open since 12 June 2026: a walk of 67 metres by Studio Gang and SCAPE that swings out over the willows and ends in a loop above the river. Plan and height are measured in three photographs, because no survey shows it yet.", shapely.get_coordinates(shapely.Polygon([*flyway.LEFT[24:], *flyway.FRONT, *flyway.RIGHT[:23:-1]]).buffer(0).simplify(0.4).exterior)[:-1], flyway.END - NAVD - 0.9, flyway.END - NAVD + 0.95),
        place_of("bluff-walk-bridge", "Bluff Walk Footbridge", "Arched steel bridge that carries the Bluff Walk over Riverside Drive, with a row of globe lamps on either side.", footbridge.outline(), 28.4, 30.6),
        place_of("ashburn-coppock-overlook", "Ashburn-Coppock Overlook", "Stone terrace at the edge of the bluff. To the north lie Tom Lee Park, the Pyramid and the Hernando de Soto Bridge.", f.ring((-6, -4.5), (-6, 1), (0.5, 7), (5.5, 5.5), (6.5, 0), (0, -6.5)), 26.0, ground((-638.4, -1508.0)) + 0.95),
    ]
    places.append(place_of("martyrs-park", "Martyrs Park monument", "For the people who stayed to nurse the city through the yellow fever of 1878, many of whom died. The original is by Harris Sorrelle, 1971; the figures here are plain stand-ins.", Frame(-965.5, -1811.5).ring(*[(2.4 * np.cos(a), 2.4 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 8, endpoint=False)]), 27.6, 34.0))
    return group("cliff", site, [sift(*bluff.build(site), 2.0), sift(*street_side.build(site, between(-3000, -1300)), 1.0)], 300.0), places


def upstream():
    site = Site(465.0, 260.0, 15.6)
    places = [
        place_of("river-garden", "River Garden", "Park of 2018 on the former Jefferson Davis Park: rooms on stilts with a net between them, nests woven from driftwood, hammocks and a dining pavilion.", [(428.0, 298.0), (434.0, 296.0), (446.0, 304.0), (440.6, 313.6), (433.0, 315.0), (429.0, 308.0)], 17.9, 20.0),
        place_of("fourth-bluff-park", "Fourth Bluff Park", "Laid out in 1908 by George Kessler as Confederate Park, renamed after the bluff it stands on. Its statue of Jefferson Davis was taken down in December 2017.", [(518.6, 236.0), (513.6, 224.4), (538.6, 212.4), (544.6, 226.0)], 25.8, 27.95),
    ]
    return group("north", site, [sift(*north.build(site), 2.0)], 220.0), places


def uplands():
    site = Site(-1340.0, -2400.0, 30.2)
    ring = lambda name: getattr(heritage, name)
    places = [
        place_of("metal-museum-bluff", "Metal Museum, bluff campus", "House of the former Marine Hospital and home of the museum from 1979. The collection moved to Overton Park in September 2026; these grounds are to reopen in 2027.", ring("MANOR"), 29.5, 42.0),
        place_of("metal-museum-smithy", "Smithy and foundry", "Where the smiths of the Metal Museum worked iron and cast bronze within sight of three bridges.", ring("SMITHY"), 29.5, 36.5),
        place_of("chickasaw-heritage-park", "Chickasaw Heritage Park", "Two mounds raised by Native Americans centuries before the city. The western one was hollowed out for a battery in the Civil War. Sacred ground: please stay off the mounds.", [(-1400, -2460), (-1414, -2464), (-1425, -2476), (-1435, -2496), (-1438, -2510), (-1434, -2514), (-1417, -2522), (-1377, -2527), (-1374, -2506), (-1367, -2495), (-1371, -2472), (-1374, -2468), (-1382, -2464)], 29.0, 37.6),
    ]
    return group("heritage", site, [heritage.build(site)], 260.0), places


GROUPS = {"quay": quay, "core": core, "south": south, "cliff": cliff, "north": upstream, "heritage": uplands}

# Middles of the generic buildings that these models replace, metres east and north
REPLACED = [(11.1, -462.0), (28.5, -540.6), (-222.9, -869.1), (-192.0, -859.2), (-286.1, -912.3), (444.2, 292.3), (-1322.9, -2367.2), (-1404.9, -2362.1), (-1385.1, -2415.0), (-1409.1, -2383.2), (-1355.0, -2346.1), (-1360.7, -2410.5)]


def publish(only=()):
    meshes, places = [], []
    for name, make in GROUPS.items():
        if only and name not in only:
            continue
        m, p = make()
        meshes += m
        places += p
    save_area("parks", meshes, places)
    if not only or "cliff" in only:
        path = OUT / "models" / "parks.area.json"
        path.write_text(json.dumps(json.loads(path.read_text()) | {"fences": footbridge.wires()}, separators=(",", ":"), ensure_ascii=False))
    save_replaced("parks", [Frame(e, n).rect(-3, -3, 3, 3) for e, n in REPLACED])
    if not only or "quay" in only:
        moving.publish()
