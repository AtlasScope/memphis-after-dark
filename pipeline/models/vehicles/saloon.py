"""The family of cars: sizes, shapes and faces of sedan, hatchback, crossover, large SUV, minivan and pickups."""
import numpy as np

from mesh_format import BRAKE, CARPAINT, GLASS, HEAD, LAMP, MATTE, METAL, PAINT, TAIL, TURN_LEFT, TURN_RIGHT

from .cars import BODY, CHROME, FAR, GLOSS, MIDDLE, NEAR, PANE, PLASTIC, SEAM, Car

LENS = dict(color=(150, 156, 162), mat=GLASS)
SHROUD = dict(color=(18, 19, 21), mat=PAINT)
AMBER, WHITE, RED = (255, 122, 10), (255, 246, 228), (255, 18, 8)
RUBY = dict(color=(112, 6, 8), mat=PAINT)


def lamp(color, light, prog):
    return dict(color=color, mat=LAMP, light=light, prog=prog)


SPECS = dict(
    sedan=dict(
        L=4.88, W=1.84, H=1.445, front=0.955, wb=2.82, r=0.335,
        nose=[(0.18, 0.085), (0.30, 0.035), (0.44, 0.0), (0.60, 0.004), (0.70, 0.035), (0.80, 0.14), (1.1, 0.6)],
        tail=[(0.25, 0.10), (0.38, 0.03), (0.52, 0.0), (0.72, 0.02), (0.92, 0.06), (1.05, 0.085), (1.3, 0.2)],
        top=[(0, 0.735), (0.18, 0.800), (0.6, 0.885), (1.35, 0.965), (2.2, 0.985), (3.4, 1.010), (4.2, 1.040), (4.72, 1.052), (4.88, 1.045)],
        nf=2.7, nr=3.6, line=0.70,
        cabin=dict(base=(1.28, 1.62, 4.02, 4.36), roof=(2.08, 2.20, 3.34, 3.60), wbase=(0.840, 0.805), wroof=(0.610, 0.585), lid=0.062, bow=0.032, panes=[(0.075, 0.475), (0.50, 0.835)], black=[(0.475, 0.50)], cowl=0.03, shelf=0.01, arc=[(0, -0.050), (0.35, 0.0), (0.65, -0.006), (1, -0.075)], back=0.90),
        crown=(0.055, 0.030),
        doors=([(1.50, -0.10), (2.62, 0.02), (3.70, 0.16)], [(2.42, 0.86), (3.50, 0.875)]),
        face=dict(lamp=((0.605, 0.655), (0.675, 0.775)), span=(0.55, 1.0), wrap=0.16, grille=(0.40, 0.625), grille_w=0.50),
    ),
)



