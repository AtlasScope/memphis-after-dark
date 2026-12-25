"""Closes the narrow gaps between traced shapes.

Every shape is fitted to the aerial picture by itself, so neighbours end a hand or two apart and bare ground shows through
between a path and the stones beside it. What is loose, stones or bark, is spread up to the harder edge, as gardeners do.
"""
import numpy as np
import shapely

LOOSE = ("broken", "limestone", "mulch", "chips", "pebbles", "sand", "fines")
REACH = 0.4  # half the width of a gap that nobody would leave open, metres
POCKET = 2.6  # enclosed scraps of ground up to this size are leftovers as well, square metres
APART = ("hall floor",)  # a wall stands in the joint around these


def parts(g):
    return [p for p in shapely.get_parts(shapely.get_parts(np.atleast_1d(np.asarray(g, object)))) if p.geom_type == "Polygon"]


def gaps(whole):
    """Scraps of ground between paved shapes: narrow gaps, sharp inner corners and small pockets."""
    closed = whole.buffer(REACH).buffer(-REACH - 0.001)
    out = parts(shapely.difference(closed, whole))
    for g in parts(whole):
        out += [h for h in map(shapely.Polygon, g.interiors) if h.area < POCKET]
    return [p for p in parts(shapely.union_all(out)) if p.area > 0.01]


def close(shapes):
    """shapes: list of [name, material, geometry]; returns the geometries with the scraps added where they belong."""
    geoms = [g for _, _, g in shapes]
    tree = shapely.STRtree(geoms)
    grown = {}
    for p in gaps(shapely.union_all(geoms)):
        rim = p.buffer(0.03)
        near = [k for k in tree.query(rim, predicate="intersects")]
        if any(shapes[k][0].startswith(APART) for k in near):
            continue
        touch = {k: shapely.intersection(geoms[k].boundary, rim).length for k in near}
        loose = {k: v for k, v in touch.items() if shapes[k][1] in LOOSE and v > 0.25 * max(touch.values())}
        best = max(loose or touch, key=(loose or touch).get, default=None)
        if best is not None:
            grown.setdefault(best, []).append(rim)
    return [shapely.set_precision(shapely.union_all([g, *grown[k]]), 0.01) if k in grown else g for k, g in enumerate(geoms)], sum(map(len, grown.values()))
