"""President's Island from the old public terminal to the cement docks: tank farms, fertilizer sheds, grain elevators and their landings.

Positions were read from the aerial pictures of 10 June 2025 (USGS NAIP), heights from the 2017 laser survey of the city, the
use of each dock from the port series of the Corps of Engineers and the port's own list of companies. How the machinery is put
together inside those outlines is a reconstruction.
"""
import json
from pathlib import Path

import numpy as np
import shapely

from kit import CONC, GALV, OLD_ALU, ROOF, RUST, STEEL, WHITE, Works, boxes, level, quads, shell, tubes
from quay import RIVER, P, bins, block, bridge, cell, chutes, dolphins, float_, lattice, leg, silos, spout, truss, way

TANKS = json.loads((Path(__file__).with_name("tanks.json")).read_text())
DOCK = (150, 158, 156)


def paint(rgb, k=0.9):
    """Roof colour in the aerial picture as paint; the picture is bright and a little blue."""
    r, g, b = rgb
    return tuple(int(np.clip(v * k, 0, 226)) for v in (r * 1.01, g, b * 0.97))


def farm(w, box, guess=12.4, lamps=1, skip=()):
    """The tanks of tanks.json inside a box (west, south, east, north). guess: wall of those the laser survey does not know."""
    e0, n0, e1, n1 = box
    out = []
    for e, n, r, wall, rise, rgb in TANKS:
        if e0 < e < e1 and n0 < n < n1 and not any(np.hypot(e - a, n - b) < 3 for a, b in skip):
            c = paint(rgb)
            w.tank(e, n, r, wall or guess, "cone", rise=max(rise, r * 0.05), color=c, top_color=c, lamps=lamps if r > 6 else 0)
            out.append((e, n, r))
    return out


def pipeway(w, line, k=5, r=0.11, h=0.7, color=None, sleepers=6.0):
    """Pipes on low sleepers."""
    q = np.asarray(line, float)
    c = color or OLD_ALU
    for a, b in zip(q, q[1:]):
        L = float(np.linalg.norm(b - a))
        o = np.array([b[1] - a[1], a[0] - b[0]]) / L
        m = max(1, int(L / 30))
        t = np.linspace(0, 1, m + 1)[:, None]
        s = a + (b - a) * t
        for i in range(k):
            x = s + o * (i - (k - 1) / 2) * 0.42
            y = level(x[:, 0], x[:, 1]) + h
            tubes(w.b, w.p(x[:-1, 0], x[:-1, 1], y[:-1]), w.p(x[1:, 0], x[1:, 1], y[1:]), r * (1.5 if i % 3 == 0 else 1), sides=5, color=c, mat=2)
        t = np.arange(0.5, L / sleepers)[:, None] * sleepers / L
        s = a + (b - a) * t
        d = (b - a) / L
        boxes(w.m, w.p(*s.T, level(s[:, 0], s[:, 1]) + h / 2 - 0.1), (0.25, h, k * 0.42 + 0.4), heading=np.arctan2(d[0], d[1]) + np.pi / 2, color=CONC, mat=11)


def jetty(w, a, c, wide=2.0, y0=None, y1=None, pipes=3, feet=None, bents=16.0):
    """Walkway with pipes from the bank to a landing."""
    a, c = np.array([*a, y0 if y0 is not None else float(level(*a)) + 1.0]), np.array([*c, y1 if y1 is not None else RIVER + 6.5])
    bridge(w, a, c, wide, 1.7, bents=bents, lamps=22.0, feet=feet)
    d = (c - a) / np.linalg.norm(c - a)
    o = np.array([d[1], -d[0], 0])
    A = np.array([a + o * ((i - (pipes - 1) / 2) * 0.45) + (0, 0, 0.3) for i in range(pipes)])
    tubes(w.b, P(w, A), P(w, A + (c - a)), 0.13, sides=6, color=OLD_ALU)


def arms(w, e, n, y, heading, k=2):
    """Hose crane and loading arms on a tank barge landing."""
    d, o = way(heading)
    for i in range(k):
        q = np.array([e, n]) + d * (i - (k - 1) / 2) * 4.5
        tubes(w.b, w.p(*q, y), w.p(*q, y + 6.5), 0.17, sides=6, color=STEEL, mat=1)
        tubes(w.b, w.p(*q, y + 6.3), w.p(*(q + o * 5.5), y + 8.2), 0.12, sides=6, color=STEEL, mat=1)
        tubes(w.b, w.p(*(q + o * 5.5), y + 8.2), w.p(*(q + o * 6.0), y + 3.0), 0.1, sides=6, color=(40, 38, 36), mat=1)