SPECS["hatch"] = dict(
    L=4.36, W=1.79, H=1.455, front=0.895, wb=2.65, r=0.325,
    nose=[(0.18, 0.08), (0.32, 0.03), (0.46, 0.0), (0.62, 0.006), (0.72, 0.045), (0.82, 0.16), (1.1, 0.6)],
    tail=[(0.25, 0.09), (0.38, 0.02), (0.55, 0.0), (0.75, 0.025), (0.95, 0.055), (1.06, 0.085), (1.3, 0.2)],
    top=[(0, 0.755), (0.18, 0.825), (0.6, 0.915), (1.25, 0.985), (2.2, 1.000), (3.3, 1.030), (4.0, 1.065), (4.36, 1.070)],
    nf=2.6, nr=3.2, line=0.70,
    cabin=dict(base=(1.12, 1.46, 3.93, 4.24), roof=(1.94, 2.06, 3.62, 3.98), wbase=(0.820, 0.770), wroof=(0.600, 0.560), lid=0.062, bow=0.032, panes=[(0.07, 0.45), (0.475, 0.80)], black=[(0.45, 0.475)], cowl=0.03, arc=[(0, -0.045), (0.3, 0.0), (0.6, -0.006), (1, -0.060)], back=0.88),
    crown=(0.055, 0.012), doors=([(1.40, -0.10), (2.52, 0.02), (3.40, 0.20)], [(2.32, 0.87), (3.24, 0.89)]), mirror=(1.76, 1.065, 0.95), fin=3.70,
    face=dict(lamp=((0.625, 0.680), (0.695, 0.800)), span=(0.52, 1.0), wrap=0.15, grille=(0.36, 0.56), grille_w=0.55),
    back=dict(lamp=((0.80, 0.78), (0.92, 0.985)), span=(0.52, 1.0), plate=0.56),
)
SPECS["crossover"] = dict(
    L=4.63, W=1.865, H=1.685, front=0.925, wb=2.69, r=0.362, sill=0.245, belt=1.14, clad=(2,), roll=0.065, flare=0.022,
    under=[0.26, 0.24, 0.245, 0.245, 0.30, 0.32],
    nose=[(0.24, 0.09), (0.40, 0.025), (0.56, 0.0), (0.78, 0.004), (0.90, 0.045), (1.0, 0.16), (1.3, 0.6)],
    tail=[(0.30, 0.10), (0.46, 0.02), (0.62, 0.0), (0.86, 0.03), (1.10, 0.075), (1.25, 0.12), (1.5, 0.3)],
    side=[(0.15, 0.930), (0.24, 0.965), (0.36, 0.985), (0.52, 1.0), (0.68, 0.994), (0.80, 0.985), (0.95, 0.980)],
    top=[(0, 0.920), (0.20, 1.000), (0.6, 1.065), (1.35, 1.125), (2.2, 1.140), (3.4, 1.175), (4.2, 1.215), (4.63, 1.225)],
    nf=2.7, nr=3.4, line=0.86,
    cabin=dict(base=(1.24, 1.56, 4.12, 4.50), roof=(1.94, 2.08, 3.92, 4.24), wbase=(0.850, 0.815), wroof=(0.650, 0.615), lid=0.066, bow=0.032, panes=[(0.06, 0.40), (0.42, 0.72), (0.745, 0.885)], black=[(0.40, 0.42), (0.72, 0.745)], cowl=0.03, arc=[(0, -0.045), (0.3, 0.0), (0.7, -0.008), (1, -0.050)], back=0.88),
    crown=(0.060, 0.012), doors=([(1.48, -0.10), (2.62, 0.02), (3.62, 0.16)], [(2.42, 1.01), (3.44, 1.03)]), mirror=(1.86, 1.225, 0.985), fin=3.85, rail=0.60,
    face=dict(lamp=((0.795, 0.845), (0.865, 0.955)), span=(0.56, 1.0), wrap=0.15, grille=(0.52, 0.845), grille_w=0.50, intake=(0.29, 0.44), bars=5),
    back=dict(lamp=((0.92, 0.88), (1.045, 1.10)), span=(0.56, 1.0), plate=0.80),
)
SPECS["suv"] = dict(
    L=5.35, W=2.045, H=1.925, front=0.975, wb=3.07, r=0.405, sill=0.29, belt=1.24, roll=0.075, flare=0.020, tyre=0.275,
    under=[0.31, 0.28, 0.29, 0.29, 0.36, 0.38],
    nose=[(0.28, 0.08), (0.44, 0.02), (0.62, 0.0), (0.98, 0.004), (1.08, 0.040), (1.16, 0.14), (1.4, 0.6)],
    tail=[(0.36, 0.09), (0.50, 0.01), (0.66, 0.0), (0.90, 0.045), (1.24, 0.065), (1.5, 0.10)],
    top=[(0, 1.040), (0.18, 1.120), (0.6, 1.180), (1.5, 1.235), (2.4, 1.245), (4.4, 1.260), (5.35, 1.262)],
    nf=3.6, nr=5.0, line=0.92, taper=(0.030, 0.018),
    cabin=dict(base=(1.42, 1.74, 5.00, 5.24), roof=(2.02, 2.14, 4.88, 5.10), wbase=(0.930, 0.915), wroof=(0.755, 0.740), lid=0.066, bow=0.026, panes=[(0.045, 0.300), (0.318, 0.585), (0.615, 0.930)], black=[(0.30, 0.318), (0.585, 0.615)], cowl=0.03, arc=[(0, -0.040), (0.25, 0.0), (0.7, -0.002), (1, -0.030)], back=0.90),
    crown=(0.050, 0.008), doors=([(1.62, -0.06), (2.72, 0.0), (3.80, 0.06)], [(2.54, 1.10), (3.62, 1.10)]), mirror=(2.05, 1.345, 1.095), fin=4.6, rail=0.70,
    face=dict(lamp=((0.875, 0.885), (1.010, 1.050)), span=(0.62, 1.0), wrap=0.10, grille=(0.60, 1.020), grille_w=0.60, grille_rise=0.0, intake=(0.34, 0.50), bars=3, bar=dict(color=(150, 152, 154), mat=PAINT), trim=True),
    back=dict(lamp=((0.86, 0.86), (1.20, 1.20)), span=(0.80, 1.0), wrap=0.12, plate=0.92),
)
SPECS["minivan"] = dict(
    L=5.17, W=1.99, H=1.765, front=0.985, wb=3.06, r=0.355, sill=0.22, belt=1.10, roll=0.065,
    nose=[(0.20, 0.08), (0.34, 0.03), (0.50, 0.0), (0.70, 0.010), (0.82, 0.060), (0.94, 0.20), (1.2, 0.6)],
    tail=[(0.28, 0.09), (0.42, 0.01), (0.60, 0.0), (0.85, 0.035), (1.12, 0.060), (1.4, 0.10)],
    top=[(0, 0.860), (0.18, 0.930), (0.6, 1.020), (1.3, 1.085), (2.4, 1.100), (4.4, 1.120), (5.17, 1.125)],
    nf=2.6, nr=4.2, line=0.80,
    cabin=dict(base=(1.02, 1.46, 4.76, 5.04), roof=(1.98, 2.14, 4.64, 4.90), wbase=(0.905, 0.885), wroof=(0.715, 0.700), lid=0.066, bow=0.030, panes=[(0.075, 0.335), (0.352, 0.660), (0.680, 0.925)], black=[(0.335, 0.352), (0.66, 0.68)], cowl=0.03, arc=[(0, -0.050), (0.25, 0.0), (0.7, -0.002), (1, -0.040)], back=0.90),
    crown=(0.050, 0.008), doors=([(1.56, -0.12), (2.66, 0.0), (3.86, 0.04)], [(2.46, 0.96), (2.86, 0.96)]), mirror=(1.86, 1.190, 1.055), fin=4.3,
    face=dict(lamp=((0.700, 0.740), (0.775, 0.890)), span=(0.52, 1.0), wrap=0.16, grille=(0.42, 0.660), grille_w=0.50),
    back=dict(lamp=((0.80, 0.80), (1.075, 1.075)), span=(0.74, 1.0), wrap=0.12, plate=0.86),
)
SPECS["pickup"] = dict(
    L=5.89, W=2.03, H=1.955, front=0.955, wb=3.69, r=0.412, sill=0.36, belt=1.26, roll=0.070, flare=0.030, tyre=0.275, arch=0.485,
    under=[0.33, 0.30, 0.36, 0.38, 0.46, 0.48],
    nose=[(0.30, 0.05), (0.42, 0.0), (0.62, 0.0), (0.66, 0.030), (1.02, 0.036), (1.12, 0.065), (1.20, 0.16), (1.5, 0.6)],
    tail=[(0.44, 0.02), (0.56, 0.0), (0.68, 0.0), (0.72, 0.085), (1.20, 0.090), (1.5, 0.095)],
    top=[(0, 1.075), (0.16, 1.150), (0.6, 1.205), (1.5, 1.255), (2.4, 1.265), (3.9, 1.275), (4.25, 1.300), (5.89, 1.310)],
    nf=4.2, nr=8.0, line=0.95, taper=(0.022, 0.010),
    cabin=dict(base=(1.44, 1.72, 4.02, 4.12), roof=(2.00, 2.10, 3.82, 3.90), wbase=(0.915, 0.900), wroof=(0.745, 0.735), lid=0.066, bow=0.024, panes=[(0.055, 0.485), (0.51, 0.905)], black=[(0.485, 0.51)], cowl=0.03, arc=[(0, -0.040), (0.3, 0.0), (0.7, -0.002), (1, -0.028)], back=0.80, nr=8.0),
    crown=(0.045, 0.0), doors=([(1.62, -0.05), (2.82, 0.0), (3.98, 0.02), (4.20, 0.0)], [(2.62, 1.12), (3.78, 1.12)]), mirror=(2.02, 1.385, 1.125), bed=(4.22, 5.78), fin=3.4,
    face=dict(lamp=((0.850, 0.850), (1.055, 1.060)), span=(0.70, 1.0), wrap=0.06, grille=(0.72, 1.060), grille_w=0.70, grille_rise=0.0, intake=(0.36, 0.44), bars=3, bar=dict(color=(140, 142, 145), mat=PAINT), trim=True, chrome=True),
    back=dict(lamp=((0.86, 0.86), (1.24, 1.24)), span=(0.86, 1.0), wrap=0.05, plate=0.60, chrome=True),
)
SPECS["worktruck"] = dict(
    SPECS["pickup"], L=5.80, wb=3.58, front=0.95, H=1.90, r=0.400, arch=0.468, flare=0.022,
    top=[(0, 1.030), (0.16, 1.105), (0.6, 1.165), (1.5, 1.225), (2.4, 1.235), (3.10, 1.245), (3.3, 1.275), (5.80, 1.285)],
    cabin=dict(base=(1.42, 1.70, 2.98, 3.08), roof=(1.98, 2.08, 2.80, 2.88), wbase=(0.915, 0.905), wroof=(0.750, 0.745), lid=0.066, bow=0.024, panes=[(0.09, 0.86)], cowl=0.03, arc=[(0, -0.030), (0.4, 0.0), (1, -0.020)], back=0.80, nr=8.0),
    doors=([(1.60, -0.05), (2.94, 0.02), (3.16, 0.0)], [(2.72, 1.09)]), mirror=(2.00, 1.355, 1.125), bed=(3.18, 5.69), fin=None,
    face=dict(lamp=((0.840, 0.840), (1.015, 1.015)), span=(0.72, 1.0), wrap=0.05, grille=(0.70, 1.015), grille_w=0.72, grille_rise=0.0, intake=(0.36, 0.44), bars=2, bar=dict(color=(60, 61, 63), mat=PAINT), chrome=True),
)
SPECS["van"] = dict(
    L=5.98, W=2.06, H=2.735, front=1.02, wb=3.75, r=0.352, sill=0.24, belt=1.30, roll=0.040, flare=0.010, tyre=0.235, taper=(0.050, 0.012),
    under=[0.24, 0.22, 0.24, 0.24, 0.36, 0.40],
    nose=[(0.20, 0.06), (0.34, 0.01), (0.50, 0.0), (0.80, 0.030), (1.00, 0.100), (1.10, 0.20), (1.4, 0.6)],
    tail=[(0.36, 0.05), (0.42, 0.0), (0.56, 0.0), (0.60, 0.075), (1.30, 0.080), (3.0, 0.085)],
    top=[(0, 0.985), (0.18, 1.060), (0.5, 1.160), (0.95, 1.270), (1.8, 1.300), (5.98, 1.300)],
    nf=2.7, nr=9.0, line=0.95,
    cabin=dict(base=(0.70, 1.06, 5.86, 5.895), roof=(1.66, 1.80, 5.80, 5.85), wbase=(0.985, 0.985), wroof=(0.845, 0.845), lid=0.075, bow=0.030, panes=[(0.045, 0.235)], glasstop=0.52, cowl=0.03, arc=[(0, -0.080), (0.10, -0.01), (0.2, 0.0), (1, -0.005)], backlight=False, nr=9.0),
    crown=(0.045, 0.0), doors=([(1.30, -0.12), (2.34, 0.0), (3.62, 0.0)], [(2.14, 1.06)]), mirror=(1.62, 1.50, 1.10), fin=None,
    face=dict(lamp=((0.780, 0.830), (0.930, 1.060)), span=(0.62, 1.0), wrap=0.12, grille=(0.50, 0.860), grille_w=0.56, intake=(0.27, 0.40), bars=4),
    back=dict(lamp=((0.90, 0.90), (1.28, 1.28)), span=(0.90, 1.0), wrap=0.03, plate=0.78),
)


