"""Builds every vehicle at three levels of detail: python3 pipeline/models/vehicles/build.py"""
import sys
from pathlib import Path

here = Path(__file__).resolve()
sys.path[:0] = [str(here.parents[2]), str(here.parents[1])]

CARS = ("sedan", "hatch", "crossover", "suv", "minivan", "pickup", "worktruck", "van")
TRAILERS = ("dryvan", "reefer", "flatbed", "tank", "container")


def describe(c):
    """Measures of a car body for the browser."""
    s, z0 = c.s, c.z0
    k = c.cabin
    f, r = s.get("face", {}), s.get("back", {})
    span = lambda q, d: (q.get("span", d)[0] + 1) / 2 * s["W"] / 2
    mid = lambda q, d: sum(sum(v) for v in q.get("lamp", d)) / 4
    return dict(size=(c.L, c.W, c.H), axles=c.axles, r=c.r, track=s["W"] - s.get("tyre", 0.225) - 0.06, steer=1, cabin=(k["zb"][0], k["zb"][3], k["belt"], k["roof"] - 0.06, k["w"]),
                lamps=((span(f, (0.6, 1)), mid(f, ((0.6, 0.64), (0.68, 0.76))), z0 + 0.08), (span(r, (0.5, 1)), mid(r, ((0.77, 0.75), (0.87, 0.9))), -z0 - 0.04)))


def make(name):
    """name: model, or model.level. Returns the mesh and its measures."""
    from models.vehicles import others, saloon, trucks

    base, _, lod = name.partition(".")
    lod = int(lod or 0)
    if base in CARS:
        b, c = saloon.car(base, lod)
        return b, describe(c)
    if base == "police":
        b, c = trucks.police(lod)
        return b, describe(c)
    if base in TRAILERS:
        return trucks.trailer(base, lod)
    f = dict(tractor=trucks.tractor, boxtruck=trucks.boxtruck, dump=trucks.dump, parcel=trucks.stepvan, citybus=trucks.citybus, schoolbus=trucks.schoolbus, ambulance=trucks.ambulance, motorcycle=others.motorcycle, carriage=others.carriage, pedicab=others.pedicab)[base]
    return f(lod)


if __name__ == "__main__":
    from models.vehicles import pack

    pack.build()
