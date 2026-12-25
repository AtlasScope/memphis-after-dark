"""The five mallards of the Peabody, a drake and four hens. They spend the hours from five in the afternoon to eleven in the
morning on the roof and the others in the lobby fountain, so they are a mesh of their own that comes and goes by the clock.
Size, build and plumage are a mallard's; the poses are invented."""
from kit import *

DRAKE = dict(breast=(86, 48, 34), flank=(164, 160, 150), back=(112, 100, 88), rump=(26, 26, 28), tail=(196, 192, 184), ring=(222, 222, 216), head=(18, 66, 44), bill=(178, 160, 58))
HEN = dict(breast=(128, 94, 62), flank=(134, 104, 72), back=(92, 68, 46), rump=(104, 78, 54), tail=(150, 124, 92), ring=(140, 112, 80), head=(118, 92, 66), bill=(170, 108, 52))


def mallard(coat, legs):
    """One duck half a metre long at the origin, looking along +x, its keel at height 0."""
    b = MeshBuilder("mallard")
    line = [(-0.30, 0.17, 0.012), (-0.24, 0.145, 0.040), (-0.16, 0.12, 0.078), (-0.05, 0.105, 0.102), (0.06, 0.108, 0.104), (0.15, 0.13, 0.082), (0.20, 0.155, 0.050)]
    for i, j, k in ((0, 1, "tail"), (1, 2, "rump"), (2, 4, "flank"), (4, 6, "breast")):
        part = line[i:j + 1]
        b.tube([(x, y, 0) for x, y, _ in part], [r for *_, r in part], sides=10, caps=False, color=coat[k])
    b.tube([(-0.22, 0.185, 0), (-0.08, 0.20, 0), (0.05, 0.192, 0)], [0.03, 0.052, 0.03], sides=8, color=coat["back"])  # folded wings
    b.tube([(0.165, 0.165, 0), (0.195, 0.225, 0)], [0.052, 0.036], sides=8, caps=False, color=coat["breast"])
    b.tube([(0.195, 0.225, 0), (0.203, 0.245, 0)], [0.037, 0.037], sides=8, caps=False, color=coat["ring"])
    b.tube([(0.203, 0.245, 0), (0.212, 0.29, 0), (0.222, 0.325, 0), (0.234, 0.352, 0), (0.24, 0.37, 0)], [0.036, 0.04, 0.05, 0.04, 0.008], sides=8, color=coat["head"])
    b.tube([(0.262, 0.322, 0), (0.30, 0.312, 0), (0.335, 0.306, 0)], [0.022, 0.016, 0.014], sides=6, color=coat["bill"])
    for z in (-0.045, 0.045):
        b.box((0.262, 0.336, z), (0.012, 0.012, 0.008), color=(14, 14, 14))
        if legs:
            b.beam((0.01, 0.03, z), (0.01, -0.09, z), 0.014, 0.014, up=(1, 0, 0), color=(206, 104, 38))
            b.box((0.035, -0.085, z), (0.07, 0.01, 0.05), color=(206, 104, 38))
    return b


def ducks(places):
    """places: [(u, v, height, heading in degrees counter-clockwise from +u, drake, on their feet), ...]"""
    b = MeshBuilder("peabody-ducks")
    for u, v, y, turn, drake, legs in places:
        b.merge(mallard(DRAKE if drake else HEN, legs), (u, y + (0.09 if legs else -0.055), -v), -np.radians(turn))
    return b