def face(c, kind="sedan"):
    """Lamps, grille and number plate."""
    near = c.lod == NEAR
    F = lambda a, b, n: c.across(a, b, n, "F")
    if c.lod == FAR:
        return
    s = c.s
    f = s.get("face", {})
    # Head lamps: a dark shell behind clear plastic, two projectors and a strip for daytime
    lo, hi = f.get("lamp", ((0.605, 0.640), (0.680, 0.765)))
    a0, a1 = f.get("span", (0.60, 1.0))
    n = 9 if near else 3
    line = F(a0, a1 - 0.004, n)
    if near:
        z1, w = c.z0 + c.cf, f.get("wrap", 0.20)
        line += [("F", 0.9994), ("S", z1 + 0.012), ("S", z1 + w * 0.5), ("S", z1 + w)]
    q = np.linspace(0, 1, len(line))
    low, high = lo[0] + (lo[1] - lo[0]) * q, hi[0] + (hi[1] - hi[0]) * q
    if near:
        high[-1] = low[-1] + 0.012
    c.band(line, low, high, rows=5 if near else 2, off=0.004, look=SHROUD)
    m = max(len(line) - (7 if near else 1), 2)
    strip = line[1:m] if near else line
    g = np.linspace(0, 1, len(strip))
    # The light itself: bright cells low in the shell
    l2, h2 = low[1:m] if near else low, high[1:m] if near else high
    c.band(strip, l2 + (h2 - l2) * 0.16, l2 + (h2 - l2) * 0.62, rows=3 if near else 2, off=0.009, look=lamp(WHITE, 9.0, HEAD))
    if near:
        c.band(line[1:-1], low[1:-1] + (high[1:-1] - low[1:-1]) * 0.74, low[1:-1] + (high[1:-1] - low[1:-1]) * 0.86, rows=2, off=0.010, look=lamp(WHITE, 2.2, HEAD))
        c.band(line[-5:], low[-5:] + 0.010, low[-5:] + (high[-5:] - low[-5:]) * 0.5, rows=2, off=0.008, looks=(lamp(AMBER, 2.4, TURN_RIGHT), lamp(AMBER, 2.4, TURN_LEFT)))
    # Grille and lower intake
    g0, g1 = f.get("grille", (0.42, 0.635))
    w = f.get("grille_w", 0.52)
    line = F(0, w, 7 if near else 3)
    c.band(line, np.linspace(g0, g0 + f.get("grille_rise", 0.05), len(line)), g1, rows=2 if not near else 5, off=0.003, look=GLOSS)
    if near:
        for y in np.linspace(g0 + 0.05, g1 - 0.03, f.get("bars", 4)):
            c.band(F(0, w * 0.96, 6), y, y + 0.010, rows=2, off=0.010, look=f.get("bar", dict(color=(70, 72, 74), mat=PAINT)))
        if f.get("trim"):
            c.band(F(0, w * 1.04, 7), g1 - 0.004, g1 + 0.018, rows=2, off=0.012, look=CHROME)
    i0, i1 = f.get("intake", (0.225, 0.345))
    line = F(0, 0.78, 8 if near else 3)
    c.band(line, i0, np.linspace(i1, i1 - 0.03, len(line)), rows=3 if near else 2, off=0.003, look=PLASTIC)
    if near:
        c.band(F(0.84, 0.95, 4), i0 + 0.05, i1 + 0.02, rows=3, off=0.004, look=GLOSS)
    if f.get("chrome"):  # the steel bumper of a pickup
        c.band(F(0, 0.985, 9 if near else 3), 0.45, 0.64, rows=4 if near else 2, off=0.012, look=CHROME if near else dict(color=(120, 122, 124), mat=PAINT))


