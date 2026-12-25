"""What stands along the paths of Tom Lee Park: light poles, seats of the Civic Gateway, sandstone and lamps of the bluff path."""
import json

from .bluff import offset
from .kit import *
from .play import bench, handrail, stand, wood_fence

HONEY = [(146, 122, 92), (134, 108, 80), (118, 92, 72), (156, 138, 108), (124, 112, 96)]  # layered sandstone, honey to brown grey


@functools.cache
def lines():
    """Middle lines of the drawn paths by name, metres east and north."""
    rows = json.loads((Path(shape.__file__).parent / "plan.json").read_text())
    return {r["name"]: np.array(r.get("line") or r.get("guide"), float) for r in rows if r.get("line") or r.get("guide")}


def poles(b, site):
    """Tall dark poles with a few aimed spots, on the side of the river."""
    p = pole_light()
    for name, side, step in (("main north", 3.9, 31.0), ("main core", 3.9, 33.0), ("main south", 4.0, 33.0), ("street walk middle", -3.2, 40.0)):
        for e, n, head in along(lines()[name], step, offset=side):
            stand(b, p, site, e, n, head + 90)


def cutbank(b, f, site):
    """Slabs of sandstone that hold the slope below every leg of the switchback, and low leaning lamps along it."""
    rng = np.random.default_rng(620)
    lamp = MeshBuilder("lean")
    lamp.beam((0, -0.1, 0), (0, 0.95, -0.22), 0.09, 0.09, color=(44, 42, 40), mat=PAINT)
    lamp.box((0, 0.90, -0.245), (0.06, 0.03, 0.05), color=(255, 204, 140), mat=LAMP, light=2.6, prog=WITH_LAMPS)
    for name, half in (("cutbank one", 1.8), ("cutbank two", 1.6), ("cutbank three", 1.5), ("cutbank four", 1.55), ("bluff walk north", 1.3)):
        line = lines()[name]
        total = shapely.LineString(line).length
        out = along(line, 1.55, offset=half + 0.35)
        other = along(line, 1.55, offset=-half - 0.35)
        # The slope falls to the side where the ground two metres out is lower
        low = np.mean([ground(o[:2]) for o in along(line, 6.0, offset=half + 2.6)]) - np.mean([ground(o[:2]) for o in along(line, 6.0, offset=-half - 2.6)])
        s = 1 if low < 0 else -1
        if name != "bluff walk north":
            for row in range(3):
                run_ = along(line, 1.55, offset=s * (half + 0.32 + 0.52 * row))
                keep = 1.0
                for k, (e, n, head) in enumerate(run_):
                    if k % 9 == 0:
                        keep = rng.choice([0.0, 0.55, 1.0], p=[0.25, 0.3, 0.45]) if row else rng.choice([0.0, 1.0], p=[0.12, 0.88])
                    if rng.random() > keep:
                        continue
                    here = ground(along(line, 1.55)[min(k, len(run_) - 1)][:2])
                    top = min(here + 0.16 - 0.27 * row, ground((e, n)) + 0.42)
                    size = (rng.uniform(1.2, 1.75), 0.34, rng.uniform(0.44, 0.6))
                    x, y, z = site.p(e, n, top - 0.17)
                    block(b if row == 0 else f, (x, y, z), size, head - 90 + rng.uniform(-3, 3), seed=int(e * 31 + n * 7) % 99991, color=HONEY[rng.integers(5)], rough=0.022)
        for e, n, head in along(line, 5.2, offset=-s * (half + 0.28)):
            stand(b, lamp, site, e, n, head + (90 if s > 0 else -90))
    foot = lines()["cutbank one"][:8]
    handrail(f, site, [tuple(p) for p in offset(foot, 1.6)], h=0.95, color=(172, 176, 178))
    handrail(f, site, [tuple(p) for p in offset(lines()["cutbank stair"], 1.15)], h=0.95, color=(172, 176, 178))


def gateway(b, f, site):
    """Civic Gateway: curved seats that look down the river, low walls that step the terrace, two pale cubes."""
    for (e0, n0), (e1, n1), bow in (((-0.4, -579.2), (11.2, -585.4), 0.9), ((-5.0, -582.7), (8.5, -589.6), 1.0), ((-9.2, -586.5), (6.5, -594.2), 1.1)):
        a, c = np.array([e0, n0]), np.array([e1, n1])
        d = (c - a) / np.linalg.norm(c - a)
        s = np.array([d[1], -d[0]])
        pts = [a + (c - a) * t + s * bow * 4 * t * (1 - t) for t in np.linspace(0, 1, 7)]
        for p, q in zip(pts, pts[1:]):
            bench(b, site, *p, *q, h=0.48, w=0.62, color=(196, 188, 172))
            m, dd = (p + q) / 2, q - p
            x, y, z = site.on(*m, 0.49)
            f.box((x, y, z), (0.50, 0.05, np.linalg.norm(dd) - 0.05), yaw=np.arctan2(dd[0], dd[1]), color=(156, 112, 72), mat=WOOD)
    for e, n in ((-2.3, -585.4), (1.5, -588.5)):
        x, y, z = site.on(e, n, 0.22)
        b.box((x, y, z), (1.6, 0.46, 1.6), yaw=0.48, color=(206, 202, 192), mat=CONCRETE)
    for (e0, n0), (e1, n1) in (((-37.7, -600.8), (-40.8, -615.0)), ((-26.2, -600.4), (-33.8, -616.2)), ((-15.4, -603.5), (-25.0, -616.5)), ((-5.4, -608.0), (-18.8, -620.4))):
        bench(b, site, e0, n0, e1, n1, h=0.50, w=0.55, color=(190, 182, 166))
    for name, a, c, side in (("main north", 0.18, 0.34, -3.1), ("main north", 0.52, 0.66, 3.1), ("main core", 0.42, 0.55, 3.0), ("main core", 0.70, 0.82, -3.0)):
        g = shapely.LineString(lines()[name])
        part = [np.array(g.interpolate(t, normalized=True).coords[0]) for t in np.linspace(a, c, 14)]
        wood_fence(f, site, [tuple(p) for p in offset(part, side)])


def build(site):
    b, f = MeshBuilder("edges"), MeshBuilder("edges-fine")
    poles(b, site)
    cutbank(b, f, site)
    gateway(b, f, site)
    return b, f