def platform(w, e, n, length, width, heading, y, color=CONC, legs=True):
    """Fixed pier head on piles."""
    ring = w.rect(e, n, length, width, heading)
    w.b.prism(shapely.Polygon(w.here(ring)), y - 0.6, y, color=color, mat=11)
    if legs:
        d, o = way(heading)
        q = np.array([np.array([e, n]) + d * a * (length / 2 - 0.8) + o * b * (width / 2 - 0.6) for a in np.linspace(-1, 1, max(2, int(length / 5))) for b in (-1, 1)])
        tubes(w.b, w.p(*q.T, -8), w.p(*q.T, y - 0.5), 0.35, sides=7, color=(96, 84, 74), mat=1)
    w.rails([(*q, y) for q in ring + ring[:1]], mid=False)


def east():
    """Mouth of the lake to the fertilizer docks."""
    w = Works("industry.island.east", -3380, -4930, mid=None, fine=600)
    # What is left of the public terminal's wharf of 1953: the stub, the curved rail trestle and rows of bare piles.
    platform(w, -2643, -4794, 34, 27, 1.25, float(level(-2652, -4778)) + 0.4, color=(150, 146, 136))
    a = np.array([(-2624, -4792), (-2612, -4789), (-2598, -4783), (-2584, -4774), (-2571, -4762), (-2560, -4748), (-2552, -4733), (-2546, -4716)], float)
    y = float(level(-2652, -4778)) + 0.2
    for p, q in zip(a, a[1:]):
        truss(w, (*p, y - 1.4), (*q, y - 1.4), 3.0, 1.3, color=(92, 84, 78))
        m = (p + q) / 2
        d = (q - p) / np.linalg.norm(q - p)
        o = np.array([d[1], -d[0]])
        g = float(level(*m)) - 2
        tubes(w.b, P(w, [(*(m + o * s * 2.4), g) for s in (-1, 0, 1)]), P(w, [(*(m + o * s * 1.4), y - 1.4) for s in (-1, 0, 1)]), 0.2, sides=6, color=(74, 62, 54), mat=1)
        boxes(w.b, w.p(*m, y + 0.05), (3.2, 0.22, float(np.linalg.norm(q - p)) + 0.3), heading=np.arctan2(d[0], d[1]), color=(88, 76, 66))
    E = np.array([-2930, -2907, -2890, -2822, -2803, -2788, -2772, -2755, -2735, -2570, -2587])
    N = np.array([-4897, -4890, -4884, -4864, -4858, -4853, -4847, -4841, -4835, -4783, -4794])
    dolphins(w, E, N, 12.6)
    shell(w.b, w.p(-2882, -4877, 0), [(4.6, -8), (4.6, 12.4), (0.02, 12.6)], 18, color=(120, 96, 78), mat=11, smooth=False)
    # Mid-South Milling and its three bins.
    for e, n in ((-2768, -4737), (-2754, -4731), (-2754, -4745)):
        w.tank(e, n, 7.6, 17.5, "cone", rise=3.6, color=(196, 200, 200), top_color=(204, 208, 206), stair=False, girder=False)
    w.hall([(-2692, -4716), (-2673, -4709), (-2656, -4759), (-2676, -4771)], 8.2, wall=(214, 214, 206), roof=(208, 210, 206), pitch=2.4, doors=2)
    # ADM's river terminal and the asphalt works beside it.
    farm(w, (-3220, -4840, -3100, -4700))
    farm(w, (-3365, -4860, -3265, -4715))
    pipeway(w, [(-3160, -4700), (-3160, -4842)], 6)
    pipeway(w, [(-3232, -4778), (-3160, -4778), (-3134, -4786)], 4)
    pipeway(w, [(-3280, -4724), (-3284, -4820), (-3240, -4852)], 5)
    pipeway(w, [(-3336, -4826), (-3284, -4820)], 4)
    w.hall([(-3254, -4776), (-3241, -4772), (-3238, -4797), (-3251, -4800)], 5.2, wall=(196, 198, 194), roof=ROOF, pitch=0.8)
    w.heater(-3276, -4842, -3268, -4832, 7.5, stack=(1.0, 17.0))
    jetty(w, (-3160, -4845), (-3114, -4944), pipes=4, feet=5)
    platform(w, -3112, -4950, 16, 8, 1.32, 14.2)
    lattice(w, -3113, -4951, 4.5, 4.5, 14.2, 24.5, 0.3, step=3.4, color=(156, 160, 158))
    arms(w, -3110, -4953, 14.2, 1.32 + np.pi / 2 - np.pi / 2, 2)
    float_(w, (-3104, -4956), (-3060, -4944), 9.5, color=RUST, house=(-14, 7, 4.5, 2.7, (196, 194, 184)))
    jetty(w, (-3240, -4853), (-3213, -4950), pipes=3, feet=5)
    platform(w, -3211, -4956, 13, 7, 1.3, 14.2)
    arms(w, -3209, -4959, 14.2, 1.3, 1)
    dolphins(w, np.array([-3076, -3135, -3157, -3174, -3205, -3265]), np.array([-4937, -4960, -4967, -4962, -4970, -4998]), 12.4)
    # Fertilizer: two sheds with a belt along the ridge, five white tanks and one great cold tank for ammonia.
    farm(w, (-3560, -4900, -3480, -4800))
    long = [(-3624, -4896), (-3600, -4880), (-3538, -4957), (-3563, -4976)]
    w.hall(long, 6.6, wall=(178, 176, 166), roof=(112, 118, 122), pitch=10.2, mat=11)
    w.hall([(-3516, -4920), (-3435, -4866), (-3412, -4902), (-3494, -4953)], 6.4, wall=(182, 178, 168), roof=(120, 126, 130), pitch=9.6, mat=11)
    w.hall([(-3665, -4836), (-3645, -4824), (-3607, -4880), (-3627, -4893)], 7.0, wall=(196, 194, 184), roof=(196, 196, 188), pitch=1.6, doors=3)
    w.hall([(-3664, -4917), (-3658, -4912), (-3633, -4941), (-3639, -4946)], 5.0, roof=(120, 126, 130), pitch=1.0)
    top = float(level(-3527, -4952))
    lattice(w, -3527, -4953, 5.6, 5.6, top, top + 21.5, 0.75, step=4.3, color=(140, 146, 146))
    bridge(w, (-3527, -4953, top + 18.6), (-3611, -4888, top + 18.2), 2.6, 2.4, skin=(150, 156, 156), bents=34, lamps=40)
    bridge(w, (-3527, -4953, top + 18.0), (-3503, -4936, top + 17.4), 2.4, 2.2, skin=(150, 156, 156), bents=60, lamps=0)
    bridge(w, (-3503, -4936, top + 17.4), (-3426, -4886, top + 17.0), 2.2, 1.8, bents=200, lamps=40)
    bridge(w, (-3458, -4968, top + 6), (-3527, -4953, top + 19), 2.4, 2.2, skin=(148, 154, 154), bents=20)
    bridge(w, (-3403, -5012, 17), (-3458, -4968, top + 6), 2.4, 2.2, skin=(148, 154, 154), bents=20)
    bridge(w, (-3388, -5056, 13), (-3403, -5012, 17), 2.4, 2.2, bents=24, feet=3)
    bridge(w, (-3487, -5112, 12), (-3545, -4975, top + 9), 2.2, 2.2, skin=(148, 154, 154), bents=22)
    bridge(w, (-3545, -4975, top + 9), (-3530, -4956, top + 13), 2.2, 2.2, skin=(148, 154, 154), bents=22, lamps=0)
    for (a, c), h in (((( -3422, -5100), (-3364, -5051)), 0), (((-3508, -5146), (-3452, -5103)), 1)):
        m, d, o, hd, y = float_(w, a, c, 11.5, color=(150, 134, 122), house=(18 if h else -20, 8, 5, 2.8, (206, 204, 194)), lamps=3)
        lattice(w, *(m + d * (2 if h else -2) - o * 2), 4.2, 4.2, y, y + 9.5, hd, step=3.2, color=(170, 160, 60))
        quads(w.b, [[w.p(*(m + d * i + o * j), y + (4.4 if abs(k) else 2.0)) for i, j, k in ((-9, -4, 1), (-3, -4, 1), (-3, 3, 1), (-9, 3, 1))]], color=(92, 88, 82), both=True)
        shell(w.b, w.p(*(m - d * 6 - o * 0.5), 0), [(0.7, y + 1.2), (3.4, y + 4.4)], 4, color=(120, 116, 108), mat=1, smooth=False)
    w.tank(-3608.4, -5024, 18.8, 19.4, "cone", rise=4.6, color=WHITE, stair=1.2)
    w.tank(-3625, -4979, 9.0, 14.8, "cone", rise=0.8, color=WHITE)
    w.tank(-3618.7, -5066.2, 10.0, 12.6, "cone", rise=0.6, color=WHITE)
    w.drums(np.array([-3625.6, -3622.1]), np.array([-4996.9, -5001.3]), 28, 1.7, 52, 2.4, color=WHITE)
    w.drums(np.array([-3632.7, -3628.8, -3624.8]), np.array([-5051.9, -5050.3, -5047.9]), 16.5, 1.7, 145, 2.4, color=WHITE)
    jetty(w, (-3588, -5046), (-3507, -5142), pipes=3, feet=4)
    platform(w, -3505, -5145, 9, 6, 0.9, 13.6)
    # Trillogist: a small terminal for dark oils.
    steel, dark = ((176, 180, 180), (186, 190, 190)), ((84, 88, 92), (98, 102, 106))
    for e, n, r, h in ((-3651.4, -5091.9, 7.4, 14.6), (-3665.2, -5102.2, 7.3, 14.6), (-3681.5, -5114.4, 7.3, 13), (-3698.5, -5105.4, 5.0, 12), (-3745.2, -5015.1, 3.2, 9), (-3747.5, -5023.8, 3.2, 9),
                       (-3737.3, -5024.6, 3.0, 8), (-3755.5, -5041.7, 3.5, 10), (-3746.0, -5055.5, 4.0, 11), (-3737.6, -5066.6, 4.2, 11), (-3728.2, -5078.9, 4.2, 11), (-3700.0, -5084.3, 4.0, 11),
                       (-3686.6, -5085.3, 2.0, 8), (-3709.5, -5091.1, 4.0, 11), (-3692.1, -5094.3, 4.0, 11), (-3677.9, -5090.3, 4.0, 11), (-3668.7, -5083.7, 4.0, 11), (-3658.4, -5076.9, 4.2, 11), (-3686.3, -5100.1, 2.4, 8)):
        k = dark if n in (-5015.1, -5023.8, -5102.2, -5105.4) else steel
        w.tank(e, n, r, h, "cone", rise=r * 0.28, color=k[0], top_color=k[1], stair=r > 6, girder=False)
    w.hall([(-3721, -5010), (-3705, -5033), (-3716, -5040), (-3732, -5017)], 6.0, wall=(186, 184, 176), roof=(168, 174, 180), pitch=1.6, doors=2)
    w.frame(-3745, -5048, -3733, -5032, (5, 10, 15), fill=1.0, bay=6)
    jetty(w, (-3630, -5168), (-3597, -5212), pipes=3, feet=4)
    platform(w, -3594, -5216, 11, 6, 0.95, 13.4)
    arms(w, -3591, -5218, 13.4, 0.95, 1)
    m, d, o, hd, y = float_(w, (-3738, -5342), (-3632, -5254), 11, color=(150, 146, 138), house=(-26, 30, 9, 5.5, (206, 206, 200)), lamps=4)
    float_(w, (-3650, -5290), (-3616, -5262), 9, color=(140, 128, 116), rails=False, lamps=1)
    for e, n in ((-3631, -4987), (-3628, -4992)):
        w.tank(e, n, 2.1, 10, "cone", rise=0.5, color=WHITE, stair=False, girder=False)
    # Sheds and tanks that the city's data still has although they are gone.
    w.plans += [[(-3676, -4910), (-3638, -4910), (-3638, -4947), (-3676, -4947)], [(-3652, -4892), (-3628, -4892), (-3628, -4914), (-3652, -4914)], [(-3648, -4945), (-3624, -4945), (-3624, -4962), (-3648, -4962)],
                [(-3578, -4995), (-3548, -4995), (-3548, -5022), (-3578, -5022)], [(-3712, -5080), (-3676, -5080), (-3676, -5103), (-3712, -5103)]]
    w.place("adm-river-port", "ADM river terminal", "Tank farm behind the bank of McKellar Lake; the barges are filled at the pier head on tall piles, high enough for the river's 15 metres of rise and fall.",
            "Outlines from aerial pictures of June 2025, heights from the 2017 laser survey. Company as listed by the Corps of Engineers' port series.", [(-3222, -4842), (-3095, -4842), (-3095, -4695), (-3222, -4695)], 40)
    w.place("fertilizer-docks", "Fertilizer terminal", "Barges bring fertilizer up the river; belts carry it from two floating docks to the ridge of the sheds and drop it inside.",
            "Outlines from aerial pictures of June 2025, heights from the 2017 laser survey. The Corps of Engineers lists the docks as Helm Fertilizer; the machinery is reconstructed.",
            [(-3670, -5075), (-3405, -5075), (-3405, -4800), (-3670, -4800)], 42)
    w.place("public-terminal", "The old public wharf", "The port's wharf of 1953 stood here. High and low water undermined it; a stub, a curved rail trestle and rows of bare piles are left.",
            "Seen in aerial pictures of June 2025. Age and damage as reported by the port commission in 2016 (Transport Topics, 1 August 2016).", [(-2950, -4905), (-2540, -4800), (-2540, -4705), (-2950, -4800)], 18)
    return w