def rear(c):
    if c.lod == FAR:
        return
    near = c.lod == NEAR
    f = c.s.get("back", {})
    lo, hi = f.get("lamp", ((0.770, 0.745), (0.875, 0.905)))
    a0, a1 = f.get("span", (0.50, 1.0))
    n = 8 if near else 3
    line = c.across(a0, a1 - 0.004, n, "R")
    z1 = -c.z0 - c.cr
    if near:
        w = f.get("wrap", 0.17)
        line += [("R", 0.9994), ("S", z1 - 0.012), ("S", z1 - w * 0.5), ("S", z1 - w)]
    q = np.linspace(0, 1, len(line))
    low, high = lo[0] + (lo[1] - lo[0]) * q, hi[0] + (hi[1] - hi[0]) * q
    if near:
        low[-1] = high[-1] - 0.02
    c.band(line, low, high, rows=4 if near else 2, off=0.004, look=RUBY)
    d = high - low
    if near:
        c.band(line[:-1], (low + d * 0.62)[:-1], (low + d * 0.90)[:-1], rows=2, off=0.008, look=lamp(RED, 0.42, TAIL))
        c.band(line[3:-2], (low + d * 0.12)[3:-2], (low + d * 0.54)[3:-2], rows=2, off=0.008, look=lamp(RED, 3.4, BRAKE))
        c.band(line[1:4], (low + d * 0.12)[1:4], (low + d * 0.54)[1:4], rows=2, off=0.008, looks=(lamp(f.get("turn", AMBER), 2.2, TURN_RIGHT), lamp(f.get("turn", AMBER), 2.2, TURN_LEFT)))
    else:
        c.band(line, low + d * 0.1, low + d * 0.9, rows=2, off=0.010, look=lamp(RED, 1.6, BRAKE))
    if near:
        # Bumper: dark lower part, reflectors, exhaust
        u = c.s.get("under", [0.21, 0, 0, 0, 0, 0.29])[5]
        c.band(c.across(0, 0.80, 8, "R"), u - 0.01, u + 0.10, rows=3, off=0.003, look=PLASTIC)
        if not f.get("chrome"):
            c.band(c.across(0.84, 0.95, 3, "R"), u + 0.18, u + 0.205, rows=2, off=0.004, look=dict(color=(90, 6, 6), mat=PAINT))
        else:
            c.band(c.across(0, 0.985, 9, "R"), u + 0.03, 0.70, rows=4, off=0.010, look=CHROME)
    y = f.get("plate", 0.66)
    c.band(c.across(0, 0.23, 3, "R"), y - 0.10, y + 0.10, rows=2, off=0.002, look=GLOSS if near else BODY)
    c.plate(y)


