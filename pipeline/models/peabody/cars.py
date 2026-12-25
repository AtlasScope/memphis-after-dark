"""Cars that stand on the open top decks. AutoZone's stalls were all taken when the picture of 10 June 2025 was made: places
and colours are read from it. The bodies come from the fleet that drives in the streets."""
from kit import *

WHITE_, SILVER, GREY, BLACK_, BLUE_, RED_, WINE, TEAL_ = (214, 214, 210), (164, 168, 172), (96, 100, 106), (26, 28, 32), (38, 60, 104), (150, 24, 26), (86, 28, 34), (110, 140, 144)
PAINTS = dict(w=WHITE_, s=SILVER, g=GREY, k=BLACK_, b=BLUE_, r=RED_, m=WINE, t=TEAL_)
BODIES = ("sedan", "crossover", "suv", "pickup", "crossover", "sedan", "hatch", "suv", "crossover", "minivan", "sedan")


def bodies():
    """One simple mesh for every kind of car, nose towards v, standing on height 0."""
    from models.vehicles.saloon import car

    return {n: car(n, 2)[0] for n in set(BODIES)}


def park(b, made, p, y, turn, paint, k):
    """One car with its middle at p, its nose turn degrees counter-clockwise from +v."""
    own = made[BODIES[k % len(BODIES)]]
    b.merge(own, up(p, y), -np.radians(turn))
    first = len(b.c) - len(own.c)
    q = np.radians(turn)
    t, o = np.array([-np.sin(q), np.cos(q)]) * 2.35, np.array([np.cos(q), np.sin(q)]) * 1.0
    b.flat([up(np.asarray(p) + e, y + 0.03) for e in (-t - o, -t + o, t + o, t - o)], [(0, 1, 2, 3)], color=(34, 34, 35), ao=0.25)  # the dark under it
    for c in range(first, first + len(own.c)):  # this part of the fleet takes its paint from the instance, here it is in the mesh
        body = b.c[c][:, 3] == CARPAINT
        b.c[c] = np.where(body[:, None], [*paint, PAINT], b.c[c])


def rows(S, y, list_, name="cars", groups=1):
    """list_: [(a, c, out, "wkk.b")]: one letter of PAINTS a stall from a to c, a dot where it is empty, out: from the noses to
    the tails. Returns as many builders as groups, for cars that come and go at different hours."""
    made = bodies()
    out = [MeshBuilder(f"{name}-{k}") for k in range(groups)]
    rng = np.random.default_rng(11)
    for a, c, deep, who in list_:
        a, c, deep = (np.asarray(q, float) for q in (a, c, deep))
        length = np.linalg.norm(deep)
        for i, w in enumerate(who):
            if w == ".":
                continue
            p = a + (c - a) * (i + 0.5) / len(who) + deep / length * (2.75 + rng.uniform(-0.15, 0.3))
            back = rng.random() < 0.25  # some reverse in
            turn = np.degrees(np.arctan2(deep[0], -deep[1])) + (180 if back else 0) + rng.normal(0, 1.2)
            paint = np.clip(np.array(PAINTS[w]) * rng.uniform(0.85, 1.12), 0, 255)
            park(out[rng.integers(groups)], made, p, y(*p) if callable(y) else y, turn, paint, int(rng.integers(100)))
    return out