def middle():
    """Two grain elevators and the Ergon oil terminal."""
    w = Works("industry.island.middle", -4330, -5760, mid=None, fine=600)
    g = float(level(-4215, -5470))
    # ADM and Growmark's elevator. Four steel bins under one belt, a workhouse of steel legs, ten concrete silos.
    big = [(-4274.6, -5412.3, 14.0), (-4250.5, -5427.2, 14.0), (-4224.9, -5444.4, 14.0), (-4261.1, -5464.7, 14.0)]
    bins(w, big, 20.9, 6.6, color=(204, 208, 206), base=g)
    head = (-4197, -5461)
    bridge(w, (-4281, -5408, g + 28.6), (*head, g + 33), 2.4, 2.2, color=(170, 174, 172), bents=200, lamps=26)
    bridge(w, (-4261, -5465, g + 31), (-4231, -5488, g + 38), 2.2, 2.0, color=(170, 174, 172), bents=200, lamps=26)
    leg(w, *head, 52, 0.6, 5.2, base=g)
    leg(w, -4188, -5468, 41, 0.6, 4.4, base=g)
    for e, n, r, h in ((-4207, -5467, 3.6, 33), (-4199, -5474, 3.6, 33), (-4214, -5461, 3.2, 25), (-4191, -5457, 2.6, 24)):
        w.tank(e, n, r, h, "cone", rise=1.8, color=(170, 164, 150), top_color=(150, 150, 144), stair=False, girder=False, base=g)
    chutes(w, (*head, g + 44), [(-4207, -5467, g + 34.8), (-4199, -5474, g + 34.8), (-4214, -5461, g + 26.8), (-4191, -5457, g + 25.8), (-4186, -5484, g + 14)])
    run = 2.208  # heading of the silo rows
    block(w, -4231, -5490, 25, 11, g - 0.5, g + 33, run, color=(190, 184, 170), storeys=7)
    block(w, -4224, -5495, 9, 9, g + 33, g + 47, run, color=(190, 184, 170), storeys=3)
    boxes(w.b, w.p(-4224, -5495, g + 49), (3, 4, 4), heading=run, color=(170, 172, 168))
    w.lamp(-4224, -5495, g + 52, "led", 500)
    w.tank(-4235, -5487.5, 4.8, 22, "cone", rise=2.6, color=(196, 200, 198), stair=False, girder=False, base=g)
    for e, n, r in ((-4204.5, -5510.5, 7.8), (-4191.2, -5519.2, 7.8), (-4176.2, -5529.0, 7.8), (-4164.6, -5536.6, 4.8)):
        w.tank(e, n, r, 27.2, "cone", rise=1.1, color=(206, 202, 190), top_color=(216, 214, 206), stair=False, girder=False, base=g)
    bridge(w, (-4211, -5506, g + 31.5), (-4163, -5537, g + 31.5), 2.2, 2.2, color=(186, 190, 188), bents=200, lamps=16)
    bridge(w, (-4197, -5478, g + 33), (-4211, -5503, g + 30), 2.2, 2.2, skin=(176, 178, 172), bents=200, lamps=0)
    # The covered belt to the river and the loading tower with its telescopic spout.
    bridge(w, (-4164, -5537, g + 13), (-4066, -5603, 34), 3.0, 2.8, skin=(190, 192, 186), bents=30, lamps=26)
    lattice(w, -4063, -5605, 7.5, 7.5, -6, 36, run, step=5.6, leg=0.4, color=(150, 156, 154), both=True)
    block(w, -4063, -5605, 7, 7, 31, 38, run, color=(176, 178, 172), storeys=1, mat=12)
    d, o = way(run)
    tip = np.array([-4063, -5605]) + d * 14
    truss(w, (-4060, -5607.5, 30), (*tip, 27), 2.0, 2.0, color=(150, 156, 154))
    spout(w, *tip, 27, 14)
    w.lamp(*tip, 29, "led", 1400)
    cells = [(-4090, -5642), (-4072, -5621), (-4036, -5571), (-4021, -5548)]
    for e, n in cells:
        cell(w, e, n, 3.6, 15.5)
    truss(w, (-4072, -5621, 15.8), (-4090, -5642, 15.8), 1.3, 1.1)
    truss(w, (-4058, -5600, 15.8), (-4036, -5571, 15.8), 1.3, 1.1)
    truss(w, (-4036, -5571, 15.8), (-4021, -5548, 15.8), 1.3, 1.1)
    w.hall([(-4302, -5512), (-4289, -5491), (-4231, -5528), (-4245, -5551)], 6.4, roof=(180, 180, 174), pitch=1.4, doors=4)
    w.hall([(-4305, -5450), (-4294, -5434), (-4281, -5443), (-4291, -5459)], 4.6, roof=(196, 196, 190), pitch=0.6, doors=1)
    # Cargill's elevator: the land side is gone, the marine leg still stands in the river.
    m = np.array([-4139, -5742])
    lattice(w, *m, 9, 9, -6, 40, 2.05, step=6.4, leg=0.45, color=(142, 146, 144), both=True)
    block(w, *m, 8, 8, 36, 44, 2.05, color=(168, 170, 164), storeys=1, mat=12, lit=0)
    bridge(w, (-4205, -5706, float(level(-4205, -5706)) + 7), (-4143, -5740, 30), 2.8, 2.6, skin=(178, 178, 168), bents=22, lamps=0)
    truss(w, (*m, 31), (-4118, -5752, 29), 2.6, 2.2, color=(142, 146, 144))
    boxes(w.b, w.p(-4119, -5751, 24), (1.6, 13, 2.2), heading=2.05, color=(150, 142, 128))
    for e, n in ((-4150, -5768), (-4128, -5712), (-4122, -5700)):
        cell(w, e, n, 3.4, 14.8)
    # Ergon's oil terminal.
    farm(w, (-4700, -6150, -4340, -5795))
    pipeway(w, [(-4560, -5985), (-4532, -5925), (-4486, -5905), (-4440, -5884), (-4400, -5905), (-4360, -5918)], 7)
    pipeway(w, [(-4440, -5884), (-4452, -5855), (-4420, -5830)], 4)
    pipeway(w, [(-4640, -6135), (-4575, -6100), (-4545, -6045), (-4430, -6010), (-4400, -5985)], 6)
    w.rack([(-4358, -5916), (-4398, -5990), (-4356, -6014)], 3.0, (4.2,), lamps=22, trays=0, drops=0.1)
    # Three clusters of small upright kettles where the oils are blended.
    r = np.random.default_rng(1954)
    for (e0, n0), (e1, n1), rows, tall in (((-4589, -5966), (-4556, -5977), 2, 9), ((-4552, -5982), (-4530, -5984), 2, 11), ((-4544, -5991), (-4528, -5999), 2, 9), ((-4483, -6027), (-4470, -6028), 2, 9), ((-4437, -6040), (-4424, -6043), 3, 9)):
        long_ = float(np.hypot(e1 - e0, n1 - n0))
        k = int(long_ / 4.9) + 1
        side = np.array([n1 - n0, e0 - e1]) / long_
        for i in range(k):
            for j in range(rows):
                e, n = np.array([e0 + (e1 - e0) * i / max(1, k - 1), n0 + (n1 - n0) * i / max(1, k - 1)]) + side * j * 5.0
                c = tuple(int(v) for v in r.choice([[92, 96, 100], [118, 120, 120], [206, 206, 200], [132, 74, 62], [150, 132, 108]]))
                w.tank(e, n, r.uniform(1.7, 2.2), tall + r.uniform(-1.5, 1.5), "cone", rise=0.6, color=c, stair=False, girder=False)
    w.frame(-4574, -5994, -4560, -5982, (4.5, 9), fill=0.8, bay=6)
    w.hall([(-4567, -5981), (-4555, -5973), (-4548, -5984), (-4560, -5992)], 5.4, roof=(206, 208, 204), pitch=0.8)
    jetty(w, (-4392, -5926), (-4263, -5983), pipes=6, y0=float(level(-4392, -5926)) + 4.2, feet=4)
    jetty(w, (-4356, -6014), (-4289, -6037), pipes=6, y0=float(level(-4356, -6014)) + 4.2, feet=4)
    platform(w, -4262, -5983, 12, 7, 0.46, 14.2)
    platform(w, -4288, -6037, 12, 7, 0.46, 14.2)
    arms(w, -4259, -5985, 14.2, 0.46, 2)
    arms(w, -4285, -6039, 14.2, 0.46, 2)
    dolphins(w, np.array([-4244, -4274, -4304, -4249]), np.array([-5942, -6009, -6065, -5959]), 12.6)
    float_(w, (-4326, -6104), (-4312, -6075), 13, color=(196, 196, 190), house=(-3, 12, 8, 3.0, (214, 214, 208)), lamps=2)
    truss(w, (-4377, -6052, float(level(-4377, -6052)) + 0.5), (-4327, -6077, RIVER + 2.0), 1.6, 1.2)
    w.place("adm-growmark", "ADM and Growmark elevator", "Trucks and trains tip corn and soybeans here; a covered belt carries them over the bank to the loading tower, and barges take them to New Orleans.",
            "Outlines from aerial pictures of June 2025, heights from the 2017 laser survey, dock from the Corps of Engineers' port series. Machinery reconstructed.",
            [(-4310, -5555), (-4040, -5655), (-4015, -5545), (-4180, -5395), (-4300, -5395)], g + 54)
    w.place("cargill-marine-leg", "A loading tower without an elevator", "Cargill's grain elevator behind this tower has been cleared away. The marine leg and a stretch of its belt bridge still stand in the river.",
            "Seen in aerial pictures of June 2025; the elevator's name comes from the Corps of Engineers' port series.", [(-4210, -5700), (-4110, -5775), (-4108, -5700), (-4190, -5690)], 46)
    w.place("ergon", "Ergon terminal", "About forty tanks for oils and asphalt on the bank of McKellar Lake, with two pier heads for tank barges.",
            "Tanks from OpenStreetMap, heights from the 2017 laser survey; four tanks are younger and their height is assumed.", [(-4700, -6150), (-4340, -6100), (-4340, -5790), (-4600, -5790)], 40)
    return w