def doors(c, cuts, handles, line_y=0.0):
    """Gaps between the doors, handles."""
    if c.lod != NEAR:
        return
    for d, lean in cuts:
        z = c.z0 + d
        top = float(c.top(z)) - 0.012
        ys = np.linspace(max(c.sill + 0.05, float(c.low(np.array(z))) + 0.02), top, 9)
        c.seam([(z + lean * (y - 0.6), y) for y in ys])
    for d, y in handles:
        z = c.z0 + d
        x = float(c.half(np.array(z), np.array(y)))
        for m in (1, -1):
            c.b.box((m * (x + 0.012), y, z), (0.022, 0.030, 0.19), **BODY)
            c.b.box((m * (x + 0.001), y - 0.004, z), (0.012, 0.050, 0.21), color=(20, 20, 21), mat=PAINT)


def wipers(c):
    if c.lod != NEAR:
        return
    for x0, x1 in ((-0.62, -0.05), (0.02, 0.60)):
        p = [c.wall("F", abs(x) / c.s["cabin"]["wbase"][0], 0.05 + 0.05 * k) * np.array([np.sign(x) or 1, 1, 1]) + np.array([0, 0.012, -0.014]) for k, x in enumerate((x0, x1))]
        c.b.beam(p[0], p[1], 0.016, 0.012, color=(12, 12, 13), mat=PAINT)


def fin(c, d):
    if c.lod == NEAR:
        z = c.z0 + d
        y = c.H - 0.012
        c.b.flat([(-0.022, y, z), (0.022, y, z), (0, y + 0.062, z + 0.12), (0.012, y, z + 0.15), (-0.012, y, z + 0.15)], [(0, 2, 1), (1, 2, 3), (0, 4, 2), (3, 2, 4)], **BODY)


def third_lamp(c, v=0.955):
    """High brake lamp behind the rear window."""
    if c.lod == NEAR:
        a = [c.wall("R", x, 0.90) * np.array([m, 1, 1]) + np.array([0, 0.004, 0.012]) for m, x in ((-1, 0.22), (1, 0.22))]
        c.b.beam(a[0], a[1], 0.020, 0.012, up=(0, 0, 1), **lamp(RED, 3.0, BRAKE))


def car(name, lod, wheels="five", rim=(150, 152, 154), **over):
    title = over.pop("name_", name)
    s = dict(SPECS[name], **over)
    c = Car(f"{title}.{lod}", lod, **s)
    c.shell()
    # Bonnet ends under the windscreen, boot lid begins at the rear window
    D = c.rim_[:, 2] - c.z0
    st = c.st
    front = [i for i, (k, v) in enumerate(st) if D[i] < s["cabin"]["base"][1] + 0.12 and k != "R"]
    back = [i for i, (k, v) in enumerate(st) if D[i] > s["cabin"]["base"][2] - 0.12 and k != "F"]
    h0, h1 = s["crown"]
    ramp = lambda z: h0 * np.clip((z - c.z0) / 0.45, 0, 1) ** 0.6
    c.cap(0, front[-1] + 1, ramp, lines=s.get("folds", [(0.42, 0.60, 0.010)]))
    drop = lambda z: h1 * np.clip((-c.z0 - z) / 0.25, 0, 1) ** 0.6
    if s.get("bed"):
        c.bed(*s["bed"])
    elif s["cabin"]["base"][3] < s["L"] - 0.09:
        c.cap(back[0], len(st), drop)
    c.glasshouse()
    face(c)
    rear(c)
    c.floor()
    c.wheels(s.get("style", wheels), s.get("metal", rim), s.get("tyre", 0.225), s.get("rim"))
    c.mirrors(s.get("mirror", (1.92, 1.055, s["W"] / 2 + 0.055)))
    wipers(c)
    third_lamp(c)
    if s.get("doors"):
        doors(c, *s["doors"])
    if s.get("fin", 3.55):
        fin(c, s.get("fin", 3.55))
    if s.get("rail") and lod == NEAR:  # roof rails
        z0, z1 = c.z0 + s["cabin"]["roof"][1] + 0.05, c.z0 + s["cabin"]["roof"][2] - 0.05
        for m in (1, -1):
            c.b.tube([(m * s["rail"], c.H - 0.055, z0), (m * s["rail"], c.H + 0.012, z0 + 0.12), (m * s["rail"], c.H + 0.014, z1 - 0.12), (m * s["rail"], c.H - 0.055, z1)], 0.016, sides=5, color=(24, 24, 25), mat=PAINT)
    return c.finish(), c