def cement():
    """Cement, fertilizer and lime by the barge, and the asphalt works above the bend."""
    w = Works("industry.island.cement", -4800, -6640, mid=None, fine=600)
    g = float(level(-4685, -6485))
    # Holcim (Amrize since 2025): one tall silo block on the bank, fed by pipe from the barges.
    silos(w, -4691, -6480, 1.0, 3, 2, 4.7, 31, gallery=(7, 4.5), color=(200, 196, 186), base=g, house=(-9.4, 6, 6, 39, 0))
    block(w, -4689, -6493, 24, 9, g - 0.5, g + 7, 1.0 + np.pi / 2, color=(206, 204, 196), storeys=2, mat=12)
    leg(w, -4703, -6473, 38, 1.0, 3.6, base=g)
    w.hall([(-4717, -6518), (-4708, -6506), (-4697, -6515), (-4704, -6526)], 5, roof=(188, 188, 182), pitch=0.8, doors=1)
    jetty(w, (-4668, -6498), (-4580, -6540), pipes=2, y1=RIVER + 7.5, feet=5)
    m, d, o, hd, y = float_(w, (-4577, -6575), (-4550, -6515), 22, high=1.9, color=(178, 176, 168), house=(-14, 14, 10, 5.5, (206, 204, 196)), lamps=4)
    silos_ = [(m + d * 12 + o * 2, 3.4, 9), (m + d * 4 + o * 4, 2.6, 7.5)]
    for q, r, h in silos_:
        shell(w.b, w.p(*q, 0), [(0.7, y + 0.8), (r, y + 3), (r, y + h), (0.3, y + h + 1.2)], 14, color=(196, 194, 186), mat=1)
    float_(w, (-4600, -6656), (-4553, -6569), 10.6, color=(186, 186, 180), rails=False, lamps=0)
    # MacroSource: a long shed for fertilizer with its belt from the dock, four concrete bins and a mixing tower.
    shed = [(-4874, -6597), (-4856, -6566), (-4725, -6639), (-4738, -6667)]
    w.hall(shed, 7.6, wall=(176, 172, 160), roof=(116, 120, 122), pitch=8.4, doors=0, mat=11)
    f = float(level(-4760, -6655))
    bridge(w, (-4664, -6707, 13), (-4748, -6662, f + 15), 2.6, 2.4, skin=(150, 154, 152), bents=22)
    bridge(w, (-4748, -6662, f + 15), (-4868, -6594, f + 16), 2.4, 2.2, skin=(150, 154, 152), bents=26, lamps=40)
    leg(w, -4857, -6622, 21, 1.0, 5, base=f)
    chutes(w, (-4857, -6622, f + 19), [(-4868, -6596, f + 14), (-4851, -6630, f + 5), (-4843, -6618, f + 6)])
    silos(w, -4809, -6688, 2.64, 2, 2, 3.4, 27, gallery=None, color=(196, 190, 178), base=f)
    leg(w, -4803, -6679, 46, 0.6, 3.4, base=f)
    w.hall([(-4817, -6698), (-4803, -6679), (-4767, -6699), (-4781, -6724)], 6.4, roof=(206, 206, 200), pitch=2.0, doors=2)
    w.hall([(-4851, -6699), (-4844, -6687), (-4837, -6692), (-4844, -6704)], 4, roof=(140, 98, 84), pitch=0.8)
    float_(w, (-4676, -6741), (-4648, -6702), 14, color=(166, 158, 148), house=(-8, 8, 6, 3, (206, 204, 196)), lamps=2)
    dolphins(w, np.array([-4666, -4680, -4688, -4648]), np.array([-6757, -6770, -6780, -6690]), 12.4)
    w.tank(-4909, -6562, 15.6, 12.6, "cone", rise=0.8, color=WHITE)
    # Trumbull: asphalt, so the tanks are lagged and the heater smokes a little.
    t = float(level(-5090, -6780))
    for e, n, r, h in ((-5120, -6709, 11.6, 13), (-5113, -6736, 13, 12.6), (-5077, -6798, 13, 13), (-5094, -6761, 8.5, 11), (-5113, -6768, 8, 11), (-5134, -6716, 5, 10), (-5136, -6741, 6, 10), (-5131, -6755, 5, 10), (-5122, -6752, 4, 12)):
        w.tank(e, n, r, h, "cone", rise=0.8, color=(188, 190, 188), top_color=(196, 198, 194) if r > 8 else (120, 116, 110), base=t)
    w.heater(-5140, -6790, -5131, -6776, 9, stack=(1.1, 21.0))
    w.hall([(-5140, -6812), (-5122, -6803), (-5095, -6882), (-5114, -6891)], 6, roof=(168, 168, 162), pitch=1.4, doors=3)
    pipeway(w, [(-5085, -6810), (-5062, -6872)], 4)
    jetty(w, (-5068, -6872), (-5024, -6980), pipes=3, feet=5)
    platform(w, -5022, -6985, 12, 6, 1.2, 13.8)
    arms(w, -5019, -6987, 13.8, 1.2, 1)
    dolphins(w, np.array([-5072, -4980]), np.array([-6998, -6962]), 12.4)
    w.place("amrize-cement", "Amrize cement terminal", "Cement comes by barge, is blown through a pipe into the silos on the bank and leaves by truck. The terminal, long Holcim's, is being enlarged until 2027.",
            "Outlines from aerial pictures of June 2025, heights from the 2017 laser survey. Enlargement as announced by the company.", [(-4720, -6530), (-4545, -6660), (-4540, -6510), (-4680, -6455)], g + 41)
    w.place("macrosource", "MacroSource fertilizer terminal", "A belt 126 metres long climbs from the dock to the ridge of a shed as long as one and a half football fields.",
            "Outlines from aerial pictures of June 2025, heights from the 2017 laser survey, length of the belt from the Corps of Engineers' port series.", [(-4880, -6590), (-4735, -6740), (-4640, -6745), (-4640, -6690), (-4850, -6555)], f + 48)
    w.place("trumbull", "Trumbull asphalt terminal", "Asphalt has to be kept hot to be pumped, so its tanks are wrapped in insulation and heated.",
            "Tanks and dock from aerial pictures of June 2025, name from the Corps of Engineers' port series.", [(-5145, -6900), (-5010, -6995), (-5010, -6860), (-5060, -6700), (-5145, -6695)], t + 22)
    return w


def upper():
    """The cement silos at the upper end, the chemical tanks and the great derrick."""
    w = Works("industry.island.upper", -5900, -7160, mid=None, fine=600)
    g = float(level(-6020, -7150))
    # River Cement: four slip-formed silos under one heavy head, 52 metres above the bank.
    silos(w, -6024, -7151, 1.35, 2, 2, 7.0, 43, gallery=(13, 6), color=(206, 200, 186), base=g, house=(0, 9, 9, 52, 0))
    w.hall([(-6019, -7175), (-6006, -7160), (-5991, -7175), (-5991, -7190)], 6, wall=(206, 204, 196), roof=(196, 196, 188), pitch=0, doors=2)
    block(w, -6033, -7257, 16, 12, g - 0.5, g + 6, 0.0, color=(204, 202, 194), storeys=2)
    jetty(w, (-6036, -7262), (-6056, -7345), pipes=3, feet=5, y0=g + 3)
    platform(w, -6057, -7349, 12, 8, 1.7, 14.0)
    lattice(w, -6057, -7349, 5, 5, 14, 25, 0.2, step=3.7, color=(160, 164, 160))
    # Memphis Cement: one silo beside a truck scale.
    c = float(level(-5749, -7145))
    shell(w.b, w.p(-5749, -7144, 0), [(7.0, c - 1), (7.0, c + 12), (7.0, c + 32), (0.4, c + 34)], 28, color=(196, 194, 184), mat=11, stain=0.05)
    boxes(w.f, w.p(-5749, -7144, c + 16), (10, 31, 10), color=(196, 194, 184))
    w.block(shapely.Point(-5749, -7144).buffer(7), c + 32)
    leg(w, -5741, -7150, 38, 0.4, 3.4, base=c)
    boxes(w.b, w.p(-5749, -7144, c + 34.5), (3.4, 2.4, 3.4), color=(170, 172, 168))
    w.deck(-5749, -7144, c + 32.6, 0.4, 7.1, lamps=3)
    w.tank(-5742, -7170, 6.6, 31, "cone", rise=1.8, color=(200, 198, 190), stair=False, girder=False, base=c)  # younger than the laser survey; its height is read from its shadow
    bridge(w, (-5749, -7146, c + 34), (-5742, -7168, c + 34), 1.8, 1.8, color=GALV, bents=200, lamps=0)
    w.hall([(-5767, -7123), (-5754, -7115), (-5752, -7119), (-5765, -7127)], 4.4, roof=(92, 100, 108), pitch=0.6)
    jetty(w, (-5732, -7188), (-5695, -7268), pipes=2, feet=5)
    float_(w, (-5716, -7294), (-5658, -7268), 11, color=(176, 172, 162), house=(10, 10, 7, 4.5, (206, 204, 196)), lamps=3)
    # Drexel's tanks and four small ones by the road.
    for e, n, r in ((-5935, -7029, 6.4), (-5922, -7027, 6.0), (-5925, -7043, 5.6), (-5912, -7042, 5.4), (-5899, -7041, 5.4), (-5902, -7057, 5.4), (-5909, -7030, 5.0)):
        w.tank(e, n, r, 11.6, "cone", rise=0.8, color=(190, 184, 172), top_color=(196, 190, 176))
    for i in range(10):
        w.tank(-5937 + (i % 5) * 7, -7058 - (i // 5) * 7, 2.6, 7.5, "cone", rise=0.4, color=(150, 134, 116), stair=False)
    w.hall([(-5936, -7072), (-5884, -7070), (-5882, -7130), (-5934, -7132)], 7.2, wall=(186, 184, 176), roof=(188, 188, 182), pitch=1.2, doors=5)
    for e, n in ((-5852, -7128), (-5850, -7141), (-5856, -7152), (-5843, -7152)):
        w.tank(e, n, 5.4, 12.4, "cone", rise=0.6, color=(216, 216, 210))
    w.place("river-cement", "River Cement terminal", "Four concrete silos, 52 metres high with their head, hold 15,000 tons of cement that barges bring down the Mississippi.",
            "Outline from aerial pictures of June 2025, height from the 2017 laser survey, capacity from the Corps of Engineers' port series.", [(-6045, -7195), (-5985, -7195), (-5985, -7130), (-6045, -7130)], g + 53)
    w.place("memphis-cement", "Memphis Cement terminal", "Two silos beside a loop of road, where trucks drive under and fill up. The older one holds 3,200 tons.",
            "Outlines from aerial pictures of June 2025, height of the older silo from the 2017 laser survey, its capacity from the Corps of Engineers' port series; the other silo is younger, its height is read from its shadow.", [(-5765, -7180), (-5730, -7180), (-5730, -7130), (-5765, -7130)], c + 40)
    return w


def build():
    return [east(), middle(), cement(), upper()]
